"""Application lifecycle hooks with dependency state."""

import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from garuda_advisories import AdvisoryTable
from garuda_analytics import AnalyticsEngine, ArtifactRuntime, FeatureExtractor
from garuda_can_gateway import default_catalog
from sqlalchemy import text

from garuda_api.persistence import DatabaseRuntimeStore, SQLiteSpool, create_engine, session_factory
from garuda_api.runtime import RuntimeState
from garuda_api.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize dependencies at runtime and expose honest readiness."""
    settings = get_settings()
    app.state.settings = settings
    channels = tuple(c.name for g in default_catalog().groups for c in g.channels)
    extractor = FeatureExtractor(channels)
    try:
        artifact = ArtifactRuntime(Path(settings.model_registry), extractor.schema)
    except Exception:
        artifact = None
    app.state.analytics = AnalyticsEngine(extractor, artifact)
    app.state.advisory_table = AdvisoryTable(Path("config/advisories/v1.yaml"))
    app.state.database_ready = False
    app.state.can_ready = False
    app.state.degraded_reasons = []
    report_root = Path("runtime/reports")
    try:
        report_root.mkdir(parents=True, exist_ok=True)
        if not os.access(report_root, os.W_OK):
            raise PermissionError("report root is not writable")
    except PermissionError:
        report_root = Path("/tmp/garuda-runtime/reports")
        report_root.mkdir(parents=True, exist_ok=True)
    app.state.runtime = RuntimeState(report_root=report_root)
    engine = create_engine(settings.database_url) if settings.database_url else None
    app.state.engine = engine
    app.state.store = None
    if engine is None:
        app.state.degraded_reasons.append("database_unavailable")
    else:
        spool = SQLiteSpool(report_root.parent / "outage.sqlite", settings.spool_cap_bytes)
        store = DatabaseRuntimeStore(session_factory(engine), spool)
        # Rebuild from durable history before accepting a new stream sequence.
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            while spool.pending_count:
                if not await store.queue.recover(limit=500):
                    raise RuntimeError("cannot recover pending writes")
            await store.hydrate(app.state.runtime)
        except BaseException:
            spool.connection.close()
            await engine.dispose()
            raise
        app.state.database_ready = True
        app.state.runtime.store = store
        app.state.store = store
    if not settings.can_required:
        app.state.can_ready = True
    else:
        app.state.degraded_reasons.append("can_unavailable")
    try:
        yield
    finally:
        tasks = [
            *app.state.runtime.mission_workers.values(),
            *app.state.runtime.replay_tasks.values(),
        ]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if engine is not None:
            if app.state.store is not None:
                app.state.store.queue.spool.connection.close()
            await engine.dispose()
