"""Digital-twin state contracts."""

from uuid import UUID

from pydantic import Field

from garuda_contracts.common import Probability, PublicModel, Quality, RecordMetadata, Unit


class ChannelState(PublicModel):
    """Synchronized measured and expected channel state."""

    channel: str = Field(description="Stable channel name.")
    unit: Unit = Field(description="Canonical SI unit.")
    measured: float | None = Field(default=None, description="Original measurement.")
    expected: float = Field(description="Physics-expected value.")
    residual: float | None = Field(default=None, description="Measured minus expected.")
    normalized_residual: float | None = Field(
        default=None, description="Residual divided by healthy scale."
    )
    filtered: float | None = Field(default=None, description="Robust filtered estimate.")
    trend: float | None = Field(
        default=None, description="Recent change rate in SI units per second."
    )
    freshness_us: int = Field(ge=0, description="Age in microseconds.")
    quality: Quality = Field(description="Current quality.")
    confidence: Probability = Field(description="State confidence.")
    is_estimated: bool = Field(description="Whether filtered state relies on estimation.")


class SubsystemState(PublicModel):
    """Named subsystem state and confidence."""

    name: str = Field(description="Subsystem name.")
    confidence: Probability = Field(description="Subsystem confidence.")
    degraded: bool = Field(description="Whether subsystem state is degraded.")


class TwinConfidence(PublicModel):
    """Aggregate twin confidence detail."""

    overall: Probability = Field(description="Overall confidence.")
    available_channels: int = Field(ge=0, description="Available channel count.")
    total_channels: int = Field(ge=1, description="Configured channel count.")


class TwinSnapshot(PublicModel):
    """Twin state at one deterministic analysis tick."""

    mission_id: UUID = Field(description="Owning mission.")
    mission_time_us: int = Field(ge=0, description="Mission-relative analysis time.")
    channels: list[ChannelState] = Field(description="Channel states.")
    subsystems: list[SubsystemState] = Field(description="Subsystem states.")
    confidence: TwinConfidence = Field(description="Aggregate confidence.")
    metadata: RecordMetadata = Field(description="Record provenance.")
