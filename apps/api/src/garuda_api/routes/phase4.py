"""Typed replay, report download, and persistence recovery routes."""
# ruff: noqa: D103

from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path
from typing import cast
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from garuda_advisories import AdvisoryTable
from garuda_analytics import AnalyticsEngine
from garuda_can_gateway import MissionRegistry
from garuda_contracts.replay import (
    ReplayControl,
    ReplayList,
    ReplayProgress,
    ReplaySession,
    ReplayStart,
    ReplayState,
)
from garuda_contracts.report import (
    ReportFormat,
    ReportList,
    ReportRequest,
    ReportState,
    ReportStatus,
)
from garuda_contracts.stream import ReplayPayload
from garuda_contracts.system import PersistenceStatus
from garuda_replay import ReplayOrchestrator
from garuda_reporting import ReportData, ReportStore, pdf_capability

from garuda_api.runtime import RuntimeState
from garuda_api.runtime_live import create_runtime_pipeline

router = APIRouter(tags=["replay-report-resilience"])


async def _replay_sleeper(seconds: float) -> None:
    """Keep interactive replay controllable without matching wall-clock mission time."""
    await asyncio.sleep(min(seconds / 10.0, 0.05))


def _mission_exists(mission_id: UUID, request: Request) -> None:
    runtime = request.app.state.runtime
    if mission_id not in runtime.missions and mission_id not in runtime.raw_frames:
        raise HTTPException(404, "mission not found or not owned by this runtime")


async def _record_replay_progress(runtime: RuntimeState, progress: ReplayProgress) -> None:
    runtime.replay_progress[progress.replay_id] = progress
    session = runtime.replays.get(progress.replay_id)
    if session is not None:
        runtime.replays[progress.replay_id] = session.model_copy(
            update={"state": progress.state, "speed": progress.speed}
        )
    runtime.counters = runtime.counters.model_copy(
        update={"replayed": max(runtime.counters.replayed, progress.frames_replayed)}
    )
    envelope = runtime.journal.append(ReplayPayload(data=progress), progress.mission_id)
    if runtime.store is not None:
        await runtime.store.persist_stream(envelope)
    if runtime.store is not None and session is not None:
        await runtime.store.persist_replay(session, progress)
        await runtime.store.persist_counters(runtime.counters)


async def _run_replay_worker(worker: ReplayOrchestrator, runtime: RuntimeState) -> None:
    try:
        progress = await worker.run()
        await _record_replay_progress(runtime, progress)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        progress = worker.progress.model_copy(update={"state": ReplayState.FAILED})
        await _record_replay_progress(runtime, progress)
        runtime.audit.append(f"replay_failed:{worker.session.replay_id}:{type(exc).__name__}:{exc}")
    finally:
        runtime.replay_workers.pop(worker.session.replay_id, None)
        runtime.replay_tasks.pop(worker.session.replay_id, None)


@router.get("/replays", response_model=ReplayList)
async def replay_list(request: Request) -> ReplayList:
    items = list(request.app.state.runtime.replays.values())[-100:]
    return ReplayList(items=items, total=len(request.app.state.runtime.replays))


@router.post("/replays", response_model=ReplaySession, status_code=201)
async def replay_start(start: ReplayStart, request: Request) -> ReplaySession:
    _mission_exists(start.mission_id, request)
    runtime = cast(RuntimeState, request.app.state.runtime)
    frames = tuple(runtime.raw_frames.get(start.mission_id, ()))
    replay_id = uuid5(NAMESPACE_URL, f"replay:{start.mission_id}:{len(runtime.replays)}")
    session = ReplaySession(
        replay_id=replay_id,
        mission_id=start.mission_id,
        speed=start.speed,
        state=ReplayState.RUNNING,
    )
    runtime.replays[replay_id] = session
    total = max(
        (
            sample.mission_time_us
            for sample in runtime.telemetry
            if sample.mission_id == start.mission_id
        ),
        default=1,
    )
    progress = ReplayProgress(
        replay_id=replay_id,
        mission_id=start.mission_id,
        mission_time_us=0,
        total_time_us=max(1, total),
        frames_replayed=0,
        speed=start.speed,
        state=ReplayState.RUNNING,
    )
    runtime.replay_progress[replay_id] = progress
    if runtime.store is not None:
        await runtime.store.persist_replay(session, progress)
    if frames:
        registry = MissionRegistry()
        registry.register(start.mission_id)
        analytics = cast(AnalyticsEngine, request.app.state.analytics)
        advisory_table = cast(
            AdvisoryTable | None, getattr(request.app.state, "advisory_table", None)
        )
        worker = ReplayOrchestrator(
            session,
            frames,
            registry,
            lambda: create_runtime_pipeline(
                runtime,
                analytics,
                start.mission_id,
                advisory_table,
            ),
            sleeper=_replay_sleeper,
            progress_sink=lambda item: _record_replay_progress(runtime, item),
        )
        runtime.replay_workers[replay_id] = worker
        runtime.replay_tasks[replay_id] = asyncio.create_task(_run_replay_worker(worker, runtime))
    envelope = runtime.journal.append(ReplayPayload(data=progress), start.mission_id)
    if runtime.store is not None:
        await runtime.store.persist_stream(envelope)
    runtime.audit.append(f"replay_created:{replay_id}")
    return session


@router.get("/replays/{replay_id}", response_model=ReplayProgress)
async def replay_status(replay_id: UUID, request: Request) -> ReplayProgress:
    try:
        return cast(ReplayProgress, request.app.state.runtime.replay_progress[replay_id])
    except KeyError as exc:
        raise HTTPException(404, "replay not found") from exc


@router.post("/replays/{replay_id}/control", response_model=ReplayProgress)
async def replay_control(
    replay_id: UUID, control: ReplayControl, request: Request
) -> ReplayProgress:
    runtime = request.app.state.runtime
    try:
        session = runtime.replays[replay_id]
        progress = runtime.replay_progress[replay_id]
    except KeyError as exc:
        raise HTTPException(404, "replay not found") from exc
    transitions = {
        "pause": ({ReplayState.RUNNING}, ReplayState.PAUSED),
        "resume": ({ReplayState.PAUSED}, ReplayState.RUNNING),
        "stop": (
            {ReplayState.CREATED, ReplayState.RUNNING, ReplayState.PAUSED},
            ReplayState.STOPPED,
        ),
    }
    update: dict[str, object] = {}
    if control.action in transitions:
        allowed, target = transitions[control.action]
        if session.state not in allowed:
            raise HTTPException(409, f"cannot {control.action} replay in {session.state}")
        update["state"] = target
        worker = runtime.replay_workers.get(replay_id)
        if worker is not None:
            if control.action == "pause":
                progress = await worker.pause()
            elif control.action == "resume":
                progress = await worker.resume()
            elif control.action == "stop":
                progress = await worker.stop()
    elif control.action == "seek":
        assert control.seek_us is not None
        if control.seek_us > progress.total_time_us:
            raise HTTPException(422, "seek outside mission bounds")
        update["mission_time_us"] = control.seek_us
        # A running worker owns deterministic rebuild; portable API records requested boundary.
        worker = runtime.replay_workers.get(replay_id)
        if worker is not None:
            progress = await worker.seek(control.seek_us)
    elif control.action == "speed":
        assert control.speed is not None
        update["speed"] = control.speed
        worker = runtime.replay_workers.get(replay_id)
        if worker is not None:
            worker.set_speed(control.speed)
            progress = worker.progress
    session = session.model_copy(
        update={key: value for key, value in update.items() if key in {"state", "speed"}}
    )
    progress = progress.model_copy(update=update)
    runtime.replays[replay_id] = session
    runtime.replay_progress[replay_id] = progress
    envelope = runtime.journal.append(ReplayPayload(data=progress), session.mission_id)
    if runtime.store is not None:
        await runtime.store.persist_stream(envelope)
    runtime.audit.append(f"replay_control:{replay_id}:{control.action}")
    if runtime.store is not None:
        await runtime.store.persist_replay(session, progress)
        await runtime.store.persist_counters(runtime.counters)
    return cast(ReplayProgress, progress)


@router.get("/reports", response_model=ReportList)
async def report_list(request: Request) -> ReportList:
    items = list(request.app.state.runtime.reports.values())[-100:]
    return ReportList(items=items, total=len(request.app.state.runtime.reports))


@router.post("/reports", response_model=ReportStatus, status_code=201)
async def report_request(report: ReportRequest, request: Request) -> ReportStatus:
    _mission_exists(report.mission_id, request)
    runtime = request.app.state.runtime
    report_id = uuid5(NAMESPACE_URL, f"report:{report.mission_id}:{len(runtime.reports)}")
    available, reason = (
        pdf_capability()
        if ReportFormat.PDF in report.formats
        else (False, "PDF not requested for HTML-only report")
    )
    config_hash = hashlib.sha256(
        runtime.missions.get(report.mission_id).config.model_dump_json().encode()
        if report.mission_id in runtime.missions
        else str(report.mission_id).encode()
    ).hexdigest()
    event_ids = {item.event_id for item in runtime.events if item.mission_id == report.mission_id}
    data = ReportData(
        mission_id=report.mission_id,
        schema_version="1.0.0",
        config_hash=config_hash,
        model_hash=None,
        counters=runtime.counters,
        health=tuple(item for item in runtime.health if item.mission_id == report.mission_id),
        events=tuple(item for item in runtime.events if item.mission_id == report.mission_id),
        rul=tuple(item for item in runtime.rul if item.mission_id == report.mission_id),
        advisories=tuple(item for item in runtime.advisories if item.event_id in event_ids),
        acknowledgements=tuple(
            item for item in runtime.acknowledgements if item.event_id in event_ids
        ),
    )
    try:
        manifest = ReportStore(runtime.report_root).generate(report_id, data, tuple(report.formats))
        status = ReportStatus(
            report_id=report_id,
            mission_id=report.mission_id,
            state=ReportState.COMPLETE,
            available_formats=list(manifest.files),
            error=None if ReportFormat.PDF not in report.formats or available else reason,
            pdf_available=available,
            pdf_unavailable_reason=reason,
        )
        runtime.report_manifests[report_id] = manifest
    except Exception as exc:
        status = ReportStatus(
            report_id=report_id,
            mission_id=report.mission_id,
            state=ReportState.FAILED,
            error=f"{type(exc).__name__}: {exc}",
            pdf_available=available,
            pdf_unavailable_reason=reason,
        )
    runtime.reports[report_id] = status
    if runtime.store is not None:
        await runtime.store.persist_report(status, runtime.report_manifests.get(report_id))
    runtime.audit.append(f"report_requested:{report_id}")
    return status


@router.get("/reports/{report_id}", response_model=ReportStatus)
async def report_status(report_id: UUID, request: Request) -> ReportStatus:
    try:
        return cast(ReportStatus, request.app.state.runtime.reports[report_id])
    except KeyError as exc:
        raise HTTPException(404, "report not found") from exc


@router.get("/reports/{report_id}/download/{format}")
async def report_download(report_id: UUID, format: ReportFormat, request: Request) -> Response:
    runtime = request.app.state.runtime
    try:
        manifest = runtime.report_manifests[report_id]
    except KeyError as exc:
        raise HTTPException(404, "report not found") from exc
    if format not in manifest.files:
        raise HTTPException(409, manifest.pdf_unavailable_reason or "format unavailable")
    path = ReportStore(runtime.report_root).artifact(manifest.mission_id, report_id, format.value)
    if not path.is_file():
        raise HTTPException(404, "report artifact missing")
    media = "text/html" if format is ReportFormat.HTML else "application/pdf"
    return Response(
        content=Path(path).read_bytes(),
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="garuda-{report_id}.{format.value}"'
        },
    )


@router.get("/persistence/status", response_model=PersistenceStatus)
async def persistence_status(request: Request) -> PersistenceStatus:
    return cast(PersistenceStatus, request.app.state.runtime.persistence)


@router.post("/persistence/recover", response_model=PersistenceStatus)
async def persistence_recover(request: Request) -> PersistenceStatus:
    adapter = getattr(request.app.state, "resilient_persistence", None)
    if adapter is None:
        return cast(PersistenceStatus, request.app.state.runtime.persistence)
    await adapter.recover()
    request.app.state.runtime.audit.append("persistence_recovery_requested")
    return cast(PersistenceStatus, request.app.state.runtime.persistence)
