"""Service health, counters, and degraded-mode contracts."""

from enum import StrEnum

from pydantic import Field

from garuda_contracts.common import PublicModel


class ServiceState(StrEnum):
    """Service health state."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


class CircuitState(StrEnum):
    """External dependency circuit state."""

    CLOSED = "closed"
    OPEN = "open"
    RECOVERING = "recovering"


class FrameCounters(PublicModel):
    """Auditable end-to-end frame counters."""

    produced: int = Field(default=0, ge=0)
    received: int = Field(default=0, ge=0)
    valid: int = Field(default=0, ge=0)
    duplicate: int = Field(default=0, ge=0)
    reordered: int = Field(default=0, ge=0)
    late: int = Field(default=0, ge=0)
    quarantined: int = Field(default=0, ge=0)
    persisted: int = Field(default=0, ge=0)
    streamed: int = Field(default=0, ge=0)
    replayed: int = Field(default=0, ge=0)
    stream_failed: int = Field(default=0, ge=0)


class ComponentVersion(PublicModel):
    """Version and integrity metadata for one component."""

    component: str
    version: str
    sha256: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")


class PersistenceStatus(PublicModel):
    """Canonical spool/circuit/reconciliation resource status."""

    circuit: CircuitState = CircuitState.CLOSED
    database_available: bool = True
    spool_bytes: int = Field(default=0, ge=0)
    spool_cap_bytes: int = Field(default=2 * 1024**3, gt=0)
    spool_warning: bool = False
    input_paused: bool = False
    backlog_batches: int = Field(default=0, ge=0)
    spooled_batches: int = Field(default=0, ge=0)
    drained_batches: int = Field(default=0, ge=0)
    failed_writes: int = Field(default=0, ge=0)
    stream_backlog: int = Field(default=0, ge=0)
    reconciled: bool = True
    last_error: str | None = None


class DegradedMode(PublicModel):
    """Visible degraded operating state."""

    active: bool
    reason: str | None = None
    rule_only: bool = False
    persistence_spooling: bool = False
    rul_available: bool = True


class SystemHealth(PublicModel):
    """Liveness and readiness response."""

    service: str
    state: ServiceState
    ready: bool
    synthetic: bool = True
    details: dict[str, str] = Field(default_factory=dict)


class SystemStatus(PublicModel):
    """Consolidated versions, counters, resources, and degradation state."""

    health: SystemHealth
    counters: FrameCounters
    versions: list[ComponentVersion]
    degraded: DegradedMode
    persistence: PersistenceStatus = Field(default_factory=PersistenceStatus)
