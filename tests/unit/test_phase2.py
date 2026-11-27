"""Portable Phase 2 twin, pipeline, and decimation tests."""
# ruff: noqa: D102, D103

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from garuda_api.decimation import lttb
from garuda_api.pipeline import MemoryPersistence, MemoryPublisher, ProcessingPipeline
from garuda_can_gateway import (
    MissionRegistry,
    ReorderGateway,
    decode,
    default_catalog,
    encode,
    telemetry,
)
from garuda_contracts.common import Quality, RecordMetadata, SourceKind, Unit
from garuda_contracts.telemetry import TelemetrySample
from garuda_twin_core import DigitalTwin, hampel_filter, rule_only_health


class Clock:
    """Fixed UTC test clock."""

    def now(self) -> datetime:
        return datetime(2026, 1, 1, tzinfo=UTC)


def channels() -> dict[str, tuple[Unit, int]]:
    catalog = default_catalog()
    return {
        channel.name: (Unit(channel.unit), round(1_000_000 / group.rate_hz))
        for group in catalog.groups
        for channel in group.channels
    }


def sample(
    channel: str, value: float, time_us: int, quality: Quality = Quality.GOOD
) -> TelemetrySample:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return TelemetrySample(
        mission_id=uuid4(),
        mission_time_us=time_us,
        can_id=1,
        channel=channel,
        value=value,
        unit=channels()[channel][0],
        quality=quality,
        metadata=RecordMetadata(
            schema_version="1",
            source_timestamp=now,
            ingest_timestamp=now,
            sequence=time_us,
            config_version="1",
            source=SourceKind.LIVE_CAN,
        ),
    )


def test_altitude_unit_and_hampel() -> None:
    assert Unit("m") is Unit.METRE
    assert hampel_filter([10, 10, 10, 100]) == 10
    catalog, registry, mission = default_catalog(), MissionRegistry(), uuid4()
    registry.register(mission)
    frame = encode(catalog, registry, mission, 0, 1, "environment", (1500.0, 280.0, 85000.0))
    assert telemetry(decode(catalog, registry, frame))[0].unit is Unit.METRE


def test_twin_quality_raw_estimation_trend_confidence_and_health() -> None:
    twin, mission = DigitalTwin(channels()), uuid4()
    twin.ingest([sample("rpm", 2000, 0), sample("throttle", 0.5, 0), sample("load", 0.7, 0)])
    first = twin.snapshot(mission, 0, 1, Clock().now())
    rpm = next(x for x in first.channels if x.channel == "rpm")
    assert rpm.measured == 2000 and rpm.residual is not None and not rpm.is_estimated
    twin.ingest([sample("rpm", 2100, 100_000)])
    second = twin.snapshot(mission, 100_000, 2, Clock().now())
    assert next(x for x in second.channels if x.channel == "rpm").trend > 0
    stale = twin.snapshot(mission, 200_000, 3, Clock().now())
    stale_rpm = next(x for x in stale.channels if x.channel == "rpm")
    assert (
        stale_rpm.quality is Quality.STALE and stale_rpm.is_estimated and stale_rpm.measured == 2100
    )
    unavailable = twin.snapshot(mission, 1_100_000, 4, Clock().now())
    unavailable_rpm = next(x for x in unavailable.channels if x.channel == "rpm")
    assert (
        unavailable_rpm.quality is Quality.UNAVAILABLE
        and unavailable_rpm.filtered is None
        and unavailable_rpm.confidence == 0
    )
    health = rule_only_health(second, Clock().now())
    assert 0 <= health.overall <= 100 and health.electrical <= 100
    twin.ingest([sample("unknown", 1, 0)] if False else [])


@pytest.mark.asyncio
async def test_pipeline_orders_flushes_quarantines_and_accounts() -> None:
    catalog, registry, mission = default_catalog(), MissionRegistry(), uuid4()
    registry.register(mission)
    gateway = ReorderGateway(catalog, registry)
    store, publisher = MemoryPersistence(), MemoryPublisher()
    pipeline = ProcessingPipeline(gateway, DigitalTwin(channels()), store, publisher)
    values = (1000.0, 0.5, 0.6)
    later = encode(catalog, registry, mission, 300_000, 2, "core", values)
    earlier = encode(catalog, registry, mission, 100_000, 1, "core", values)
    await pipeline.process_frame(later, Clock())
    await pipeline.process_frame(earlier, Clock())
    await pipeline.flush(Clock())
    assert [x[0].mission_time_us for x in store.frames] == [100_000, 300_000]
    assert gateway.counters.received == 2 and gateway.counters.persisted == 2
    malformed = later.__class__(later.can_id, b"bad")
    await pipeline.process_frame(malformed, Clock())
    assert store.quarantines and gateway.counters.quarantined == 1


def test_lttb_preserves_endpoints_and_bound() -> None:
    points = [(float(i), float((i % 5) ** 2)) for i in range(100)]
    result = lttb(points, 12, lambda p: p[0], lambda p: p[1])
    assert len(result) == 12 and result[0] == points[0] and result[-1] == points[-1]
