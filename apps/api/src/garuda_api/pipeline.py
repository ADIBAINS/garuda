"""Single shared asynchronous live/replay processing pipeline."""
# ruff: noqa: D102, D107

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from garuda_analytics import AnalyticsEngine, AnalyticsResult
from garuda_can_gateway import DecodedFrame, RawCanFrame, ReorderGateway, telemetry
from garuda_contracts.common import SourceKind
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.telemetry import QuarantineRecord, TelemetrySample
from garuda_contracts.twin import TwinSnapshot
from garuda_twin_core import DigitalTwin, rule_only_health


class PipelineClock(Protocol):
    """Runtime/replay clock boundary."""

    def now(self) -> datetime: ...


class PipelinePersistence(Protocol):
    """Persistence boundary usable by database and in-memory adapters."""

    async def persist_frame(self, frame: DecodedFrame, samples: list[TelemetrySample]) -> None: ...
    async def persist_quarantine(self, record: QuarantineRecord) -> None: ...
    async def persist_snapshots(self, twin: TwinSnapshot, health: HealthSnapshot) -> None: ...


class PipelinePublisher(Protocol):
    """Typed stream publisher boundary."""

    async def publish(self, twin: TwinSnapshot, health: HealthSnapshot) -> None: ...


@dataclass
class MemoryPersistence:
    """Portable persistence adapter for tests and degraded runtime."""

    frames: list[tuple[DecodedFrame, list[TelemetrySample]]]
    quarantines: list[QuarantineRecord]
    twins: list[TwinSnapshot]
    health: list[HealthSnapshot]

    def __init__(self) -> None:
        self.frames, self.quarantines, self.twins, self.health = [], [], [], []

    async def persist_frame(self, frame: DecodedFrame, samples: list[TelemetrySample]) -> None:
        self.frames.append((frame, samples))

    async def persist_quarantine(self, record: QuarantineRecord) -> None:
        self.quarantines.append(record)

    async def persist_snapshots(self, twin: TwinSnapshot, health: HealthSnapshot) -> None:
        self.twins.append(twin)
        self.health.append(health)


@dataclass
class MemoryPublisher:
    """Portable publisher collecting typed snapshot pairs."""

    messages: list[tuple[TwinSnapshot, HealthSnapshot]]

    def __init__(self) -> None:
        self.messages = []

    async def publish(self, twin: TwinSnapshot, health: HealthSnapshot) -> None:
        self.messages.append((twin, health))


class ProcessingPipeline:
    """Decode/order/persist/twin/health/publish through exactly one entry point."""

    def __init__(
        self,
        gateway: ReorderGateway,
        twin: DigitalTwin,
        persistence: PipelinePersistence,
        publisher: PipelinePublisher,
        analytics: AnalyticsEngine | None = None,
        analytics_sink: Callable[[AnalyticsResult], Awaitable[None]] | None = None,
    ) -> None:
        self.gateway, self.twin = gateway, twin
        self.persistence, self.publisher, self.analytics = persistence, publisher, analytics
        self.analytics_sink = analytics_sink
        self._last_tick: dict[object, int] = {}

    async def process_frame(
        self,
        raw_frame: RawCanFrame,
        clock: PipelineClock,
        provenance: SourceKind = SourceKind.LIVE_CAN,
    ) -> int:
        """Process one transport frame and all ordered frames released by it."""
        result = self.gateway.ingest(raw_frame)
        for reason, raw in result.quarantined:
            await self.persistence.persist_quarantine(
                QuarantineRecord(observed_at=clock.now(), reason=reason, raw_hex=raw.data.hex())
            )
        return await self._process_released(result.accepted, clock, provenance)

    async def flush(
        self, clock: PipelineClock, provenance: SourceKind = SourceKind.LIVE_CAN
    ) -> int:
        """Process every buffered ordered frame through the same shared stages."""
        return await self._process_released(self.gateway.flush(), clock, provenance)

    async def _process_released(
        self, frames: tuple[DecodedFrame, ...], clock: PipelineClock, provenance: SourceKind
    ) -> int:
        processed = 0
        for frame in frames:
            samples = telemetry(frame, clock.now(), provenance)
            await self.persistence.persist_frame(frame, samples)
            self.gateway.counters.persisted += 1
            self.twin.ingest(samples)
            last = self._last_tick.get(frame.mission_id)
            if last is None or frame.mission_time_us >= last + self.twin.config.analysis_period_us:
                snapshot = self.twin.snapshot(
                    frame.mission_id, frame.mission_time_us, frame.sequence, clock.now(), provenance
                )
                # Analytics is a stage of this sole live/replay path, never a parallel consumer.
                analytics_result = (
                    self.analytics.process(snapshot, clock.now())
                    if self.analytics is not None
                    else None
                )
                health = (
                    analytics_result.health
                    if analytics_result is not None
                    else rule_only_health(snapshot, clock.now())
                )
                if analytics_result is not None and self.analytics_sink is not None:
                    await self.analytics_sink(analytics_result)
                await self.persistence.persist_snapshots(snapshot, health)
                await self.publisher.publish(snapshot, health)
                audit = getattr(self.publisher, "audit", None)
                if audit is not None and audit.failed:
                    self.gateway.counters.stream_failed = audit.failed
                else:
                    self.gateway.counters.streamed += 1
                self._last_tick[frame.mission_id] = frame.mission_time_us
            processed += 1
        return processed
