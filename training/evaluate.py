"""Evaluate once on untouched mission-level test split and publish honest metrics."""
# ruff: noqa: D101, D102, D103, D107

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support


def main() -> None:
    d = np.load("training/data/dataset.npz")
    split = json.loads(Path("training/registry/phase3-v1/split.json").read_text())
    mask = np.isin(d["mission"], split["test"])
    X = d["X"][mask]
    y = d["y"][mask]
    profiles = d["profile"][mask]
    clf = joblib.load("training/registry/phase3-v1/classifier.joblib")
    pred = clf.predict(X)
    labels = clf.classes_.tolist()
    p, r, f, _ = precision_recall_fscore_support(y, pred, labels=labels, zero_division=0)
    per = {
        k: {"precision": float(a), "recall": float(b), "f1": float(c)}
        for k, a, b, c in zip(labels, p, r, f, strict=True)
    }
    by_profile = {
        pr: float(np.mean(pred[profiles == pr] == y[profiles == pr]))
        for pr in sorted(set(profiles))
    }
    false_alarms = int(np.sum((y == "healthy") & (pred != "healthy")))
    metrics = {
        "synthetic": True,
        "simulation_calibrated": True,
        "split": "untouched mission-level test",
        "confusion_matrix": {
            "labels": labels,
            "values": confusion_matrix(y, pred, labels=labels).tolist(),
        },
        "per_fault": per,
        "per_profile_accuracy": by_profile,
        "macro_precision": float(np.mean(p)),
        "macro_recall": float(np.mean(r)),
        "macro_f1": float(np.mean(f)),
        "false_alarms_per_mission_hour": float(
            false_alarms / max(1, len(set(d["mission"][mask]))) * 10
        ),
        "lead_time_seconds": None,
        "rul_error": None,
        "drift_vs_overheat": {
            "sensor_drift_recall": per.get("sensor_failure", {}).get("recall"),
            "cooling_recall": per.get("cooling_degradation", {}).get("recall"),
        },
        "limitations": [
            "Bounded synthetic vectors are not real-engine validation.",
            "Lead time and RUL accuracy require longer held-out trajectories and are not claimed.",
        ],
    }
    Path("validation").mkdir(exist_ok=True)
    Path("validation/analytics-metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
