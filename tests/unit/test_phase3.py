"""Focused deterministic Phase 3 analytics tests."""
# ruff: noqa: D101, D102, D103, D107

import shutil
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from garuda_analytics import (
    ArtifactRuntime,
    CircuitBreaker,
    FeatureExtractor,
    ModelArtifactError,
    degradation_indicator,
    evaluate_rules,
)
from garuda_can_gateway import default_catalog
from garuda_contracts.common import Quality, RecordMetadata, SourceKind, Unit
from garuda_contracts.twin import ChannelState, SubsystemState, TwinConfidence, TwinSnapshot


def snapshot(values: dict[str, float], t: int = 0) -> TwinSnapshot:
    channels = []
    for name, value in values.items():
        channels.append(
            ChannelState(
                channel=name,
                unit=Unit.KELVIN if name.startswith(("cht", "oil_temperature")) else Unit.ONE,
                measured=value,
                expected=400 if name.startswith("cht") else value,
                residual=value - (400 if name.startswith("cht") else value),
                normalized_residual=(value - 400) / 3 if name.startswith("cht") else 0,
                filtered=value,
                trend=0,
                freshness_us=0,
                quality=Quality.GOOD,
                confidence=1,
                is_estimated=False,
            )
        )
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return TwinSnapshot(
        mission_id=uuid4(),
        mission_time_us=t,
        channels=channels,
        subsystems=[SubsystemState(name="x", confidence=1, degraded=False)],
        confidence=TwinConfidence(
            overall=1, available_channels=len(channels), total_channels=len(channels)
        ),
        metadata=RecordMetadata(
            schema_version="1",
            source_timestamp=now,
            ingest_timestamp=now,
            sequence=t,
            config_version="1",
            source=SourceKind.LIVE_CAN,
        ),
    )


def schema() -> tuple[str, ...]:
    return FeatureExtractor(
        tuple(c.name for g in default_catalog().groups for c in g.channels)
    ).schema


def test_features_fixed_sorted_and_deterministic() -> None:
    e1 = FeatureExtractor(("cht_2", "cht_1"))
    e2 = FeatureExtractor(("cht_2", "cht_1"))
    s = snapshot({"cht_1": 401, "cht_2": 402})
    a = e1.update(s)
    b = e2.update(s)
    assert (
        a.schema == tuple(sorted(a.schema))
        and a == b
        and any("missing_fraction" in x for x in a.schema)
    )


def test_degradation_indicator_uses_worst_required_signal_and_is_bounded() -> None:
    assert degradation_indicator([0.0, 8.0]) == 20.0
    assert degradation_indicator([0.0, 20.0]) == 0.0
    assert degradation_indicator([]) == 100.0


def test_isolated_cht_drift_distinguished_from_cooling() -> None:
    hits = evaluate_rules(
        snapshot({"cht_1": 430, "cht_2": 400, "cht_3": 400, "oil_temperature": 380})
    )
    assert any(h.family.value == "sensor_failure" for h in hits) and not any(
        h.family.value == "cooling_degradation" for h in hits
    )
    hits = evaluate_rules(snapshot({"cht_1": 430, "cht_2": 430, "oil_temperature": 390}))
    assert any(h.family.value == "cooling_degradation" for h in hits)


def test_artifact_and_circuit(tmp_path: Path) -> None:
    runtime = ArtifactRuntime(Path("training/registry/phase3-v1"), schema())
    assert runtime.version == "phase3-v1"
    shutil.copytree("training/registry/phase3-v1", tmp_path / "bad")
    (tmp_path / "bad" / "classifier.joblib").write_bytes(b"bad")
    with pytest.raises(ModelArtifactError):
        ArtifactRuntime(tmp_path / "bad", schema())
    c = CircuitBreaker()
    c.success(0)
    c.success(1)
    c.success(2)
    assert not c.open
    c.heartbeat(5_000_003)
    assert c.open
    c.success(6)
    c.success(7)
    c.success(8)
    assert not c.open
    c.force(True, 9)
    assert c.open
