"""Deterministic Phase 2 rule-only subsystem health calculation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from garuda_contracts.common import RecordMetadata, SourceKind
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.twin import TwinSnapshot

from .core import SUBSYSTEMS, subsystem_for_channel


def rule_only_health(
    snapshot: TwinSnapshot, ingest_timestamp: datetime | None = None
) -> HealthSnapshot:
    """Apply the configured health formula with unavailable analytics terms set to zero."""
    scores: dict[str, float] = {}
    for subsystem in SUBSYSTEMS:
        members = [
            state
            for state in snapshot.channels
            if subsystem_for_channel(state.channel) == subsystem
        ]
        residual_severity = sum(
            min(100.0, abs(state.normalized_residual or 0.0) * 10.0) for state in members
        ) / max(1, len(members))
        if subsystem == "sensor_data_quality":
            residual_severity = 100.0 * (1.0 - snapshot.confidence.overall)
        # Phase 2 has no trained analytics. Persistence, probability, and trend terms are explicitly zero.
        anomaly_persistence = fault_probability = trend_severity = 0.0
        penalty = (
            0.35 * residual_severity
            + 0.25 * anomaly_persistence
            + 0.25 * fault_probability
            + 0.15 * trend_severity
        )
        scores[subsystem] = max(0.0, min(100.0, 100.0 - penalty))
    mean = sum(scores.values()) / len(scores)
    overall = min(mean, 0.65 * min(scores.values()) + 0.35 * mean)
    ingest = ingest_timestamp or datetime.now(UTC)
    source_time = datetime(2000, 1, 1, tzinfo=UTC) + timedelta(
        microseconds=snapshot.mission_time_us
    )
    return HealthSnapshot(
        mission_id=snapshot.mission_id,
        mission_time_us=snapshot.mission_time_us,
        overall=overall,
        metadata=RecordMetadata(
            schema_version="1.0.0",
            source_timestamp=source_time,
            ingest_timestamp=ingest,
            sequence=snapshot.metadata.sequence,
            config_version=snapshot.metadata.config_version,
            model_version=None,
            source=SourceKind.RULE,
        ),
        **scores,
    )
