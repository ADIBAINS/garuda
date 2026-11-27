"""Portable test configuration for host-independent API startup."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from garuda_analytics import AnalyticsEngine, FeatureExtractor
from garuda_api.main import create_app
from garuda_api.runtime import RuntimeState
from garuda_api.settings import get_settings
from garuda_can_gateway import default_catalog


@pytest.fixture(autouse=True)
def portable_api_database(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Disable live database probing so API tests do not block on local Postgres."""
    monkeypatch.setenv("GARUDA_DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        yield
    finally:
        get_settings.cache_clear()


@pytest.fixture
def portable_app() -> FastAPI:
    """Create an API app with portable in-memory state and no lifespan connection probe."""
    app = create_app()
    channels = tuple(c.name for group in default_catalog().groups for c in group.channels)
    extractor = FeatureExtractor(channels)
    app.state.settings = get_settings()
    app.state.analytics = AnalyticsEngine(extractor, None)
    app.state.database_ready = False
    app.state.can_ready = True
    app.state.degraded_reasons = ["database_unavailable"]
    app.state.runtime = RuntimeState()
    app.state.engine = None
    return app
