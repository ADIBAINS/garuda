"""Fault, evidence, and isolated ground-truth records."""

from enum import StrEnum
from uuid import UUID

from pydantic import Field

from garuda_contracts.common import (
    Lifecycle,
    Probability,
    PublicModel,
    RecordMetadata,
    Severity,
    Unit,
    UtcDatetime,
)


class FaultFamily(StrEnum):
    """Exactly seven public synthetic fault families."""

    MISFIRE = "misfire"
    INJECTOR_ABNORMALITY = "injector_abnormality"
    COOLING_DEGRADATION = "cooling_degradation"
    LUBRICATION_ISSUE = "lubrication_issue"
    SENSOR_FAILURE = "sensor_failure"
    COMBUSTION_INSTABILITY = "combustion_instability"
    ABNORMAL_VIBRATION = "abnormal_vibration"


class Evidence(PublicModel):
    """Human-readable signal evidence for diagnosis."""

    signal: str = Field(description="Contributing signal.")
    direction: str = Field(
        pattern="^(high|low|rising|falling|inconsistent)$", description="Evidence direction."
    )
    measured: float | None = Field(default=None, description="Measured value.")
    expected: float | None = Field(default=None, description="Expected value.")
    residual: float | None = Field(default=None, description="Residual value.")
    trend: float | None = Field(default=None, description="Trend value.")
    unit: Unit = Field(description="Canonical SI unit.")
    confidence: Probability = Field(description="Evidence confidence.")
    source: str = Field(description="Rule, physics, or model evidence source.")


class RankedDiagnosis(PublicModel):
    """One ranked diagnostic candidate."""

    family: FaultFamily = Field(description="Candidate fault family.")
    probability: Probability = Field(description="Calibrated synthetic probability.")
    rank: int = Field(ge=1, le=7, description="One-based rank.")
    evidence: list[Evidence] = Field(max_length=5, description="Top evidence signals.")


class FaultEvent(PublicModel):
    """Detected synthetic fault lifecycle event."""

    event_id: UUID
    mission_id: UUID
    family: FaultFamily
    severity: Severity
    probability: Probability
    lifecycle: Lifecycle
    onset_us: int = Field(ge=0)
    detected_us: int = Field(ge=0)
    diagnoses: list[RankedDiagnosis] = Field(max_length=7)
    acknowledged: bool = False
    metadata: RecordMetadata


class GroundTruthEvent(PublicModel):
    """Simulator-only fault label forbidden from online analytics."""

    mission_id: UUID
    family: FaultFamily
    submode: str
    onset_us: int = Field(ge=0)
    duration_us: int | None = Field(default=None, gt=0)
    severity: Probability
    seed: int = Field(ge=0)


class EventAcknowledgement(PublicModel):
    """Immutable audit record acknowledging a detected event."""

    event_id: UUID
    acknowledged_at: UtcDatetime
    actor: str = Field(min_length=1)
    note: str | None = None
