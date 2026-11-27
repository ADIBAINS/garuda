"""Runtime adapters connecting simulator/CAN frames to the shared pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from garuda_advisories import AdvisoryTable
from garuda_analytics import AnalyticsEngine, AnalyticsResult
from garuda_can_gateway import DecodedFrame, MissionRegistry, ReorderGateway, default_catalog
from garuda_contracts.common import Unit
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.stream import EventPayload, HealthPayload, TwinPayload
from garuda_contracts.telemetry import QuarantineRecord, TelemetrySample
from garuda_contracts.twin import TwinSnapshot
from garuda_twin_core import DigitalTwin

from garuda_api.pipeline import ProcessingPipeline
from garuda_api.runtime import RuntimeState

_TELEMETRY_LIMIT = 200_000
_FRAME_LIMIT = 200_000
_SNAPSHOT_LIMIT = 5_000
_EVENT_LIMIT = 1_000


def _bounded_append[T](items: list[T], item: T, limit: int) -> None:
    items.append(item)
    del items[: max(0, len(items) - limit)]


def _bounded_extend[T](items: list[T], values: list[T], limit: int) -> None:
    items.extend(values)
    del items[: max(0, len(items) - limit)]


@dataclass(frozen=True)
class RuntimeClock:
    """Wall-clock boundary used by live synthetic runtime processing."""

    def now(self) -> datetime:
        """Return an aware UTC ingest timestamp."""
        return datetime.now(UTC)


class RuntimePersistence:
    """Bounded in-memory persistence adapter for live dashboard/runtime APIs."""

    def __init__(self, runtime: RuntimeState) -> None:
        """Initialize the adapter with shared runtime state."""
        self.runtime = runtime

    async def persist_frame(self, frame: DecodedFrame, samples: list[TelemetrySample]) -> None:
        """Record accepted frames and latest telemetry samples."""
        frames = self.runtime.raw_frames.setdefault(frame.mission_id, [])
        _bounded_append(frames, frame.raw, _FRAME_LIMIT)
        _bounded_extend(self.runtime.telemetry, samples, _TELEMETRY_LIMIT)
        if self.runtime.store is not None:
            await self.runtime.store.persist_frame(frame, samples)

    async def persist_quarantine(self, record: QuarantineRecord) -> None:
        """Record quarantine evidence in the runtime audit trail."""
        self.runtime.audit.append(f"quarantine:{record.reason}:{record.raw_hex[:24]}")
        if self.runtime.store is not None:
            await self.runtime.store.persist_quarantine(record)

    async def persist_snapshots(self, twin: TwinSnapshot, health: HealthSnapshot) -> None:
        """Record latest twin and health snapshots for REST history."""
        _bounded_append(self.runtime.twins, twin, _SNAPSHOT_LIMIT)
        _bounded_append(self.runtime.health, health, _SNAPSHOT_LIMIT)
        if self.runtime.store is not None:
            await self.runtime.store.persist_snapshots(twin, health)


class RuntimePublisher:
    """Typed stream publisher backed by the bounded reconnect journal."""

    def __init__(self, runtime: RuntimeState) -> None:
        """Initialize the publisher with shared runtime state."""
        self.runtime = runtime

    async def publish(self, twin: TwinSnapshot, health: HealthSnapshot) -> None:
        """Publish twin and health updates to the reconnect journal."""
        envelopes = (
            self.runtime.journal.append(TwinPayload(data=twin), twin.mission_id),
            self.runtime.journal.append(HealthPayload(data=health), health.mission_id),
        )
        if self.runtime.store is not None:
            for envelope in envelopes:
                await self.runtime.store.persist_stream(envelope)


class RuntimeAnalyticsSink:
    """Persist derived analytics emitted by the sole processing pipeline."""

    def __init__(self, runtime: RuntimeState, advisory_table: AdvisoryTable | None) -> None:
        """Initialize the sink with runtime state and reviewed advisory rules."""
        self.runtime = runtime
        self.advisory_table = advisory_table

    async def __call__(self, result: AnalyticsResult) -> None:
        """Store event, RUL and advisory outputs without reading simulator truth."""
        if result.rul is not None:
            _bounded_append(self.runtime.rul, result.rul, _SNAPSHOT_LIMIT)
            if self.runtime.store is not None:
                await self.runtime.store.persist_rul(result.rul)
        if result.event is None:
            return
        event = result.event
        for index, existing in enumerate(self.runtime.events):
            if existing.event_id == event.event_id:
                self.runtime.events[index] = event.model_copy(
                    update={"acknowledged": existing.acknowledged}
                )
                if self.runtime.store is not None:
                    await self.runtime.store.persist_event(self.runtime.events[index])
                break
        else:
            _bounded_append(self.runtime.events, event, _EVENT_LIMIT)
            envelope = self.runtime.journal.append(EventPayload(data=event), event.mission_id)
            if self.runtime.store is not None:
                await self.runtime.store.persist_event(event)
                await self.runtime.store.persist_stream(envelope)
        if self.advisory_table is None:
            return
        advisory = self.advisory_table.match(event)
        if advisory is not None and not any(
            item.advisory_id == advisory.advisory_id for item in self.runtime.advisories
        ):
            _bounded_append(self.runtime.advisories, advisory, _EVENT_LIMIT)
            if self.runtime.store is not None:
                await self.runtime.store.persist_advisory(
                    advisory, event.mission_id, event.detected_us, advisory.source.version
                )


def create_runtime_pipeline(
    runtime: RuntimeState,
    analytics: AnalyticsEngine,
    mission_id: UUID,
    advisory_table: AdvisoryTable | None = None,
) -> ProcessingPipeline:
    """Create a mission-registered live pipeline writing to runtime state."""
    catalog = default_catalog()
    registry = MissionRegistry()
    registry.register(mission_id)
    channels = {
        channel.name: (Unit(channel.unit), round(1_000_000 / group.rate_hz))
        for group in catalog.groups
        for channel in group.channels
    }
    return ProcessingPipeline(
        ReorderGateway(catalog, registry),
        DigitalTwin(channels),
        RuntimePersistence(runtime),
        RuntimePublisher(runtime),
        analytics,
        RuntimeAnalyticsSink(runtime, advisory_table),
    )
