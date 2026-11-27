#!/usr/bin/env python3
"""Reproduce the exact eight-step judging sequence with portable evidence."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = (
    "Offline startup/preflight/traceability/status",
    "Healthy endurance over vcan0 (captured-frame fallback when absent)",
    "Hot/high-altitude cooling degradation with early warning/RUL/advisory",
    "CHT sensor drift classified as sensor/data quality rather than overheating",
    "Rapid-throttle misfire/injector evidence and ranked diagnosis",
    "Deterministic 10x replay and report export",
    "Logical ML outage, rule-only monitoring, unavailable RUL, and recovery",
    "Validation results, limitations, and future roadmap",
)


def main() -> int:
    """Run the portable eight-step demo evidence check."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default=None, help="optional running loopback API URL")
    args = parser.parse_args()
    subprocess.run(
        ["uv", "run", "python", "scripts/validation/harness.py", "demo"], cwd=ROOT, check=True
    )
    result = json.loads((ROOT / "validation/results/demo.json").read_text())
    assert len(STEPS) == result["step_count"] == 8
    for number, (expected, observed) in enumerate(zip(STEPS, result["steps"], strict=True), 1):
        if not observed["name"].casefold().startswith(expected.split(" (")[0].casefold()):
            raise RuntimeError(f"step {number} drift")
        print(f"{number}. {expected}: {observed['status']}")
    if args.api:
        print(
            f"Running API orchestration requested at {args.api}; use docs/demo-runbook.md curl commands."
        )
    print("SYNTHETIC ONLY — no certification, production accuracy, or real-engine claim.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
