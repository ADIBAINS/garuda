"""Shared enums and provenance records."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


def _validate_utc(value: datetime) -> datetime:
    """Reject naive and non-UTC public boundary timestamps."""
    if value.tzinfo is None or value.utcoffset() != UTC.utcoffset(value):
        raise ValueError("timestamp must be timezone-aware UTC")
    return value


Score = Annotated[float, Field(ge=0, le=100, description="Bounded score from zero to 100.")]
Probability = Annotated[float, Field(ge=0, le=1, description="Probability from zero to one.")]
UtcDatetime = Annotated[
    datetime,
    Field(description="Timezone-aware UTC timestamp."),
    AfterValidator(lambda value: _validate_utc(value)),
]


class Quality(StrEnum):
    """Telemetry quality classification."""

    GOOD = "good"
    ESTIMATED = "estimated"
    STALE = "stale"
    UNAVAILABLE = "unavailable"
    INVALID = "invalid"


class Severity(StrEnum):
    """Operational severity classification."""

    INFO = "info"
    WATCH = "watch"
    WARNING = "warning"
    CRITICAL = "critical"


class Lifecycle(StrEnum):
    """Fault-event lifecycle state."""

    NORMAL = "normal"
    WATCH = "watch"
    WARNING = "warning"
    CRITICAL = "critical"
    RECOVERING = "recovering"
    RESOLVED = "resolved"


class SourceKind(StrEnum):
    """Origin of a public record."""

    SIMULATOR = "simulator"
    LIVE_CAN = "live_can"
    REPLAY = "replay"
    RULE = "rule"
    MODEL = "model"


class Unit(StrEnum):
    """Supported canonical SI unit symbols."""

    ONE = "1"
    RPM = "rpm"
    KELVIN = "K"
    PASCAL = "Pa"
    KILOGRAM_PER_SECOND = "kg/s"
    METER_PER_SECOND_SQUARED = "m/s²"
    VOLT = "V"
    AMPERE = "A"
    METRE = "m"
    SECOND = "s"
    RADIAN = "rad"


class PublicModel(BaseModel):
    """Strict base for all public records."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class RecordMetadata(PublicModel):
    """Version and provenance metadata present at public boundaries."""

    schema_version: str = Field(description="Contract schema version.")
    source_timestamp: UtcDatetime = Field(description="UTC-aware source timestamp.")
    ingest_timestamp: UtcDatetime = Field(description="UTC-aware ingest timestamp.")
    sequence: int = Field(ge=0, description="Monotonic source sequence.")
    config_version: str = Field(description="Configuration version.")
    model_version: str | None = Field(default=None, description="Model version when applicable.")
    source: SourceKind = Field(description="Record origin.")
    synthetic: bool = Field(
        default=True, description="Whether this record contains synthetic data."
    )


class ChannelDescriptor(PublicModel):
    """Metadata describing a measured channel."""

    name: str = Field(description="Stable channel name.")
    unit: Unit = Field(description="Canonical SI unit.")
    minimum: float | None = Field(default=None, description="Expected inclusive minimum.")
    maximum: float | None = Field(default=None, description="Expected inclusive maximum.")
    expected_period_us: int = Field(gt=0, description="Expected sample period in microseconds.")
