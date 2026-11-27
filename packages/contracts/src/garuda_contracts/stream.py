"""Typed WebSocket stream envelope."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from garuda_contracts.common import PublicModel, UtcDatetime
from garuda_contracts.faults import FaultEvent
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.replay import ReplayProgress
from garuda_contracts.system import SystemStatus
from garuda_contracts.telemetry import TelemetrySummary
from garuda_contracts.twin import TwinSnapshot


class ResyncRequired(PublicModel):
    """Typed instruction to fetch bounded REST history."""

    type: Literal["resync_required"] = "resync_required"
    oldest_available_sequence: int = Field(ge=0)


class TelemetryPayload(PublicModel):
    """Telemetry stream payload."""

    type: Literal["telemetry"] = "telemetry"
    data: TelemetrySummary


class TwinPayload(PublicModel):
    """Twin stream payload."""

    type: Literal["twin"] = "twin"
    data: TwinSnapshot


class HealthPayload(PublicModel):
    """Health stream payload."""

    type: Literal["health"] = "health"
    data: HealthSnapshot


class EventPayload(PublicModel):
    """Fault-event stream payload."""

    type: Literal["event"] = "event"
    data: FaultEvent


class ReplayPayload(PublicModel):
    """Replay-progress stream payload."""

    type: Literal["replay"] = "replay"
    data: ReplayProgress


class SystemPayload(PublicModel):
    """System-status stream payload."""

    type: Literal["system"] = "system"
    data: SystemStatus


StreamPayload = Annotated[
    TelemetryPayload
    | TwinPayload
    | HealthPayload
    | EventPayload
    | ReplayPayload
    | SystemPayload
    | ResyncRequired,
    Field(discriminator="type"),
]


class StreamEnvelope(PublicModel):
    """Monotonically sequence-numbered WebSocket message."""

    stream_sequence: int = Field(ge=0)
    emitted_at: UtcDatetime
    mission_id: UUID | None = None
    payload: StreamPayload
