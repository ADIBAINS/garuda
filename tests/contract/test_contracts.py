"""Canonical contract semantics tests."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from garuda_contracts.common import Quality, SourceKind, Unit
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.mission import MissionConfig, MissionProfile
from garuda_contracts.telemetry import TelemetrySample
from pydantic import ValidationError


def test_enum_and_numeric_bounds() -> None:
    """Enums and bounded health scores reject invalid values."""
    assert (
        MissionConfig(
            profile=MissionProfile.ENDURANCE,
            seed=0,
            duration_us=1,
            engine_config_version="v1",
            fault_schedule_version="v1",
        ).profile
        == MissionProfile.ENDURANCE
    )
    with pytest.raises(ValidationError):
        HealthSnapshot(
            mission_id="00000000-0000-0000-0000-000000000000",
            mission_time_us=0,
            combustion=101,
            cooling=100,
            lubrication=100,
            fuel_injection=100,
            vibration=100,
            electrical=100,
            sensor_data_quality=100,
            overall=100,
            metadata={},
        )


def test_required_optional_and_datetime_encoding() -> None:
    """Required fields remain required and UTC datetimes serialize as date-time strings."""
    now = datetime(2026, 1, 1, tzinfo=UTC)
    sample = TelemetrySample(
        mission_id="00000000-0000-0000-0000-000000000000",
        mission_time_us=0,
        can_id=1,
        channel="rpm",
        value=1000,
        unit=Unit.RPM,
        quality=Quality.GOOD,
        metadata={
            "schema_version": "1",
            "source_timestamp": now,
            "ingest_timestamp": now,
            "sequence": 0,
            "config_version": "v1",
            "source": SourceKind.SIMULATOR,
        },
    )
    assert sample.model_dump(mode="json")["metadata"]["source_timestamp"] == "2026-01-01T00:00:00Z"
    with pytest.raises(ValidationError):
        TelemetrySample.model_validate({})
    invalid = sample.model_dump()
    invalid["metadata"]["source_timestamp"] = datetime(2026, 1, 1)
    with pytest.raises(ValidationError):
        TelemetrySample.model_validate(invalid)
    schema = TelemetrySample.model_json_schema()
    assert "metadata" in schema["required"]


def test_alias_population_policy() -> None:
    """Canonical names are accepted and unknown aliases are forbidden."""
    with pytest.raises(ValidationError):
        MissionConfig.model_validate(
            {
                "profile": "endurance",
                "randomSeed": 1,
                "duration_us": 1,
                "engine_config_version": "v1",
                "fault_schedule_version": "v1",
            }
        )


def test_schema_descriptions_and_null_semantics() -> None:
    """Generated schemas retain descriptions and distinguish nullable optional fields."""
    schema = json.loads((Path("packages/contracts/schema/Mission.json")).read_text())
    assert schema["title"] == "Mission"
    assert schema["description"]
    notes = schema["properties"]["operator_notes"]
    assert notes["default"] is None and any(
        branch.get("type") == "null" for branch in notes["anyOf"]
    )
