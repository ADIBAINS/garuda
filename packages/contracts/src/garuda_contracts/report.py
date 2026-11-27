"""Mission report contracts."""

from enum import StrEnum
from uuid import UUID

from pydantic import Field

from garuda_contracts.common import PublicModel


class ReportFormat(StrEnum):
    """Supported deterministic report format."""

    HTML = "html"
    PDF = "pdf"


class ReportState(StrEnum):
    """Report generation state."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class ReportRequest(PublicModel):
    """Request for a deterministic synthetic mission report."""

    mission_id: UUID
    formats: list[ReportFormat] = Field(min_length=1)


class ReportStatus(PublicModel):
    """Current report generation and capability status."""

    report_id: UUID
    mission_id: UUID
    state: ReportState
    available_formats: list[ReportFormat] = Field(default_factory=list)
    error: str | None = None
    pdf_available: bool
    pdf_unavailable_reason: str | None = None


class ReportManifest(PublicModel):
    """Immutable generated report artifact manifest."""

    report_id: UUID
    mission_id: UUID
    schema_version: str
    config_hash: str = Field(pattern="^[0-9a-f]{64}$")
    model_hash: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    files: dict[ReportFormat, str]
    checksums: dict[ReportFormat, str]
    pdf_available: bool
    pdf_unavailable_reason: str | None = None
    evidence_event_ids: list[UUID] = Field(default_factory=list)
    synthetic: bool = True


class ReportList(PublicModel):
    """Bounded report status listing."""

    items: list[ReportStatus] = Field(max_length=100)
    total: int = Field(ge=0)
