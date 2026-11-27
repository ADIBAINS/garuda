#!/usr/bin/env python3
"""Regenerate schemas/types and fail when committed outputs were stale."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATHS = (ROOT / "packages/contracts/schema", ROOT / "apps/dashboard/src/types/generated")


def hashes() -> dict[str, str]:
    """Return hashes for generated schema and TypeScript files."""
    return {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for root in PATHS
        for p in sorted(root.glob("*"))
        if p.is_file()
    }


def main() -> int:
    """Regenerate generated files and fail if outputs changed."""
    before = hashes()
    subprocess.run(
        ["uv", "run", "python", "packages/contracts/generate_schema.py"], cwd=ROOT, check=True
    )
    subprocess.run(["pnpm", "run", "generate:types"], cwd=ROOT, check=True)
    after = hashes()
    if before != after:
        print("generated artifacts were stale; regenerated files differ")
        return 1
    if (
        subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    ):
        return subprocess.run(
            [
                "git",
                "diff",
                "--exit-code",
                "--",
                "packages/contracts/schema",
                "apps/dashboard/src/types/generated",
            ],
            cwd=ROOT,
            check=False,
        ).returncode
    print(f"generated artifacts stable without git: {len(after)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
