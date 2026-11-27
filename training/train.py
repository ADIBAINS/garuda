"""Mission-split deterministic compact gradient-boosted model training."""
# ruff: noqa: D101, D102, D103, D107

from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path

import joblib
import numpy as np
import sklearn
from garuda_analytics.features import FEATURE_VERSION
from sklearn.calibration import CalibratedClassifierCV, FrozenEstimator
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.model_selection import GroupShuffleSplit


def hashes(path: Path) -> None:
    files = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(path.iterdir())
        if p.name != "checksums.json"
    }
    (path / "checksums.json").write_text(json.dumps(files, indent=2, sort_keys=True) + "\n")


def main() -> None:
    d = np.load("training/data/dataset.npz")
    X = d["X"]
    y = d["y"]
    groups = d["mission"]
    schema = d["schema"].tolist()
    outer = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=26054)
    trainval, test = next(outer.split(X, y, groups))
    inner = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=26055)
    tr_rel, val_rel = next(inner.split(X[trainval], y[trainval], groups[trainval]))
    train = trainval[tr_rel]
    val = trainval[val_rel]
    assert not (
        set(groups[train]) & set(groups[val])
        or set(groups[train]) & set(groups[test])
        or set(groups[val]) & set(groups[test])
    )
    base = HistGradientBoostingClassifier(
        max_iter=60, max_leaf_nodes=15, l2_regularization=0.1, random_state=26054
    ).fit(X[train], y[train])
    clf = CalibratedClassifierCV(FrozenEstimator(base), method="sigmoid").fit(X[val], y[val])
    iso = IsolationForest(n_estimators=40, random_state=26054, n_jobs=1).fit(
        X[train][y[train] == "healthy"]
    )
    out = Path("training/registry/phase3-v1")
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, out / "classifier.joblib", compress=3)
    joblib.dump(iso, out / "isolation.joblib", compress=3)
    split = {
        "train": sorted(set(groups[train].tolist())),
        "validation": sorted(set(groups[val].tolist())),
        "test": sorted(set(groups[test].tolist())),
    }
    (out / "split.json").write_text(json.dumps(split, indent=2, sort_keys=True) + "\n")
    metadata = {
        "model_version": "phase3-v1",
        "classifier": "sklearn HistGradientBoostingClassifier calibrated sigmoid (compact gradient-boosted equivalent; XGBoost avoided for portable runtime/build compatibility)",
        "feature_version": FEATURE_VERSION,
        "feature_schema": schema,
        "classes": clf.classes_.tolist(),
        "seed": 26054,
        "synthetic": True,
        "simulation_calibrated": True,
        "dependencies": {"python": platform.python_version(), "sklearn": sklearn.__version__},
        "calibration": "sigmoid held-out mission validation",
        "shap": "unavailable for calibrated wrapper; no values fabricated",
        "dataset_sha256": json.loads(Path("training/data/manifest.json").read_text())["sha256"],
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    np.save(out / "shap_reference.npy", X[train[: min(16, len(train))]])
    hashes(out)


if __name__ == "__main__":
    main()
