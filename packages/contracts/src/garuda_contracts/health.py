"""Seven-subsystem health contract."""

from uuid import UUID

from pydantic import Field

from garuda_contracts.common import PublicModel, RecordMetadata, Score


class HealthSnapshot(PublicModel):
    """Exactly seven subsystem scores and conservative overall health."""

    mission_id: UUID = Field(description="Owning mission.")
    mission_time_us: int = Field(ge=0, description="Mission-relative analysis time.")
    combustion: Score
    cooling: Score
    lubrication: Score
    fuel_injection: Score
    vibration: Score
    electrical: Score
    sensor_data_quality: Score
    overall: Score
    metadata: RecordMetadata = Field(description="Record provenance.")
