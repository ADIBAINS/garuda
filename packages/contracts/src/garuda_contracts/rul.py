"""Synthetic remaining-useful-life contracts."""

from enum import StrEnum
from uuid import UUID

from pydantic import Field, model_validator

from garuda_contracts.common import Probability, PublicModel, RecordMetadata
from garuda_contracts.faults import FaultFamily


class RulUnavailableReason(StrEnum):
    """Explicit reason an estimate is suppressed."""

    INSUFFICIENT_HISTORY = "insufficient_history"
    NON_MONOTONIC = "non_monotonic"
    POOR_FIT = "poor_fit"
    OUTSIDE_HORIZON = "outside_horizon"
    ML_UNAVAILABLE = "ml_unavailable"
    CHANNELS_UNAVAILABLE = "channels_unavailable"


class RulEstimate(PublicModel):
    """Simulation-calibrated RUL estimate or explicit suppression."""

    mission_id: UUID
    family: FaultFamily
    median_seconds: float | None = Field(default=None, gt=0)
    lower_seconds: float | None = Field(default=None, gt=0)
    upper_seconds: float | None = Field(default=None, gt=0)
    confidence: Probability | None = None
    unavailable_reason: RulUnavailableReason | None = None
    model_version: str
    metadata: RecordMetadata

    @model_validator(mode="after")
    def validate_availability(self) -> "RulEstimate":
        """Require either a complete interval or an unavailable reason."""
        values = (self.median_seconds, self.lower_seconds, self.upper_seconds, self.confidence)
        if (all(value is not None for value in values)) == (self.unavailable_reason is not None):
            raise ValueError("provide either a complete estimate or unavailable_reason")
        return self
