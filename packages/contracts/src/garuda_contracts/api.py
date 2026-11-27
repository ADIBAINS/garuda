"""Typed bounded REST boundary models."""

from uuid import UUID

from pydantic import Field

from garuda_contracts.advisory import Advisory
from garuda_contracts.common import PublicModel
from garuda_contracts.faults import FaultEvent
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.mission import Mission, MissionStatus
from garuda_contracts.rul import RulEstimate
from garuda_contracts.system import ComponentVersion
from garuda_contracts.telemetry import TelemetrySample
from garuda_contracts.twin import TwinSnapshot


class MissionList(PublicModel):
    """Bounded mission list response."""

    items: list[Mission] = Field(max_length=100)
    total: int = Field(ge=0)


class TelemetryHistory(PublicModel):
    """One-mission bounded telemetry history."""

    mission_id: UUID
    channel: str
    items: list[TelemetrySample] = Field(max_length=2000)
    decimated: bool = False


class TwinHistory(PublicModel):
    """One-mission bounded twin snapshot history."""

    mission_id: UUID
    items: list[TwinSnapshot] = Field(max_length=2000)
    decimated: bool = False


class HealthHistory(PublicModel):
    """One-mission bounded health history."""

    mission_id: UUID
    items: list[HealthSnapshot] = Field(max_length=2000)
    decimated: bool = False


class EventList(PublicModel):
    """Bounded detected-event list; simulator ground truth is never included."""

    mission_id: UUID
    items: list[FaultEvent] = Field(max_length=500)


class AdvisoryList(PublicModel):
    """Bounded advisory list."""

    mission_id: UUID
    items: list[Advisory] = Field(max_length=500)


class ControlResult(PublicModel):
    """Typed result of a local simulator control request."""

    accepted: bool
    status: MissionStatus | None = None
    detail: str


class RuntimeMetadata(PublicModel):
    """Synthetic runtime model and configuration metadata."""

    synthetic: bool = True
    analytics_active: bool = False
    analytics_status: str = "not_yet_active"
    versions: list[ComponentVersion]


class RulList(PublicModel):
    """Bounded synthetic RUL history."""

    mission_id: UUID
    items: list["RulEstimate"] = Field(max_length=500)


class ModelMetadata(PublicModel):
    """Verified runtime artifact and explanation state."""

    model_version: str | None = None
    feature_version: str
    healthy: bool
    rule_only: bool
    reason: str
    shap_available: bool
    shap_unavailable_reason: str | None = None
    synthetic: bool = True


class ModelCircuitControl(PublicModel):
    """Demo-only logical ML outage control."""

    outage: bool
