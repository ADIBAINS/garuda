"""Explicit sorted registry of public Pydantic model classes."""

from pydantic import BaseModel

from garuda_contracts.advisory import Advisory, AdvisoryAcknowledgement, AdvisoryRuleSource
from garuda_contracts.api import (
    AdvisoryList,
    ControlResult,
    EventList,
    HealthHistory,
    MissionList,
    ModelCircuitControl,
    ModelMetadata,
    RulList,
    RuntimeMetadata,
    TelemetryHistory,
    TwinHistory,
)
from garuda_contracts.common import ChannelDescriptor, RecordMetadata
from garuda_contracts.faults import EventAcknowledgement, Evidence, FaultEvent, RankedDiagnosis
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.mission import Mission, MissionConfig, MissionControl, MissionStatus
from garuda_contracts.replay import (
    ReplayControl,
    ReplayList,
    ReplayProgress,
    ReplaySession,
    ReplayStart,
)
from garuda_contracts.report import ReportList, ReportManifest, ReportRequest, ReportStatus
from garuda_contracts.rul import RulEstimate
from garuda_contracts.stream import (
    EventPayload,
    HealthPayload,
    ReplayPayload,
    ResyncRequired,
    StreamEnvelope,
    SystemPayload,
    TelemetryPayload,
    TwinPayload,
)
from garuda_contracts.system import (
    ComponentVersion,
    DegradedMode,
    FrameCounters,
    PersistenceStatus,
    SystemHealth,
    SystemStatus,
)
from garuda_contracts.telemetry import QuarantineRecord, TelemetrySample, TelemetrySummary
from garuda_contracts.twin import ChannelState, SubsystemState, TwinConfidence, TwinSnapshot

PUBLIC_MODELS: tuple[type[BaseModel], ...] = tuple(
    sorted(
        (
            Advisory,
            AdvisoryAcknowledgement,
            AdvisoryList,
            AdvisoryRuleSource,
            ChannelDescriptor,
            ControlResult,
            ChannelState,
            ComponentVersion,
            DegradedMode,
            Evidence,
            EventAcknowledgement,
            EventList,
            EventPayload,
            FaultEvent,
            FrameCounters,
            HealthHistory,
            HealthPayload,
            HealthSnapshot,
            ModelCircuitControl,
            ModelMetadata,
            Mission,
            MissionList,
            MissionConfig,
            MissionControl,
            MissionStatus,
            PersistenceStatus,
            QuarantineRecord,
            RankedDiagnosis,
            RecordMetadata,
            ReplayControl,
            ReplayList,
            ReplayPayload,
            ReplayProgress,
            ReplaySession,
            ReplayStart,
            ReportList,
            ReportManifest,
            ReportRequest,
            ReportStatus,
            ResyncRequired,
            RulEstimate,
            RulList,
            RuntimeMetadata,
            StreamEnvelope,
            SubsystemState,
            SystemHealth,
            SystemPayload,
            SystemStatus,
            TelemetryHistory,
            TelemetryPayload,
            TelemetrySample,
            TelemetrySummary,
            TwinConfidence,
            TwinHistory,
            TwinPayload,
            TwinSnapshot,
        ),
        key=lambda model: model.__name__,
    )
)
