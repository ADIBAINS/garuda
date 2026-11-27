"""Replay session and control contracts."""

from enum import IntEnum, StrEnum
from uuid import UUID

from pydantic import Field, model_validator

from garuda_contracts.common import PublicModel


class ReplaySpeed(IntEnum):
    """Canonical production replay speed multiplier."""

    ONE = 1
    TWO = 2
    FIVE = 5
    TEN = 10


class ReplayState(StrEnum):
    """Replay lifecycle state."""

    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    COMPLETED = "completed"
    FAILED = "failed"


class ReplaySession(PublicModel):
    """Replay provenance and state."""

    replay_id: UUID
    mission_id: UUID
    speed: ReplaySpeed
    state: ReplayState
    source: str = "persisted_or_capture"
    synthetic: bool = True


class ReplayStart(PublicModel):
    """Create a replay for one owned mission."""

    mission_id: UUID
    speed: ReplaySpeed = ReplaySpeed.ONE


class ReplayControl(PublicModel):
    """Validated replay control request."""

    action: str = Field(pattern="^(pause|resume|stop|seek|speed)$")
    speed: ReplaySpeed | None = None
    seek_us: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_action_fields(self) -> "ReplayControl":
        """Require exactly the parameter relevant to the action."""
        if self.action == "seek" and self.seek_us is None:
            raise ValueError("seek requires seek_us")
        if self.action == "speed" and self.speed is None:
            raise ValueError("speed action requires speed")
        return self


class ReplayProgress(PublicModel):
    """Current deterministic replay progress."""

    replay_id: UUID
    mission_id: UUID
    mission_time_us: int = Field(ge=0)
    total_time_us: int = Field(gt=0)
    frames_replayed: int = Field(ge=0)
    speed: ReplaySpeed
    state: ReplayState


class ReplayList(PublicModel):
    """Bounded replay session listing."""

    items: list[ReplaySession] = Field(max_length=100)
    total: int = Field(ge=0)
