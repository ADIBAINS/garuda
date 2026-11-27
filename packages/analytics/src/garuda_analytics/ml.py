"""Verified deterministic model runtime and logical-time circuit breaker."""
# ruff: noqa: D101, D102, D103, D107

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib  # type: ignore[import-untyped]
import numpy as np

from .features import FEATURE_VERSION, FeatureVector


@dataclass(frozen=True)
class Inference:
    probabilities: dict[str, float]
    anomaly: float
    shap_values: dict[str, float] | None
    shap_unavailable_reason: str | None


class ModelArtifactError(RuntimeError):
    pass


class ArtifactRuntime:
    """Load registry only after checksums and schema compatibility pass."""

    def __init__(self, registry: Path, expected_schema: tuple[str, ...]) -> None:
        meta = json.loads((registry / "metadata.json").read_text())
        checks = json.loads((registry / "checksums.json").read_text())
        for name, digest in checks.items():
            if hashlib.sha256((registry / name).read_bytes()).hexdigest() != digest:
                raise ModelArtifactError(f"checksum mismatch: {name}")
        if (
            meta["feature_version"] != FEATURE_VERSION
            or tuple(meta["feature_schema"]) != expected_schema
        ):
            raise ModelArtifactError("feature schema/version mismatch")
        self.version = str(meta["model_version"])
        self.classes = tuple(meta["classes"])
        self.classifier: Any = joblib.load(registry / "classifier.joblib")
        self.isolation: Any = joblib.load(registry / "isolation.joblib")
        self.shap_reason: str | None = (
            "SHAP unavailable: optional shap dependency/background not supported by compact classifier"
        )

    def infer(self, vector: FeatureVector) -> Inference:
        x = np.asarray([vector.values], dtype=float)
        p = self.classifier.predict_proba(x)[0]
        anomaly = float(np.clip(-self.isolation.decision_function(x)[0] + 0.5, 0, 1))
        return Inference(
            dict(zip(self.classes, map(float, p), strict=True)), anomaly, None, self.shap_reason
        )


class CircuitBreaker:
    """Open within five logical seconds and recover after three successful probes."""

    def __init__(self) -> None:
        self.open = True
        self.reason = "model_unavailable"
        self.last_success_us: int | None = None
        self.consecutive_successes = 0
        self.forced = False

    def force(self, outage: bool, now_us: int) -> None:
        self.forced = outage
        if outage:
            self.fail("demo_forced_outage", now_us)
        else:
            self.consecutive_successes = 0
            self.reason = "recovering"

    def fail(self, reason: str, now_us: int) -> None:
        self.open = True
        self.reason = reason
        self.consecutive_successes = 0

    def success(self, now_us: int) -> None:
        self.last_success_us = now_us
        self.consecutive_successes += 1
        if not self.forced and self.consecutive_successes >= 3:
            self.open = False
            self.reason = "healthy"

    def heartbeat(self, now_us: int) -> None:
        if self.last_success_us is None or now_us - self.last_success_us > 5_000_000:
            self.fail("heartbeat_stale", now_us)
