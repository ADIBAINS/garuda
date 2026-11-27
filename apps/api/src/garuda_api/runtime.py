"""Portable bounded runtime state for API and resilience orchestration."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID

from garuda_can_gateway import RawCanFrame
from garuda_contracts.advisory import Advisory
from garuda_contracts.faults import EventAcknowledgement, FaultEvent
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.mission import Mission, MissionStatus
from garuda_contracts.replay import ReplayProgress, ReplaySession
from garuda_contracts.report import ReportManifest, ReportStatus
from garuda_contracts.rul import RulEstimate
from garuda_contracts.system import FrameCounters, PersistenceStatus
from garuda_contracts.telemetry import TelemetrySample
from garuda_contracts.twin import TwinSnapshot

from garuda_api.stream import StreamJournal


@dataclass
class RuntimeState:
    """Dependency-free bounded runtime backing portable API tests."""

    missions: dict[UUID, Mission] = field(default_factory=dict)
    statuses: dict[UUID, MissionStatus] = field(default_factory=dict)
    telemetry: list[TelemetrySample] = field(default_factory=list)
    twins: list[TwinSnapshot] = field(default_factory=list)
    health: list[HealthSnapshot] = field(default_factory=list)
    events: list[FaultEvent] = field(default_factory=list)
    advisories: list[Advisory] = field(default_factory=list)
    rul: list[RulEstimate] = field(default_factory=list)
    acknowledgements: list[EventAcknowledgement] = field(default_factory=list)
    counters: FrameCounters = field(default_factory=FrameCounters)
    journal: StreamJournal = field(default_factory=StreamJournal)
    raw_frames: dict[UUID, list[RawCanFrame]] = field(default_factory=dict)
    mission_workers: dict[UUID, Any] = field(default_factory=dict)
    replays: dict[UUID, ReplaySession] = field(default_factory=dict)
    replay_progress: dict[UUID, ReplayProgress] = field(default_factory=dict)
    replay_workers: dict[UUID, Any] = field(default_factory=dict)
    replay_tasks: dict[UUID, Any] = field(default_factory=dict)
    reports: dict[UUID, ReportStatus] = field(default_factory=dict)
    report_manifests: dict[UUID, ReportManifest] = field(default_factory=dict)
    report_root: Path = field(default_factory=lambda: Path("runtime/reports"))
    persistence: PersistenceStatus = field(default_factory=PersistenceStatus)
    audit: list[str] = field(default_factory=list)
    store: Any | None = None
