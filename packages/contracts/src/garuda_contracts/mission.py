"""Mission records and control contracts."""

from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import Field

from garuda_contracts.common import PublicModel, RecordMetadata, UtcDatetime


class MissionProfile(StrEnum):
    """Supported deterministic mission profile."""

    ENDURANCE = "endurance"
    HIGH_ALTITUDE = "high_altitude"
    HOT_WEATHER = "hot_weather"
    RAPID_THROTTLE = "rapid_throttle"


class MissionState(StrEnum):
    """Mission execution state."""

    CONFIGURED = "configured"
    RUNNING = "running"
    STOPPED = "stopped"
    COMPLETED = "completed"
    FAILED = "failed"


class MissionConfig(PublicModel):
    """Versioned deterministic mission input."""

    profile: MissionProfile = Field(description="Mission command profile.")
    seed: int = Field(ge=0, description="Deterministic random seed.")
    duration_us: int = Field(gt=0, description="Mission duration in microseconds.")
    engine_config_version: str = Field(description="Engine configuration version.")
    fault_schedule_version: str = Field(description="Fault schedule version.")


class MissionControl(PublicModel):
    """Validated mission start or stop command."""

    action: str = Field(pattern="^(start|stop)$", description="Requested mission action.")
    transport: Literal["simulator", "socketcan", "capture"] = "simulator"
    config: MissionConfig | None = Field(
        default=None, description="Required configuration for start."
    )


class MissionStatus(PublicModel):
    """Current mission execution status."""

    mission_id: UUID = Field(description="Deterministic UUIDv5 mission identifier.")
    state: MissionState = Field(description="Current mission state.")
    mission_time_us: int = Field(ge=0, description="Mission-relative time in microseconds.")


class Mission(PublicModel):
    """Persisted mission metadata."""

    mission_id: UUID = Field(description="Deterministic UUIDv5 mission identifier.")
    metadata: RecordMetadata = Field(description="Record provenance.")
    config: MissionConfig = Field(description="Mission inputs.")
    started_at: UtcDatetime | None = Field(default=None, description="UTC start time.")
    ended_at: UtcDatetime | None = Field(default=None, description="UTC end time.")
    operator_notes: str | None = Field(
        default=None, max_length=2000, description="Optional operator notes."
    )
