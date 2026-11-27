"""Generate compact stable Phase 1 fixtures and hash manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from garuda_can_gateway import CaptureFile, default_catalog
from garuda_contracts.mission import MissionProfile
from garuda_simulator import FaultSpec, MissionRunner, SimulationConfig


def main() -> None:
    """Generate healthy/profile/fault fixtures deterministically."""
    output = Path("tests/fixtures/phase1")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {}
    cases = [
        ("healthy_endurance", MissionProfile.ENDURANCE, ()),
        *[
            (f"profile_{p.value}", p, ())
            for p in MissionProfile
            if p is not MissionProfile.ENDURANCE
        ],
    ]
    faults = [
        "misfire",
        "injector_abnormality",
        "cooling_degradation",
        "lubrication_issue",
        "sensor_failure",
        "combustion_instability",
        "abnormal_vibration",
    ]
    cases += [
        (
            f"fault_{name}",
            MissionProfile.ENDURANCE,
            (
                FaultSpec(
                    name,
                    "drift" if name == "sensor_failure" else "default",
                    0,
                    200_000,
                    0.6,
                    "ramp",
                    2,
                ),
            ),
        )
        for name in faults
    ]
    for name, profile, schedule in cases:
        config = SimulationConfig(profile, 7, 200_000, schedule)
        frames, truth = MissionRunner(default_catalog(), config).run()
        capture = output / f"{name}.gcap"
        truth_path = output / f"{name}.truth.ndjson"
        CaptureFile.write(capture, frames)
        truth_path.write_bytes(truth)
        manifest[name] = {
            "capture_sha256": hashlib.sha256(capture.read_bytes()).hexdigest(),
            "truth_sha256": hashlib.sha256(truth).hexdigest(),
            "mission_id": str(config.mission_id),
        }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
