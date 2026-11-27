"""Deterministic evidence-linked mission HTML and optional PDF reporting."""
# ruff: noqa: D107

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID

from garuda_contracts.advisory import Advisory
from garuda_contracts.faults import EventAcknowledgement, FaultEvent
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.report import ReportFormat, ReportManifest
from garuda_contracts.rul import RulEstimate
from garuda_contracts.system import FrameCounters
from jinja2 import BaseLoader, Environment, StrictUndefined

_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Garuda mission report {{ mission_id }}</title></head>
<body><header><h1>Garuda synthetic mission report</h1><p><strong>SYNTHETIC / SIMULATION-CALIBRATED DATA.</strong> Not flight certified, manufacturer calibrated, or validated on a real engine.</p></header>
<section><h2>Provenance</h2><dl><dt>Mission</dt><dd>{{ mission_id }}</dd><dt>Schema</dt><dd>{{ schema_version }}</dd><dt>Configuration SHA-256</dt><dd>{{ config_hash }}</dd><dt>Model SHA-256</dt><dd>{{ model_hash or 'Unavailable — rule-only processing' }}</dd><dt>Validation</dt><dd>{{ validation_provenance }}</dd></dl></section>
<section><h2>Counter reconciliation</h2><p>Input {{ counters.received }}; valid {{ counters.valid }}; persisted {{ counters.persisted }}; replayed {{ counters.replayed }}; quarantined {{ counters.quarantined }}; duplicate {{ counters.duplicate }}; late {{ counters.late }}.</p><p>Accounted: {{ counters.persisted + counters.duplicate + counters.quarantined + counters.late }}.</p></section>
<section><h2>Health trend</h2><table><thead><tr><th>Mission time (µs)</th><th>Overall</th></tr></thead><tbody>{% for h in health %}<tr><td>{{ h.mission_time_us }}</td><td>{{ '%.3f'|format(h.overall) }}</td></tr>{% else %}<tr><td colspan="2">No persisted health snapshots</td></tr>{% endfor %}</tbody></table></section>
<section><h2>Event timeline and ranked evidence</h2>{% for event in events %}<article id="event-{{ event.event_id }}"><h3>{{ event.detected_us }} µs — {{ event.family.value }} / {{ event.severity.value }}</h3>{% for diagnosis in event.diagnoses %}<h4>#{{ diagnosis.rank }} {{ diagnosis.family.value }} {{ '%.4f'|format(diagnosis.probability) }}</h4><ul>{% for e in diagnosis.evidence %}<li>{{ e.signal }}: measured {{ e.measured }}, expected {{ e.expected }}, residual {{ e.residual }}, trend {{ e.trend }}, confidence {{ '%.3f'|format(e.confidence) }}, source {{ e.source }}</li>{% endfor %}</ul>{% endfor %}</article>{% else %}<p>No detected events.</p>{% endfor %}</section>
<section><h2>Synthetic RUL</h2>{% for r in rul %}<p>{{ r.family.value }}: {% if r.median_seconds is not none %}{{ '%.1f'|format(r.median_seconds) }} s (90% {{ '%.1f'|format(r.lower_seconds) }}–{{ '%.1f'|format(r.upper_seconds) }} s){% else %}Unavailable: {{ r.unavailable_reason.value }}{% endif %}</p>{% else %}<p>Unavailable: no supported estimate.</p>{% endfor %}</section>
<section><h2>Advisories and acknowledgements</h2>{% for a in advisories %}<p><a href="#event-{{ a.event_id }}">Evidence-linked event {{ a.event_id }}</a>: {{ a.recommendation }} — {{ a.inspection }}; {{ a.action }}.</p>{% else %}<p>No reviewed advisories.</p>{% endfor %}{% for ack in acknowledgements %}<p>Acknowledged {{ ack.event_id }} by {{ ack.actor }} at {{ ack.acknowledged_at.isoformat() }}.</p>{% endfor %}</section>
<section><h2>Limitations</h2><ul><li>Synthetic horizontally opposed four-cylinder baseline only.</li><li>Simulation-calibrated analytics are not certification evidence or production diagnostic accuracy.</li><li>Ground truth is excluded from online processing and this report.</li><li>PDF depends on optional native WeasyPrint libraries; HTML is canonical.</li></ul></section></body></html>"""


@dataclass(frozen=True)
class ReportData:
    """Canonical immutable report inputs."""

    mission_id: UUID
    schema_version: str
    config_hash: str
    model_hash: str | None
    counters: FrameCounters
    health: tuple[HealthSnapshot, ...] = ()
    events: tuple[FaultEvent, ...] = ()
    rul: tuple[RulEstimate, ...] = ()
    advisories: tuple[Advisory, ...] = ()
    acknowledgements: tuple[EventAcknowledgement, ...] = ()
    validation_provenance: str = "portable deterministic test suite"


def pdf_capability() -> tuple[bool, str | None]:
    """Return honest optional PDF availability without fabricating output."""
    try:
        from weasyprint import HTML  # type: ignore[import-not-found,unused-ignore]

        del HTML
        return True, None
    except (ImportError, OSError) as exc:
        return False, f"PDF unavailable: {type(exc).__name__}: {exc}"


class ReportStore:
    """Path-safe deterministic report artifact storage."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def artifact(self, mission_id: UUID, report_id: UUID, extension: str) -> Path:
        """Resolve only UUID-owned HTML/PDF/manifest artifacts below root."""
        if extension not in {"html", "pdf", "json"}:
            raise ValueError("unsupported report extension")
        path = (self.root / str(mission_id) / str(report_id) / f"report.{extension}").resolve()
        if self.root not in path.parents:
            raise ValueError("unsafe report path")
        return path

    def generate(
        self, report_id: UUID, data: ReportData, formats: tuple[ReportFormat, ...]
    ) -> ReportManifest:
        """Generate canonical HTML, optional PDF, and checksummed manifest."""
        env = Environment(loader=BaseLoader(), undefined=StrictUndefined, autoescape=True)
        html = env.from_string(_TEMPLATE).render(**_context(data)).encode()
        html_path = self.artifact(data.mission_id, report_id, "html")
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_bytes(html)
        files = {ReportFormat.HTML: html_path.name}
        checksums = {ReportFormat.HTML: hashlib.sha256(html).hexdigest()}
        available, reason = (
            pdf_capability()
            if ReportFormat.PDF in formats
            else (False, "PDF not requested for HTML-only report")
        )
        if ReportFormat.PDF in formats and available:
            from weasyprint import HTML  # type: ignore[import-not-found,unused-ignore]

            pdf_path = self.artifact(data.mission_id, report_id, "pdf")
            HTML(string=html.decode(), base_url=str(html_path.parent)).write_pdf(pdf_path)
            files[ReportFormat.PDF] = pdf_path.name
            checksums[ReportFormat.PDF] = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        manifest = ReportManifest(
            report_id=report_id,
            mission_id=data.mission_id,
            schema_version=data.schema_version,
            config_hash=data.config_hash,
            model_hash=data.model_hash,
            files=files,
            checksums=checksums,
            pdf_available=available,
            pdf_unavailable_reason=reason,
            evidence_event_ids=[event.event_id for event in data.events],
        )
        manifest_path = self.artifact(data.mission_id, report_id, "json")
        manifest_path.write_text(
            json.dumps(manifest.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        )
        return manifest


def _context(data: ReportData) -> dict[str, Any]:
    return {
        "mission_id": str(data.mission_id),
        "schema_version": data.schema_version,
        "config_hash": data.config_hash,
        "model_hash": data.model_hash,
        "counters": data.counters,
        "health": sorted(data.health, key=lambda item: item.mission_time_us),
        "events": sorted(data.events, key=lambda item: (item.detected_us, str(item.event_id))),
        "rul": sorted(data.rul, key=lambda item: (item.metadata.sequence, item.family.value)),
        "advisories": sorted(data.advisories, key=lambda item: str(item.advisory_id)),
        "acknowledgements": sorted(
            data.acknowledgements, key=lambda item: (item.acknowledged_at, str(item.event_id))
        ),
        "validation_provenance": data.validation_provenance,
    }
