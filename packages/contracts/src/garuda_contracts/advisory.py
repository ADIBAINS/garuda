"""Versioned, evidence-linked advisory records."""

from uuid import UUID

from pydantic import Field

from garuda_contracts.common import PublicModel, Severity, UtcDatetime


class AdvisoryRuleSource(PublicModel):
    """Immutable advisory decision-table provenance."""

    rule_id: str
    version: str
    config_hash: str = Field(pattern="^[0-9a-f]{64}$")


class Advisory(PublicModel):
    """Reviewed maintenance advisory linked to fault evidence."""

    advisory_id: UUID
    event_id: UUID
    urgency: Severity
    recommendation: str
    inspection: str
    action: str
    source: AdvisoryRuleSource


class AdvisoryAcknowledgement(PublicModel):
    """Auditable acknowledgement of an advisory."""

    advisory_id: UUID
    acknowledged_at: UtcDatetime
    actor: str = Field(min_length=1)
    note: str | None = None
