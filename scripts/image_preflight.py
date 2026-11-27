#!/usr/bin/env python3
"""Check pinned offline Docker images without pulling or starting services."""

from __future__ import annotations

import shutil
import subprocess

IMAGES = (
    "timescale/timescaledb:2.18.2-pg17",
    "ghcr.io/astral-sh/uv:0.9.11-python3.12-bookworm-slim",
    "node:22.14.0-bookworm-slim",
    "nginx:1.27.4-alpine",
)


def main() -> int:
    """Check whether required offline Docker images exist locally."""
    if shutil.which("docker") is None:
        print("[UNAVAILABLE] docker command absent")
        return 1
    missing = []
    for image in IMAGES:
        result = subprocess.run(
            ["docker", "image", "inspect", image],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        print(f"[{'OK' if result.returncode == 0 else 'MISSING'}] {image}")
        if result.returncode:
            missing.append(image)
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
