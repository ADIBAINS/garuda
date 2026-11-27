#!/usr/bin/env python3
"""Run non-destructive Phase 0 host preflight checks."""

from __future__ import annotations

import importlib.util
import shutil
import socket
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def port_available(port: int) -> bool:
    """Return whether a loopback TCP port can be bound."""
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def main() -> int:
    """Print actionable checks and return nonzero for required failures."""
    failures = 0
    for command, required in (("uv", True), ("pnpm", True), ("docker", True), ("ip", False)):
        found = shutil.which(command) is not None
        print(
            f"[{'OK' if found else 'FAIL' if required else 'WARN'}] {command}: {'available' if found else 'not found'}"
        )
        failures += int(required and not found)
    for port in (5432, 8000, 5173):
        print(
            f"[{'OK' if port_available(port) else 'WARN'}] 127.0.0.1:{port}: {'available' if port_available(port) else 'already in use'}"
        )
    migration = ROOT / "infra/db/migrations/versions/0001_foundation.py"
    print(f"[{'OK' if migration.exists() else 'FAIL'}] migration scaffold")
    failures += int(not migration.exists())
    usage = shutil.disk_usage(ROOT)
    free_gib = usage.free / 1024**3
    print(f"[{'OK' if free_gib >= 5 else 'WARN'}] disk: {free_gib:.1f} GiB free")
    vcan = Path("/sys/class/net/vcan0").exists()
    print(
        f"[{'OK' if vcan else 'WARN'}] vcan0: {'present' if vcan else 'absent; use tests/fixtures/phase1/healthy_endurance.gcap shared-pipeline fallback'}"
    )
    for label, path in (
        ("fixtures", ROOT / "tests/fixtures/phase1/manifest.json"),
        ("model registry", ROOT / "training/registry/phase3-v1/checksums.json"),
        ("validation evidence", ROOT / "validation/manifest.json"),
    ):
        exists = path.is_file()
        print(
            f"[{'OK' if exists else 'FAIL'}] {label}: {'verified file present' if exists else 'required artifact missing'}"
        )
        failures += int(not exists)
    playwright = ROOT / "apps/dashboard/node_modules/.bin/playwright"
    print(
        f"[{'OK' if playwright.exists() else 'UNAVAILABLE'}] Playwright browser tooling: {'present' if playwright.exists() else 'absent; release evidence must record browser gates unavailable'}"
    )
    print(
        f"[{'OK' if importlib.util.find_spec('garuda_contracts') else 'FAIL'}] Python workspace imports"
    )
    failures += int(importlib.util.find_spec("garuda_contracts") is None)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
