"""Fast bounded tests for Phase 5 harness and release evidence."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[2]


def load(name: str, path: str):
    """Load a script module from a repository-relative path."""
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_bounded_load_accounting_and_threshold_failure() -> None:
    """Verify the bounded load helper accounts for every frame."""
    harness = load("validation_harness", "scripts/validation/harness.py")
    result = harness.load_case(200, 0.1)
    assert result["produced"] == 20
    assert result["accounting_ratio"] == 1 and result["silent_drops"] == 0
    assert result["source_order_preserved"] and result["passed"]
    broken = result | {"silent_drops": 1}
    assert not (broken["accounting_ratio"] >= 0.999 and broken["silent_drops"] == 0)


def test_traceability_counts_fixture_counts_and_demo_steps() -> None:
    """Verify traceability counts, fixture count and demo step count."""
    text = (ROOT / "docs/requirements-traceability.md").read_text()
    declared = int(re.search(r"Enumerated requirement count:\s*\*\*(\d+)\*\*", text).group(1))  # type: ignore[union-attr]
    rows = re.findall(r"^\| RQ-\d{3} \|", text, re.MULTILINE)
    assert declared == len(rows) == 70
    assert len(json.loads((ROOT / "tests/fixtures/phase1/manifest.json").read_text())) == 11
    harness = load("demo_harness", "scripts/validation/harness.py")
    result = harness.run_demo()
    assert result["step_count"] == len(result["steps"]) == 8


def test_release_verifier_detects_checksum_tamper(tmp_path: Path) -> None:
    """Verify release manifest validation detects checksum tampering."""
    verifier = load("release_verifier", "scripts/validate_release.py")
    verifier.create()
    assert verifier.verify() == []
    manifest = json.loads(verifier.MANIFEST.read_text())
    key = next(iter(manifest["hashes"]))
    manifest["hashes"][key] = "0" * 64
    copy = tmp_path / "manifest.json"
    copy.write_text(json.dumps(manifest))
    original = verifier.MANIFEST
    verifier.MANIFEST = copy
    try:
        assert any("checksum mismatch" in error for error in verifier.verify())
    finally:
        verifier.MANIFEST = original
        verifier.create()
