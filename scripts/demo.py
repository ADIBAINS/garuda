#!/usr/bin/env python3
"""Reproduce the exact eight-step judging sequence with portable evidence."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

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
    parser.add_argument("--api", default=None, help="running Garuda API base including /api/v1")
    args = parser.parse_args()
    if args.api:
        base = args.api.rstrip("/")
        with urlopen(base + "/system/health", timeout=10) as response:
            health = json.load(response)
        if not health["synthetic"]:
            raise RuntimeError("Expected a synthetic Garuda runtime")
        request = Request(
            base + "/missions/control",
            data=json.dumps(
                {
                    "action": "start",
                    "transport": "capture",
                    "config": {
                        "profile": "endurance",
                        "seed": 7,
                        "duration_us": 200_000,
                        "engine_config_version": "1.0.0",
                        "fault_schedule_version": "library-v1",
                    },
                }
            ).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=10) as response:
            started = json.load(response)
        if not started["accepted"]:
            raise RuntimeError(started["detail"])
        print(f"Capture mission started at {base} with ID {started['status']['mission_id']}")
        return 0
    subprocess.run(
        ["uv", "run", "python", "scripts/validation/harness.py", "demo"], cwd=ROOT, check=True
    )
    result = json.loads((ROOT / "validation/results/demo.json").read_text())
    assert len(STEPS) == result["step_count"] == 8
    for number, (expected, observed) in enumerate(zip(STEPS, result["steps"], strict=True), 1):
        if not observed["name"].casefold().startswith(expected.split(" (")[0].casefold()):
            raise RuntimeError(f"step {number} drift")
        print(f"{number}. {expected}: {observed['status']}")
    print("SYNTHETIC ONLY — no certification, production accuracy, or real-engine claim.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
