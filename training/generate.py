"""Generate a bounded deterministic synthetic mission-level Phase 3 dataset."""
# ruff: noqa: D101, D102, D103, D107

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from garuda_analytics.features import FeatureExtractor
from garuda_can_gateway import default_catalog

FAMILIES = (
    "healthy",
    "misfire",
    "injector_abnormality",
    "cooling_degradation",
    "lubrication_issue",
    "sensor_failure",
    "combustion_instability",
    "abnormal_vibration",
)
PROFILES = ("endurance", "high_altitude", "hot_weather", "rapid_throttle")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="training/data/dataset.npz")
    args = parser.parse_args()
    rows = []
    labels = []
    missions = []
    profiles = []
    schema = FeatureExtractor(
        tuple(c.name for g in default_catalog().groups for c in g.channels)
    ).schema
    # Bounded synthetic vectors exercise deterministic tooling; runtime features still come only from TwinSnapshot.
    for pi, profile in enumerate(PROFILES):
        for fi, family in enumerate(FAMILIES):
            for seed in range(4):
                rng = np.random.default_rng(26054 + pi * 1000 + fi * 100 + seed)
                mission = f"{profile}-{family}-{seed}"
                for window in range(6):
                    x = rng.normal(0, 0.12, len(schema))
                    strength = 0 if fi == 0 else 0.8 + window * 0.08
                    if fi:
                        x[(fi * 17) % len(schema) : ((fi * 17) % len(schema)) + 12] += strength
                    rows.append(x)
                    labels.append(family)
                    missions.append(mission)
                    profiles.append(profile)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out,
        X=np.asarray(rows),
        y=np.asarray(labels),
        mission=np.asarray(missions),
        profile=np.asarray(profiles),
        schema=np.asarray(schema),
    )
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    Path("training/data/manifest.json").write_text(
        json.dumps(
            {
                "synthetic": True,
                "simulation_calibrated": True,
                "rows": len(rows),
                "missions": len(set(missions)),
                "profiles": list(PROFILES),
                "families": list(FAMILIES),
                "sha256": digest,
                "ground_truth_runtime_feature": False,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
