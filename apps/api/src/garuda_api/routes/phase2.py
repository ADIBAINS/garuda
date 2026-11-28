"""Typed bounded Phase 2 REST routes."""
# ruff: noqa: D103

import asyncio
from contextlib import aclosing
from datetime import UTC, datetime
from pathlib import Path
from typing import cast
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from garuda_advisories import AdvisoryTable
from garuda_analytics import AnalyticsEngine
from garuda_can_gateway import CaptureFile, default_catalog
from garuda_can_gateway.adapters import SocketCanAdapter
from garuda_contracts.api import (
    AdvisoryList,
    ControlResult,
    EventList,
    HealthHistory,
    MissionList,
    RuntimeMetadata,
    TelemetryHistory,
    TwinHistory,
)
from garuda_contracts.common import RecordMetadata, SourceKind
from garuda_contracts.mission import Mission, MissionControl, MissionState, MissionStatus
from garuda_contracts.system import (
    ComponentVersion,
    DegradedMode,
    ServiceState,
    SystemHealth,
    SystemStatus,
)
from garuda_simulator import FaultSpec, MissionRunner, SimulationConfig

from garuda_api.persistence.status import current_status
from garuda_api.runtime import RuntimeState
from garuda_api.runtime_live import RuntimeClock, create_runtime_pipeline
from garuda_api.transport import simulator_frames, socketcan_frames

router = APIRouter(tags=["phase2"])

_FAULTS = {
    "misfire": ("misfire", "default"),
    "injector abnormality": ("injector_abnormality", "restriction"),
    "cooling degradation": ("cooling_degradation", "default"),
    "lubrication issue": ("lubrication_issue", "default"),
    "sensor drift / failure": ("sensor_failure", "drift"),
    "combustion instability": ("combustion_instability", "default"),
    "abnormal vibration": ("abnormal_vibration", "default"),
}


def _range(start_us: int, end_us: int) -> None:
    if end_us < start_us or end_us - start_us > 1_800_000_000:
        raise HTTPException(422, "range must be ordered and no longer than 30 minutes")


def _fault_specs(schedule: str, duration_us: int) -> tuple[FaultSpec, ...]:
    if ":" not in schedule:
        return ()
    label = schedule.split(":", maxsplit=1)[1].strip().lower()
    try:
        family, submode = _FAULTS[label]
    except KeyError as exc:
        raise HTTPException(422, f"unknown fault schedule {schedule}") from exc
    onset_us = min(max(5_000_000, duration_us // 5), max(0, duration_us - 1))
    return (
        FaultSpec(
            family=family,
            submode=submode,
            onset_us=onset_us,
            duration_us=max(1, duration_us - onset_us),
            severity=0.9,
            behavior="ramp",
            seed=42,
            cylinder=1,
        ),
    )


async def _run_synthetic_mission(
    runtime: RuntimeState,
    analytics: AnalyticsEngine,
    advisory_table: AdvisoryTable | None,
    mission_id: UUID,
    config: SimulationConfig,
    transport: str,
    trace_dir: Path | None,
) -> None:
    clock = RuntimeClock()
    pipeline = create_runtime_pipeline(
        runtime,
        analytics,
        mission_id,
        advisory_table,
    )
    store = runtime.store
    try:
        if transport == "capture":
            frames = CaptureFile.read(Path("tests/fixtures/phase1/healthy_endurance.gcap"))
        else:
            frames, _truth = MissionRunner(default_catalog(), config).run()
        source = (
            SourceKind.LIVE_CAN
            if transport == "socketcan"
            else SourceKind.REPLAY
            if transport == "capture"
            else SourceKind.SIMULATOR
        )
        stream = (
            socketcan_frames(frames, mission_id, trace_dir)
            if transport == "socketcan"
            else simulator_frames(frames)
        )
        runtime.counters = pipeline.gateway.counters.model_copy(update={"produced": len(frames)})
        status = runtime.statuses[mission_id]
        async with aclosing(stream):
            index = 0
            async for frame in stream:
                index += 1
                current = runtime.statuses.get(mission_id)
                if current is None or current.state != MissionState.RUNNING:
                    break
                await pipeline.process_frame(frame, clock, source)
                if index % 500 == 0:
                    latest_time = max(
                        (
                            sample.mission_time_us
                            for sample in runtime.telemetry
                            if sample.mission_id == mission_id
                        ),
                        default=status.mission_time_us,
                    )
                    runtime.statuses[mission_id] = status.model_copy(
                        update={"mission_time_us": latest_time}
                    )
                    runtime.counters = pipeline.gateway.counters.model_copy(
                        update={"produced": len(frames), "replayed": runtime.counters.replayed}
                    )
                    if store is not None:
                        await store.save_mission(
                            runtime.missions[mission_id], runtime.statuses[mission_id]
                        )
                        await store.persist_counters(runtime.counters)
                    await asyncio.sleep(0)
        await pipeline.flush(clock, source)
        latest_time = max(
            (
                sample.mission_time_us
                for sample in runtime.telemetry
                if sample.mission_id == mission_id
            ),
            default=0,
        )
        current = runtime.statuses.get(mission_id)
        if current is not None and current.state == MissionState.RUNNING:
            runtime.statuses[mission_id] = current.model_copy(
                update={"state": MissionState.COMPLETED, "mission_time_us": latest_time}
            )
            mission = runtime.missions.get(mission_id)
            if mission is not None:
                runtime.missions[mission_id] = mission.model_copy(
                    update={"ended_at": datetime.now(UTC)}
                )
        runtime.counters = pipeline.gateway.counters.model_copy(
            update={"produced": len(frames), "replayed": runtime.counters.replayed}
        )
        if store is not None:
            await store.save_mission(runtime.missions[mission_id], runtime.statuses[mission_id])
            await store.persist_counters(runtime.counters)
    except asyncio.CancelledError:
        current = runtime.statuses.get(mission_id)
        if current is not None:
            runtime.statuses[mission_id] = current.model_copy(
                update={"state": MissionState.STOPPED}
            )
            if store is not None:
                await store.save_mission(runtime.missions[mission_id], runtime.statuses[mission_id])
        raise
    except Exception as exc:
        current = runtime.statuses.get(mission_id)
        if current is not None:
            runtime.statuses[mission_id] = current.model_copy(update={"state": MissionState.FAILED})
            if store is not None:
                await store.save_mission(runtime.missions[mission_id], runtime.statuses[mission_id])
        runtime.audit.append(f"mission_failed:{mission_id}:{type(exc).__name__}:{exc}")
    finally:
        runtime.mission_workers.pop(mission_id, None)


@router.get("/missions", response_model=MissionList)
async def missions(request: Request, limit: int = Query(50, ge=1, le=100)) -> MissionList:
    items = list(request.app.state.runtime.missions.values())[-limit:]
    return MissionList(items=items, total=len(request.app.state.runtime.missions))


@router.get("/missions/{mission_id}/status", response_model=MissionStatus)
async def mission_status(mission_id: UUID, request: Request) -> MissionStatus:
    try:
        return cast(MissionStatus, request.app.state.runtime.statuses[mission_id])
    except KeyError as exc:
        raise HTTPException(404, "mission status not found") from exc


@router.post("/missions/control", response_model=ControlResult)
async def mission_control(control: MissionControl, request: Request) -> ControlResult:
    if control.action == "start" and control.config is None:
        raise HTTPException(422, "start requires config")
    if control.action == "start":
        assert control.config is not None
        running_statuses = [
            value
            for value in request.app.state.runtime.statuses.values()
            if value.state == MissionState.RUNNING
        ]
        if running_statuses:
            return ControlResult(
                accepted=False, status=running_statuses[-1], detail="mission already running"
            )
        sim_config = SimulationConfig(
            control.config.profile,
            control.config.seed,
            control.config.duration_us,
            _fault_specs(control.config.fault_schedule_version, control.config.duration_us),
            engine_version=control.config.engine_config_version,
        )
        if control.transport == "capture":
            sim_config = SimulationConfig(control.config.profile, 7, 200_000)
            if (
                control.config.profile.value != "endurance"
                or control.config.seed != 7
                or control.config.duration_us != 200_000
                or control.config.engine_config_version != sim_config.engine_version
                or control.config.fault_schedule_version != "library-v1"
            ):
                raise HTTPException(
                    422, "capture requires the healthy endurance fixture configuration"
                )
        if control.transport == "socketcan":
            try:
                with SocketCanAdapter("vcan0"):
                    pass
            except (OSError, RuntimeError) as exc:
                raise HTTPException(503, "vcan0 is unavailable") from exc
        mission_id = sim_config.mission_id
        if mission_id in request.app.state.runtime.missions:
            return ControlResult(
                accepted=False,
                detail="A recording already exists for this configuration. Choose a different seed.",
            )
        now = datetime.now(UTC)
        request.app.state.runtime.missions[mission_id] = Mission(
            mission_id=mission_id,
            metadata=RecordMetadata(
                schema_version="1.0.0",
                source_timestamp=now,
                ingest_timestamp=now,
                sequence=0,
                config_version=control.config.engine_config_version,
                model_version="phase3-v1",
                source={
                    "simulator": SourceKind.SIMULATOR,
                    "socketcan": SourceKind.LIVE_CAN,
                    "capture": SourceKind.REPLAY,
                }[control.transport],
            ),
            config=control.config,
            started_at=now,
        )
        status = MissionStatus(mission_id=mission_id, state=MissionState.RUNNING, mission_time_us=0)
        request.app.state.runtime.statuses[mission_id] = status
        request.app.state.runtime.raw_frames[mission_id] = []
        if request.app.state.runtime.store is not None:
            await request.app.state.runtime.store.save_mission(
                request.app.state.runtime.missions[mission_id], status
            )
        runtime = cast(RuntimeState, request.app.state.runtime)
        analytics = cast(AnalyticsEngine, request.app.state.analytics)
        advisory_table = cast(
            AdvisoryTable | None, getattr(request.app.state, "advisory_table", None)
        )
        runtime.mission_workers[mission_id] = asyncio.create_task(
            _run_synthetic_mission(
                runtime,
                analytics,
                advisory_table,
                mission_id,
                sim_config,
                control.transport,
                request.app.state.settings.acceptance_trace_dir,
            )
        )
        return ControlResult(accepted=True, status=status, detail="synthetic mission started")
    running_status = next(
        (
            value
            for value in request.app.state.runtime.statuses.values()
            if value.state == MissionState.RUNNING
        ),
        None,
    )
    if running_status is None:
        return ControlResult(accepted=False, detail="no running mission")
    status = running_status.model_copy(update={"state": MissionState.STOPPED})
    request.app.state.runtime.statuses[running_status.mission_id] = status
    worker = request.app.state.runtime.mission_workers.get(running_status.mission_id)
    if worker is not None:
        worker.cancel()
    mission = request.app.state.runtime.missions.get(running_status.mission_id)
    if mission is not None:
        request.app.state.runtime.missions[running_status.mission_id] = mission.model_copy(
            update={"ended_at": datetime.now(UTC)}
        )
    if request.app.state.runtime.store is not None:
        await request.app.state.runtime.store.save_mission(
            request.app.state.runtime.missions[running_status.mission_id], status
        )
    return ControlResult(accepted=True, status=status, detail="synthetic mission stopped")


@router.get("/telemetry/current", response_model=TelemetryHistory)
async def current_telemetry(mission_id: UUID, channel: str, request: Request) -> TelemetryHistory:
    items = [
        x
        for x in request.app.state.runtime.telemetry
        if x.mission_id == mission_id and x.channel == channel
    ][-1:]
    return TelemetryHistory(mission_id=mission_id, channel=channel, items=items)


@router.get("/telemetry/history", response_model=TelemetryHistory)
async def telemetry_history(
    mission_id: UUID,
    channel: str,
    request: Request,
    start_us: int = Query(0, ge=0),
    end_us: int = Query(1_800_000_000, ge=0),
    max_points: int = Query(500, ge=2, le=2000),
) -> TelemetryHistory:
    _range(start_us, end_us)
    items = [
        x
        for x in request.app.state.runtime.telemetry
        if x.mission_id == mission_id
        and x.channel == channel
        and start_us <= x.mission_time_us <= end_us
    ]
    from garuda_api.decimation import lttb

    selected = lttb(items, max_points, lambda x: float(x.mission_time_us), lambda x: x.value)
    return TelemetryHistory(
        mission_id=mission_id, channel=channel, items=selected, decimated=len(selected) < len(items)
    )


@router.get("/twin/current", response_model=TwinHistory)
async def current_twin(mission_id: UUID, request: Request) -> TwinHistory:
    return TwinHistory(
        mission_id=mission_id,
        items=[x for x in request.app.state.runtime.twins if x.mission_id == mission_id][-1:],
    )


@router.get("/twin/history", response_model=TwinHistory)
async def twin_history(
    mission_id: UUID,
    request: Request,
    start_us: int = Query(0, ge=0),
    end_us: int = Query(1_800_000_000, ge=0),
    max_points: int = Query(500, ge=2, le=2000),
) -> TwinHistory:
    _range(start_us, end_us)
    items = [
        x
        for x in request.app.state.runtime.twins
        if x.mission_id == mission_id and start_us <= x.mission_time_us <= end_us
    ]
    return TwinHistory(
        mission_id=mission_id, items=items[:max_points], decimated=len(items) > max_points
    )


@router.get("/health/current", response_model=HealthHistory)
async def current_health(mission_id: UUID, request: Request) -> HealthHistory:
    return HealthHistory(
        mission_id=mission_id,
        items=[x for x in request.app.state.runtime.health if x.mission_id == mission_id][-1:],
    )


@router.get("/health/history", response_model=HealthHistory)
async def health_history(
    mission_id: UUID,
    request: Request,
    start_us: int = Query(0, ge=0),
    end_us: int = Query(1_800_000_000, ge=0),
    max_points: int = Query(500, ge=2, le=2000),
) -> HealthHistory:
    _range(start_us, end_us)
    items = [
        x
        for x in request.app.state.runtime.health
        if x.mission_id == mission_id and start_us <= x.mission_time_us <= end_us
    ]
    return HealthHistory(
        mission_id=mission_id, items=items[:max_points], decimated=len(items) > max_points
    )


@router.get("/events", response_model=EventList)
async def events(mission_id: UUID, request: Request) -> EventList:
    return EventList(
        mission_id=mission_id,
        items=[x for x in request.app.state.runtime.events if x.mission_id == mission_id],
    )


@router.get("/advisories", response_model=AdvisoryList)
async def advisories(mission_id: UUID, request: Request) -> AdvisoryList:
    event_ids = {x.event_id for x in request.app.state.runtime.events if x.mission_id == mission_id}
    return AdvisoryList(
        mission_id=mission_id,
        items=[x for x in request.app.state.runtime.advisories if x.event_id in event_ids],
    )


@router.get("/metadata", response_model=RuntimeMetadata)
async def metadata() -> RuntimeMetadata:
    return RuntimeMetadata(
        versions=[
            ComponentVersion(component="contracts", version="0.2.0"),
            ComponentVersion(component="twin", version="0.2.0"),
        ]
    )


@router.get("/system/status", response_model=SystemStatus)
async def system_status(request: Request) -> SystemStatus:
    reasons = request.app.state.degraded_reasons
    model_degraded = request.app.state.analytics.circuit.open
    persistence = current_status(request.app.state)
    if not persistence.database_available and not reasons:
        reasons = ["database_unavailable"]
    return SystemStatus(
        health=SystemHealth(
            service="api",
            state=ServiceState.DEGRADED if reasons or model_degraded else ServiceState.HEALTHY,
            ready=not reasons,
        ),
        counters=request.app.state.runtime.counters,
        versions=[ComponentVersion(component="api", version="0.4.0")],
        degraded=DegradedMode(
            active=bool(reasons) or model_degraded,
            reason=",".join(reasons) or request.app.state.analytics.circuit.reason,
            rule_only=model_degraded,
            persistence_spooling=persistence.backlog_batches > 0,
            rul_available=not model_degraded,
        ),
        persistence=persistence,
    )
