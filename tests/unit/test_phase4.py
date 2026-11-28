"""Portable deterministic Phase 4 replay, reporting, and resilience tests."""
# ruff: noqa: D101, D102, D103

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from garuda_api.persistence import SQLiteSpool
from garuda_api.pipeline import MemoryPersistence, MemoryPublisher, ProcessingPipeline
from garuda_api.resilience import InputPausedError, ResilientPersistence, ResilientPublisher
from garuda_can_gateway import MissionRegistry, ReorderGateway, default_catalog, encode
from garuda_contracts.common import SourceKind
from garuda_contracts.replay import ReplaySession, ReplaySpeed, ReplayState
from garuda_contracts.report import ReportFormat
from garuda_contracts.system import FrameCounters
from garuda_replay import ReplayOrchestrator
from garuda_reporting import ReportData, ReportStore
from garuda_twin_core import DigitalTwin


class Clock:
    def now(self) -> datetime:
        return datetime(2026, 1, 1, tzinfo=UTC)


def channels():
    return {
        channel.name: (channel.unit, round(1_000_000 / group.rate_hz))
        for group in default_catalog().groups
        for channel in group.channels
    }


def fixture():
    catalog, registry, mission = default_catalog(), MissionRegistry(), uuid4()
    registry.register(mission)
    frames = [
        encode(catalog, registry, mission, time, sequence, "core", (1000.0, 0.5, 0.6))
        for time, sequence in [(200_000, 2), (0, 0), (100_000, 1)]
    ]
    return catalog, registry, mission, frames


@pytest.mark.asyncio
async def test_replay_shared_pipeline_order_provenance_speeds_seek_and_pacing() -> None:
    catalog, registry, mission, frames = fixture()
    stores: list[MemoryPersistence] = []
    sleeps: list[float] = []

    def factory():
        store = MemoryPersistence()
        stores.append(store)
        return ProcessingPipeline(
            ReorderGateway(catalog, registry), DigitalTwin(channels()), store, MemoryPublisher()
        )

    async def sleeper(seconds: float) -> None:
        sleeps.append(seconds)

    session = ReplaySession(
        replay_id=uuid4(), mission_id=mission, speed=ReplaySpeed.TWO, state=ReplayState.CREATED
    )
    replay = ReplayOrchestrator(session, frames, registry, factory, sleeper=sleeper)
    result = await replay.run()
    assert result.state is ReplayState.COMPLETED
    assert [item[0].mission_time_us for item in stores[0].frames] == [0, 100_000, 200_000]
    assert all(
        s.metadata.source is SourceKind.REPLAY for _, samples in stores[0].frames for s in samples
    )
    assert sleeps == [0.05, 0.05]
    replay.session = replay.session.model_copy(update={"state": ReplayState.PAUSED})
    await replay.seek(100_000)
    assert replay.position == 2 and len(stores) == 2
    for speed in ReplaySpeed:
        replay.set_speed(speed)
        assert replay.session.speed is speed


@pytest.mark.asyncio
async def test_unthrottled_never_sleeps() -> None:
    catalog, registry, mission, frames = fixture()
    called = False

    async def sleeper(_: float) -> None:
        nonlocal called
        called = True

    def factory():
        return ProcessingPipeline(
            ReorderGateway(catalog, registry),
            DigitalTwin(channels()),
            MemoryPersistence(),
            MemoryPublisher(),
        )

    replay = ReplayOrchestrator(
        ReplaySession(
            replay_id=uuid4(), mission_id=mission, speed=ReplaySpeed.TEN, state=ReplayState.CREATED
        ),
        frames,
        registry,
        factory,
        sleeper=sleeper,
        unthrottled=True,
    )
    await replay.run()
    assert not called


def test_report_deterministic_content_checksum_and_safe_paths(tmp_path: Path) -> None:
    mission, report = uuid4(), uuid4()
    data = ReportData(
        mission_id=mission,
        schema_version="1",
        config_hash="a" * 64,
        model_hash=None,
        counters=FrameCounters(received=3, valid=3, persisted=3, replayed=3),
    )
    store = ReportStore(tmp_path)
    first = store.generate(report, data, (ReportFormat.HTML,))
    html = store.artifact(mission, report, "html").read_text()
    second = store.generate(report, data, (ReportFormat.HTML,))
    assert first.checksums == second.checksums
    assert "SYNTHETIC / SIMULATION-CALIBRATED" in html and "Input 3" in html
    with pytest.raises(ValueError):
        store.artifact(mission, report, "../../escape")


@pytest.mark.asyncio
async def test_spool_fallback_recovery_order_idempotency_and_full_pause(tmp_path: Path) -> None:
    calls: list[str] = []
    failing = True

    async def writer(key: str, _: bytes) -> None:
        if failing:
            raise OSError("db down")
        calls.append(key)

    spool = SQLiteSpool(tmp_path / "spool.db", 1_000_000)
    adapter = ResilientPersistence(writer, spool)
    await adapter._write("one", {"n": 1})
    await adapter._write("two", {"n": 2})
    await adapter._write("one", {"n": 1})
    assert spool.pending_count == 2 and adapter.state.circuit_open
    failing = False
    assert await adapter.recover() == 2
    assert calls == ["one", "two"] and not adapter.state.circuit_open
    full = ResilientPersistence(writer, SQLiteSpool(tmp_path / "full.db", 1))
    full.state.circuit_open = True
    with pytest.raises(InputPausedError):
        await full._write("blocked", {"large": "payload"})


@pytest.mark.asyncio
async def test_publisher_failure_audits_without_raising() -> None:
    async def fail(*_args):
        raise RuntimeError("client gone")

    publisher = ResilientPublisher(fail)
    # Structural objects are irrelevant because failure happens before access.
    await publisher.publish(None, None)  # type: ignore[arg-type]
    assert publisher.audit.failed == 1 and publisher.audit.backlog == 1


@pytest.mark.asyncio
async def test_recovery_after_lost_ack_and_capacity_pause(tmp_path: Path) -> None:
    import asyncio

    # The first database transaction commits before the connection drops.
    rows = {}
    available = False

    async def write(key: str, data: bytes) -> None:
        if available or key == "first":
            rows.setdefault(key, data)
        if not available:
            raise OSError("connection lost")

    spool = SQLiteSpool(tmp_path / "outage.db", 1_000_000)
    adapter = ResilientPersistence(write, spool)
    await adapter.submit("first", b"1")
    spool.cap_bytes = spool.state.bytes_used
    blocked = asyncio.create_task(adapter.submit("second", b"2"))
    await asyncio.sleep(0)
    assert adapter.input_paused and not blocked.done()
    available = True
    assert await adapter.recover() == 1
    await asyncio.wait_for(blocked, 1)
    assert list(rows.items()) == [("first", b"1"), ("second", b"2")]
    assert not spool.pending_count and not adapter.input_paused
