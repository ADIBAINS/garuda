"""API-owned async SQLAlchemy persistence boundary."""
# ruff: noqa: D102, D107

from __future__ import annotations

import hashlib
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
    select,
)
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative persistence base."""


class MissionRow(Base):
    """Registered mission and wire key."""

    __tablename__ = "missions"
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    mission_key: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    config_json: Mapped[str] = mapped_column(String, nullable=False)
    mission_json: Mapped[str | None] = mapped_column(String, nullable=True)
    status_json: Mapped[str | None] = mapped_column(String, nullable=True)


class RawFrameRow(Base):
    """Validated raw frame preserving exact bytes."""

    __tablename__ = "raw_frames"
    __table_args__ = (UniqueConstraint("mission_id", "sequence", "can_id"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    mission_id: Mapped[UUID] = mapped_column(ForeignKey("missions.mission_id"), nullable=False)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    sequence: Mapped[int] = mapped_column(BigInteger, nullable=False)
    can_id: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    ingest_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TelemetryRow(Base):
    """Canonical SI telemetry hypertable record."""

    __tablename__ = "telemetry_samples"
    __table_args__ = (
        UniqueConstraint(
            "mission_id",
            "mission_time_us",
            "sequence",
            "can_id",
            "channel",
            name="uq_sample_identity",
        ),
    )
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sequence: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    can_id: Mapped[int] = mapped_column(Integer, nullable=False)
    channel: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    ingest_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload_json: Mapped[str | None] = mapped_column(String, nullable=True)


class TwinSnapshotRow(Base):
    """Durable full twin payload with indexed mission time."""

    __tablename__ = "twin_snapshots"
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sequence: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingest_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    schema_version: Mapped[str] = mapped_column(String, nullable=False)
    config_version: Mapped[str] = mapped_column(String, nullable=False)
    model_version: Mapped[str | None] = mapped_column(String, nullable=True)
    provenance: Mapped[str] = mapped_column(String, nullable=False)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)


class HealthSnapshotRow(Base):
    """Durable full health payload with indexed mission time."""

    __tablename__ = "health_snapshots"
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sequence: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingest_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    schema_version: Mapped[str] = mapped_column(String, nullable=False)
    config_version: Mapped[str] = mapped_column(String, nullable=False)
    model_version: Mapped[str | None] = mapped_column(String, nullable=True)
    provenance: Mapped[str] = mapped_column(String, nullable=False)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)


class FaultEventRow(Base):
    """Durable fault event payload."""

    __tablename__ = "fault_events"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RulEstimateRow(Base):
    """Durable RUL payload."""

    __tablename__ = "rul_estimates"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AdvisoryRow(Base):
    """Durable advisory payload."""

    __tablename__ = "advisories"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AcknowledgementRow(Base):
    """Durable immutable event acknowledgement."""

    __tablename__ = "event_acknowledgements"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String, nullable=False)
    actor: Mapped[str] = mapped_column(String, nullable=False)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ReplaySessionRow(Base):
    """Durable replay session."""

    __tablename__ = "replay_sessions"
    replay_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    state: Mapped[str] = mapped_column(String, nullable=False)
    speed: Mapped[int] = mapped_column(Integer, nullable=False)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, nullable=False)
    frames_replayed: Mapped[int] = mapped_column(BigInteger, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StreamJournalRow(Base):
    """Durable bounded stream backfill record."""

    __tablename__ = "stream_journal"
    stream_sequence: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    emitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    mission_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True), nullable=True)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)


class RuntimeCounterRow(Base):
    """Latest durable frame counters."""

    __tablename__ = "runtime_counters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ReportManifestRow(Base):
    """Durable report status and immutable artifact manifest."""

    __tablename__ = "report_manifests"
    report_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    state: Mapped[str] = mapped_column(String, nullable=False)
    manifest_json: Mapped[str] = mapped_column(String, nullable=False)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class QuarantineRow(Base):
    """Malformed, unknown, or late frame evidence."""

    __tablename__ = "quarantine_records"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    mission_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    reason: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SimulationTruthRow(Base):
    """Offline-only truth; online repositories must never import this model."""

    __tablename__ = "simulation_truth"
    __table_args__ = {"schema": "simulation_truth"}
    mission_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    mission_time_us: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    truth_json: Mapped[str] = mapped_column(String, nullable=False)


def create_engine(url: str) -> AsyncEngine:
    """Create a lazy async engine without connecting during import."""
    return create_async_engine(url, pool_pre_ping=True)


def session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create API-owned async sessions."""
    return async_sessionmaker(engine, expire_on_commit=False)


class TelemetryRepository:
    """Online telemetry write repository with no ground-truth dependency."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        """Initialize the component with validated dependencies."""
        self._factory = factory

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Yield one transaction-scoped session."""
        async with self._factory.begin() as session:
            yield session


class DatabaseRuntimeStore:
    """Durable runtime store used as the restart-safe dashboard source."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = factory
        self._frame_rows: list[RawFrameRow] = []
        self._telemetry_rows: list[TelemetryRow] = []

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)

    @staticmethod
    def _stable_id(value: str) -> int:
        """Return a deterministic positive PostgreSQL BIGINT identifier."""
        return int.from_bytes(hashlib.sha256(value.encode()).digest()[:8], "big") & ((1 << 63) - 1)

    async def hydrate(self, runtime: Any) -> None:
        """Restore all dashboard-visible durable state into the bounded cache."""
        from garuda_can_gateway import RawCanFrame
        from garuda_contracts.advisory import Advisory
        from garuda_contracts.common import RecordMetadata, SourceKind
        from garuda_contracts.faults import EventAcknowledgement, FaultEvent
        from garuda_contracts.health import HealthSnapshot
        from garuda_contracts.mission import Mission, MissionConfig, MissionState, MissionStatus
        from garuda_contracts.replay import ReplayProgress, ReplaySession, ReplaySpeed, ReplayState
        from garuda_contracts.report import ReportManifest, ReportState, ReportStatus
        from garuda_contracts.rul import RulEstimate
        from garuda_contracts.stream import StreamEnvelope
        from garuda_contracts.system import FrameCounters
        from garuda_contracts.telemetry import TelemetrySample
        from garuda_contracts.twin import TwinSnapshot

        async with self._factory() as session:
            missions = (
                (await session.execute(select(MissionRow).order_by(MissionRow.mission_key)))
                .scalars()
                .all()
            )
            raw_rows = (
                (await session.execute(select(RawFrameRow).order_by(RawFrameRow.sequence)))
                .scalars()
                .all()
            )
            telemetry_rows = (
                (await session.execute(select(TelemetryRow).order_by(TelemetryRow.mission_time_us)))
                .scalars()
                .all()
            )
            twins = (
                (
                    await session.execute(
                        select(TwinSnapshotRow).order_by(TwinSnapshotRow.mission_time_us)
                    )
                )
                .scalars()
                .all()
            )
            health = (
                (
                    await session.execute(
                        select(HealthSnapshotRow).order_by(HealthSnapshotRow.mission_time_us)
                    )
                )
                .scalars()
                .all()
            )
            events = (
                (
                    await session.execute(
                        select(FaultEventRow).order_by(FaultEventRow.mission_time_us)
                    )
                )
                .scalars()
                .all()
            )
            rul = (
                (
                    await session.execute(
                        select(RulEstimateRow).order_by(RulEstimateRow.mission_time_us)
                    )
                )
                .scalars()
                .all()
            )
            advisories = (
                (await session.execute(select(AdvisoryRow).order_by(AdvisoryRow.mission_time_us)))
                .scalars()
                .all()
            )
            acknowledgements = (
                (await session.execute(select(AcknowledgementRow).order_by(AcknowledgementRow.id)))
                .scalars()
                .all()
            )
            replays = (
                (
                    await session.execute(
                        select(ReplaySessionRow).order_by(ReplaySessionRow.created_at)
                    )
                )
                .scalars()
                .all()
            )
            reports = (
                (
                    await session.execute(
                        select(ReportManifestRow).order_by(ReportManifestRow.created_at)
                    )
                )
                .scalars()
                .all()
            )
            journal = (
                (
                    await session.execute(
                        select(StreamJournalRow).order_by(StreamJournalRow.stream_sequence)
                    )
                )
                .scalars()
                .all()
            )
            counter = await session.get(RuntimeCounterRow, 1)

        for mission_row in missions:
            if mission_row.mission_json:
                mission = Mission.model_validate_json(mission_row.mission_json)
            else:
                config = MissionConfig.model_validate_json(mission_row.config_json)
                now = self._now()
                mission = Mission(
                    mission_id=mission_row.mission_id,
                    metadata=RecordMetadata(
                        schema_version="1.0.0",
                        source_timestamp=now,
                        ingest_timestamp=now,
                        sequence=0,
                        config_version=config.engine_config_version,
                        model_version="phase3-v1",
                        source=SourceKind.SIMULATOR,
                    ),
                    config=config,
                )
            runtime.missions[mission.mission_id] = mission
            if mission_row.status_json:
                runtime.statuses[mission.mission_id] = MissionStatus.model_validate_json(
                    mission_row.status_json
                )
            else:
                runtime.statuses[mission.mission_id] = MissionStatus(
                    mission_id=mission.mission_id,
                    state=MissionState.COMPLETED if mission.ended_at else MissionState.CONFIGURED,
                    mission_time_us=0,
                )

        for raw_row in raw_rows:
            runtime.raw_frames.setdefault(raw_row.mission_id, []).append(
                RawCanFrame(
                    can_id=raw_row.can_id, data=raw_row.data, is_extended_id=True, is_fd=True
                )
            )
        for telemetry_row in telemetry_rows:
            if telemetry_row.payload_json:
                runtime.telemetry.append(
                    TelemetrySample.model_validate_json(telemetry_row.payload_json)
                )
        for twin_row in twins:
            runtime.twins.append(TwinSnapshot.model_validate_json(twin_row.payload_json))
        for health_row in health:
            runtime.health.append(HealthSnapshot.model_validate_json(health_row.payload_json))
        for event_row in events:
            runtime.events.append(FaultEvent.model_validate_json(event_row.payload_json))
        for rul_row in rul:
            runtime.rul.append(RulEstimate.model_validate_json(rul_row.payload_json))
        for advisory_row in advisories:
            runtime.advisories.append(Advisory.model_validate_json(advisory_row.payload_json))
        for acknowledgement_row in acknowledgements:
            runtime.acknowledgements.append(
                EventAcknowledgement(
                    event_id=UUID(acknowledgement_row.event_id),
                    acknowledged_at=acknowledgement_row.acknowledged_at,
                    actor=acknowledgement_row.actor,
                    note=acknowledgement_row.note,
                )
            )
        for replay_row in replays:
            replay_model = ReplaySession(
                replay_id=replay_row.replay_id,
                mission_id=replay_row.mission_id,
                state=ReplayState(replay_row.state),
                speed=ReplaySpeed(replay_row.speed),
                source=replay_row.source,
            )
            runtime.replays[replay_row.replay_id] = replay_model
            total = max(
                (
                    sample.mission_time_us
                    for sample in runtime.telemetry
                    if sample.mission_id == replay_row.mission_id
                ),
                default=1,
            )
            runtime.replay_progress[replay_row.replay_id] = ReplayProgress(
                replay_id=replay_row.replay_id,
                mission_id=replay_row.mission_id,
                mission_time_us=replay_row.mission_time_us,
                total_time_us=total,
                frames_replayed=replay_row.frames_replayed,
                speed=ReplaySpeed(replay_row.speed),
                state=ReplayState(replay_row.state),
            )
        for report_row in reports:
            payload = json.loads(report_row.manifest_json)
            manifest_payload = payload.get("manifest", payload if "report_id" in payload else None)
            status_payload = payload.get("status")
            manifest = ReportManifest.model_validate(manifest_payload) if manifest_payload else None
            if manifest is not None:
                runtime.report_manifests[report_row.report_id] = manifest
            runtime.reports[report_row.report_id] = (
                ReportStatus.model_validate(status_payload)
                if status_payload
                else ReportStatus(
                    report_id=report_row.report_id,
                    mission_id=report_row.mission_id,
                    state=ReportState(report_row.state),
                    available_formats=list(manifest.files) if manifest is not None else [],
                    pdf_available=manifest.pdf_available if manifest is not None else False,
                    pdf_unavailable_reason=manifest.pdf_unavailable_reason
                    if manifest is not None
                    else None,
                )
            )
        for journal_row in journal:
            runtime.journal.restore(StreamEnvelope.model_validate_json(journal_row.payload_json))
        if counter is not None:
            runtime.counters = FrameCounters.model_validate_json(counter.payload_json)

        # Keep the in-memory cache within the same bounds used by live processing.
        runtime.telemetry = runtime.telemetry[-200_000:]
        runtime.twins = runtime.twins[-5_000:]
        runtime.health = runtime.health[-5_000:]
        runtime.events = runtime.events[-1_000:]
        runtime.advisories = runtime.advisories[-1_000:]
        runtime.rul = runtime.rul[-5_000:]
        for mission_id, frames in runtime.raw_frames.items():
            runtime.raw_frames[mission_id] = frames[-200_000:]

    async def save_mission(self, mission: Any, status: Any) -> None:
        from garuda_can_gateway import MissionRegistry

        await self._upsert(
            MissionRow,
            {
                "mission_id": mission.mission_id,
                "mission_key": MissionRegistry.key(mission.mission_id),
                "config_json": mission.config.model_dump_json(),
                "mission_json": mission.model_dump_json(),
                "status_json": status.model_dump_json(),
            },
            [MissionRow.mission_id],
            MissionRow.mission_id,
        )

    async def persist_frame(self, frame: Any, samples: list[Any]) -> None:
        self._frame_rows.append(
            RawFrameRow(
                id=self._stable_id(f"frame:{frame.mission_id}:{frame.sequence}:{frame.raw.can_id}"),
                mission_id=frame.mission_id,
                mission_time_us=frame.mission_time_us,
                sequence=frame.sequence,
                can_id=frame.raw.can_id,
                data=frame.raw.data,
                ingest_timestamp=samples[0].metadata.ingest_timestamp if samples else self._now(),
            )
        )
        self._telemetry_rows.extend(
            TelemetryRow(
                mission_id=sample.mission_id,
                mission_time_us=sample.mission_time_us,
                sequence=sample.metadata.sequence,
                can_id=sample.can_id,
                channel=sample.channel,
                value=sample.value,
                unit=sample.unit,
                ingest_timestamp=sample.metadata.ingest_timestamp,
                payload_json=sample.model_dump_json(),
            )
            for sample in samples
        )
        if len(self._frame_rows) >= 250:
            await self.flush()

    async def flush(self) -> None:
        if not self._frame_rows and not self._telemetry_rows:
            return
        frames, telemetry = self._frame_rows, self._telemetry_rows
        self._frame_rows, self._telemetry_rows = [], []
        async with self._factory.begin() as session:
            if frames:
                await session.execute(
                    pg_insert(RawFrameRow)
                    .values(
                        [
                            {
                                "id": row.id,
                                "mission_id": row.mission_id,
                                "mission_time_us": row.mission_time_us,
                                "sequence": row.sequence,
                                "can_id": row.can_id,
                                "data": row.data,
                                "ingest_timestamp": row.ingest_timestamp,
                            }
                            for row in frames
                        ]
                    )
                    .on_conflict_do_nothing(constraint="uq_raw_identity")
                )
            if telemetry:
                await session.execute(
                    pg_insert(TelemetryRow)
                    .values(
                        [
                            {
                                "mission_id": row.mission_id,
                                "mission_time_us": row.mission_time_us,
                                "sequence": row.sequence,
                                "can_id": row.can_id,
                                "channel": row.channel,
                                "value": row.value,
                                "unit": row.unit,
                                "ingest_timestamp": row.ingest_timestamp,
                                "payload_json": row.payload_json,
                            }
                            for row in telemetry
                        ]
                    )
                    .on_conflict_do_nothing(constraint="uq_sample_identity")
                )

    async def persist_quarantine(self, record: Any) -> None:
        async with self._factory.begin() as session:
            session.add(
                QuarantineRow(
                    id=self._stable_id(
                        f"quarantine:{record.mission_id}:{record.reason}:{record.raw_hex}:{record.observed_at.isoformat()}"
                    ),
                    mission_id=record.mission_id,
                    reason=record.reason,
                    raw_data=bytes.fromhex(record.raw_hex),
                    observed_at=record.observed_at,
                )
            )

    async def persist_snapshots(self, twin: Any, health: Any) -> None:
        await self._upsert_snapshot(TwinSnapshotRow, twin)
        await self._upsert_snapshot(HealthSnapshotRow, health)

    async def persist_event(self, event: Any) -> None:
        await self._upsert_payload(FaultEventRow, str(event.event_id), event, event.metadata)

    async def persist_rul(self, estimate: Any) -> None:
        key = f"{estimate.mission_id}:{estimate.metadata.sequence}:{estimate.family}"
        await self._upsert_payload(RulEstimateRow, key, estimate, estimate.metadata)

    async def persist_advisory(
        self, advisory: Any, mission_id: UUID, mission_time_us: int, version: str
    ) -> None:
        await self._upsert_payload(
            AdvisoryRow,
            str(advisory.advisory_id),
            advisory,
            None,
            mission_id,
            mission_time_us,
            version,
        )

    async def persist_acknowledgement(self, ack: Any) -> None:
        async with self._factory.begin() as session:
            session.add(
                AcknowledgementRow(
                    id=self._stable_id(
                        f"ack:{ack.event_id}:{ack.actor}:{ack.acknowledged_at.isoformat()}"
                    ),
                    event_id=str(ack.event_id),
                    actor=ack.actor,
                    note=ack.note,
                    acknowledged_at=ack.acknowledged_at,
                )
            )

    async def persist_replay(self, session_model: Any, progress: Any) -> None:
        await self._upsert(
            ReplaySessionRow,
            {
                "replay_id": session_model.replay_id,
                "mission_id": session_model.mission_id,
                "state": session_model.state,
                "speed": session_model.speed,
                "mission_time_us": progress.mission_time_us,
                "frames_replayed": progress.frames_replayed,
                "source": session_model.source,
                "created_at": self._now(),
            },
            [ReplaySessionRow.replay_id],
            ReplaySessionRow.replay_id,
        )

    async def persist_report(self, status: Any, manifest: Any | None) -> None:
        payload = {"status": status.model_dump(mode="json")}
        if manifest is not None:
            payload["manifest"] = manifest.model_dump(mode="json")
        encoded = json.dumps(payload, sort_keys=True)
        await self._upsert(
            ReportManifestRow,
            {
                "report_id": status.report_id,
                "mission_id": status.mission_id,
                "state": status.state,
                "manifest_json": encoded,
                "manifest_sha256": __import__("hashlib").sha256(encoded.encode()).hexdigest(),
                "created_at": self._now(),
            },
            [ReportManifestRow.report_id],
            ReportManifestRow.report_id,
        )

    async def persist_stream(self, envelope: Any) -> None:
        async with self._factory.begin() as session:
            session.add(
                StreamJournalRow(
                    stream_sequence=envelope.stream_sequence,
                    emitted_at=envelope.emitted_at,
                    mission_id=envelope.mission_id,
                    payload_json=envelope.model_dump_json(),
                )
            )

    async def persist_counters(self, counters: Any) -> None:
        await self._upsert(
            RuntimeCounterRow,
            {
                "id": 1,
                "payload_json": counters.model_dump_json(),
                "updated_at": self._now(),
            },
            [RuntimeCounterRow.id],
            RuntimeCounterRow.id,
        )

    async def _upsert_snapshot(self, model: type[Any], snapshot: Any) -> None:
        metadata = snapshot.metadata
        await self._upsert(
            model,
            {
                "mission_id": snapshot.mission_id,
                "mission_time_us": snapshot.mission_time_us,
                "sequence": metadata.sequence,
                "source_timestamp": metadata.source_timestamp,
                "ingest_timestamp": metadata.ingest_timestamp,
                "schema_version": metadata.schema_version,
                "config_version": metadata.config_version,
                "model_version": metadata.model_version,
                "provenance": metadata.source,
                "payload_json": snapshot.model_dump_json(),
            },
            [model.mission_id, model.mission_time_us, model.sequence],
            model.mission_id,
        )

    async def _upsert_payload(
        self,
        model: type[Any],
        key: str,
        payload: Any,
        metadata: Any | None,
        mission_id: UUID | None = None,
        mission_time_us: int = 0,
        version: str = "1.0.0",
    ) -> None:
        metadata = metadata or getattr(payload, "source", None)
        await self._upsert(
            model,
            {
                "id": key,
                "mission_id": mission_id or payload.mission_id,
                "mission_time_us": getattr(payload, "detected_us", mission_time_us),
                "version": getattr(metadata, "schema_version", version),
                "payload_json": payload.model_dump_json(),
                "created_at": self._now(),
            },
            [model.id],
            model.id,
        )

    async def _upsert(
        self,
        model: type[Any],
        values: dict[str, Any],
        conflict_columns: list[Any],
        conflict_column: Any,
    ) -> None:
        async with self._factory.begin() as session:
            statement = (
                pg_insert(model)
                .values(values)
                .on_conflict_do_update(
                    index_elements=conflict_columns,
                    set_={
                        key: value
                        for key, value in values.items()
                        if key not in {"id", "mission_id", "replay_id", "report_id"}
                    },
                )
            )
            await session.execute(statement)
