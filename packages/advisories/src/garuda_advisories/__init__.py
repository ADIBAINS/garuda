"""Reviewed, versioned, non-generative advisory decision table."""
# ruff: noqa: D101, D102, D103, D107

from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import yaml
from garuda_contracts.advisory import Advisory, AdvisoryRuleSource
from garuda_contracts.common import Severity
from garuda_contracts.faults import FaultEvent

_ORDER = {Severity.INFO: 0, Severity.WATCH: 1, Severity.WARNING: 2, Severity.CRITICAL: 3}


class AdvisoryTable:
    """Load and apply immutable reviewed YAML rules."""

    def __init__(self, path: Path) -> None:
        raw = path.read_bytes()
        self.hash = hashlib.sha256(raw).hexdigest()
        data = yaml.safe_load(raw)
        self.version = str(data["schema_version"])
        self.rules = list(data["rules"])

    def match(self, event: FaultEvent) -> Advisory | None:
        signals = " ".join(e.signal for d in event.diagnoses for e in d.evidence)
        for rule in self.rules:
            if (
                rule["family"] == event.family.value
                and _ORDER[event.severity] >= _ORDER[Severity(rule["minimum_severity"])]
                and rule["evidence"] in signals
            ):
                rid = str(rule["id"])
                return Advisory(
                    advisory_id=uuid5(NAMESPACE_URL, f"{event.event_id}:{rid}:{self.version}"),
                    event_id=event.event_id,
                    urgency=event.severity,
                    recommendation=rule["recommendation"],
                    inspection=rule["inspection"],
                    action=rule["action"],
                    source=AdvisoryRuleSource(
                        rule_id=rid, version=self.version, config_hash=self.hash
                    ),
                )
        return None


__all__ = ["AdvisoryTable"]
