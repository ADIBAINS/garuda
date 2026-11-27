"""Telemetry boundary records."""

from uuid import UUID

from pydantic import Field

from garuda_contracts.common import PublicModel, Quality, RecordMetadata, Unit, UtcDatetime


class TelemetrySample(PublicModel):
    """A decoded canonical telemetry sample."""

    mission_id: UUID = Field(description="Owning mission.")
    mission_time_us: int = Field(ge=0, description="Mission-relative timestamp.")
    can_id: int = Field(ge=0, le=536870911, description="CAN extended identifier.")
    channel: str = Field(description="Stable channel name.")
    value: float = Field(description="Canonical SI value.")
    unit: Unit = Field(description="Canonical SI unit.")
    quality: Quality = Field(description="Sample quality.")
    metadata: RecordMetadata = Field(description="Record provenance.")


class TelemetrySummary(PublicModel):
    """Bounded summary of recent channel telemetry."""

    mission_id: UUID = Field(description="Owning mission.")
    channel: str = Field(description="Stable channel name.")
    latest: float = Field(description="Latest canonical value.")
    minimum: float = Field(description="Window minimum.")
    maximum: float = Field(description="Window maximum.")
    mean: float = Field(description="Window arithmetic mean.")
    samples: int = Field(ge=1, description="Samples represented.")


class QuarantineRecord(PublicModel):
    """Evidence for a rejected or late CAN frame."""

    mission_id: UUID | None = Field(default=None, description="Mission when recoverable.")
    observed_at: UtcDatetime = Field(description="UTC observation time.")
    reason: str = Field(description="Machine-readable rejection reason.")
    raw_hex: str = Field(
        pattern="^[0-9a-fA-F]*$", description="Original frame bytes as hexadecimal."
    )
    sequence: int | None = Field(default=None, ge=0, description="Sequence when decodable.")
