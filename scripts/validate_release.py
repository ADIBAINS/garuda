#!/usr/bin/env python3
"""Create or verify deterministic Phase 5 release evidence without Git assumptions."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "validation/manifest.json"
EXPECTED = (
    "docs/architecture.md",
    "docs/data-dictionary.md",
    "docs/api.md",
    "docs/model-card.md",
    "docs/requirements-traceability.md",
    "docs/validation-report.md",
    "docs/deployment-roadmap.md",
    "docs/setup-runbook.md",
    "docs/demo-runbook.md",
    "docs/recovery-runbook.md",
    "docs/known-limitations.md",
    "docs/offline-startup.md",
    "docs/clean-state.md",
    "docs/dataset-model-fixture-manifests.md",
    "infra/compose.yaml",
    "infra/docker/api.Dockerfile",
    "infra/docker/dashboard.Dockerfile",
    "scripts/validation/harness.py",
    "scripts/demo.py",
    "tests/fixtures/phase1/manifest.json",
    "training/data/manifest.json",
    "training/registry/phase3-v1/checksums.json",
    "validation/analytics-metrics.json",
    "validation/results/load.json",
    "validation/results/latency.json",
    "validation/results/resilience.json",
    "validation/results/soak.json",
    "validation/results/demo.json",
)
HASH_ROOTS = (
    "config",
    "packages/contracts/schema",
    "apps/dashboard/src/types/generated",
    "tests/fixtures/phase1",
    "training/data/manifest.json",
    "training/registry/phase3-v1",
    "validation/results",
    "validation/analytics-metrics.json",
    "docs",
)


def digest(path: Path) -> str:
    """Return the SHA-256 digest for a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files_to_hash() -> list[Path]:
    """Collect release-controlled files that must remain reproducible."""
    files: set[Path] = set()
    for entry in HASH_ROOTS:
        path = ROOT / entry
        if path.is_file():
            files.add(path)
        elif path.is_dir():
            files.update(p for p in path.rglob("*") if p.is_file())
    return sorted(files)


def traceability() -> tuple[int, int]:
    """Return declared and enumerated requirement counts."""
    text = (ROOT / "docs/requirements-traceability.md").read_text()
    declared_match = re.search(r"Enumerated requirement count:\s*\*\*(\d+)\*\*", text)
    if declared_match is None:
        raise ValueError("traceability declared count missing")
    rows = len(re.findall(r"^\| RQ-\d{3} \|", text, re.MULTILINE))
    return int(declared_match.group(1)), rows


def status(command: list[str]) -> dict[str, Any]:
    """Run a bounded command and return a manifest-friendly status."""
    try:
        result = subprocess.run(
            command, cwd=ROOT, text=True, capture_output=True, timeout=120, check=False
        )
        return {
            "command": " ".join(command),
            "status": "passed" if result.returncode == 0 else "failed",
            "exit_code": result.returncode,
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            "command": " ".join(command),
            "status": "unavailable",
            "reason": f"{type(exc).__name__}: {exc}",
        }


def environment() -> dict[str, Any]:
    """Return host environment and known unavailable gate information."""
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "tools": {name: shutil.which(name) for name in ("uv", "pnpm", "docker", "git", "ip")},
        "known_host_gates": {
            "vcan0": "available"
            if Path("/sys/class/net/vcan0").exists()
            else "unavailable: interface absent",
            "localhost_5432": "unavailable for Garuda Compose: occupied by another listener",
            "playwright": "unavailable: browser tooling not installed"
            if not (ROOT / "apps/dashboard/node_modules/.bin/playwright").exists()
            else "available",
            "compose_startup": "not run; syntax/build files only, occupied port preserved",
        },
    }


def create() -> dict[str, Any]:
    """Create and write the deterministic release manifest."""
    missing = [path for path in EXPECTED if not (ROOT / path).is_file()]
    if missing:
        raise FileNotFoundError(f"expected release files missing: {missing}")
    declared, rows = traceability()
    if declared != rows:
        raise ValueError(f"traceability count mismatch: {declared} declared, {rows} rows")
    result_status = {}
    for path in sorted((ROOT / "validation/results").glob("*.json")):
        data = json.loads(path.read_text())
        result_status[path.name] = "passed" if data.get("passed") else "failed"
    manifest = {
        "schema_version": "1.0.0",
        "synthetic": True,
        "simulation_calibrated": True,
        "claim_boundary": "No certification, manufacturer calibration, production diagnostic accuracy, or real-engine validation claim.",
        "environment": environment(),
        "traceability": {"declared": declared, "enumerated": rows},
        "commands": [
            {
                "command": "make verify",
                "status": "recorded by validation invocation; see validation-report.md",
            },
            {"command": "make validate-load", "status": result_status.get("load.json", "missing")},
            {
                "command": "make validate-latency",
                "status": result_status.get("latency.json", "missing"),
            },
            {"command": "make validate-soak", "status": result_status.get("soak.json", "missing")},
            {"command": "make validate-demo", "status": result_status.get("demo.json", "missing")},
            {
                "command": "Playwright",
                "status": "unavailable"
                if "unavailable" in environment()["known_host_gates"]["playwright"]
                else "available",
            },
        ],
        "hashes": {str(path.relative_to(ROOT)): digest(path) for path in files_to_hash()},
    }
    MANIFEST.parent.mkdir(exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def verify() -> list[str]:
    """Verify the current release manifest against files on disk."""
    errors: list[str] = []
    if not MANIFEST.is_file():
        return ["validation/manifest.json missing"]
    manifest = json.loads(MANIFEST.read_text())
    for path in EXPECTED:
        if not (ROOT / path).is_file():
            errors.append(f"missing: {path}")
    try:
        declared, rows = traceability()
        if declared != rows:
            errors.append(f"traceability count mismatch: {declared} != {rows}")
        if manifest.get("traceability") != {"declared": declared, "enumerated": rows}:
            errors.append("manifest traceability count stale")
    except ValueError as exc:
        errors.append(str(exc))
    hashes = manifest.get("hashes", {})
    current = {str(path.relative_to(ROOT)): digest(path) for path in files_to_hash()}
    for path, value in current.items():
        if hashes.get(path) != value:
            errors.append(f"checksum mismatch or missing: {path}")
    for path in set(hashes) - set(current):
        errors.append(f"hashed file missing: {path}")
    fixture = json.loads((ROOT / "tests/fixtures/phase1/manifest.json").read_text())
    if len(fixture) != 11:
        errors.append(f"fixture manifest expected 11 cases, found {len(fixture)}")
    if (
        len(list((ROOT / "packages/contracts/schema").glob("*.json")))
        != len(list((ROOT / "apps/dashboard/src/types/generated").glob("*.ts"))) - 1
    ):
        errors.append("generated schema/type count mismatch")
    if not manifest.get("synthetic") or not manifest.get("simulation_calibrated"):
        errors.append("synthetic flags missing")
    return errors


def main() -> int:
    """Parse CLI arguments and run release verification."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write:
        create()
    errors = verify()
    if errors:
        print("release verification failed:\n- " + "\n- ".join(errors))
        return 1
    manifest = json.loads(MANIFEST.read_text())
    print(
        f"release verified: {len(manifest['hashes'])} checksums, {manifest['traceability']['enumerated']} requirements"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
