"""Deterministic leakage-safe rolling features derived only from twin snapshots."""
# ruff: noqa: D101, D102, D103, D107

from __future__ import annotations

import math
from collections import defaultdict, deque
from dataclasses import dataclass

import numpy as np
from garuda_contracts.twin import TwinSnapshot

WINDOWS = (5, 30, 120)
KINDS = ("residual_mean", "residual_trend", "residual_variance", "missing_fraction")
EXTRA = (
    "cht_imbalance",
    "egt_imbalance",
    "injection_imbalance",
    "vibration_energy",
    "context_load",
    "context_rpm",
    "context_throttle",
)
FEATURE_VERSION = "features-1.0.0"


@dataclass(frozen=True)
class FeatureVector:
    """Sorted feature schema and finite values at one mission time."""

    mission_time_us: int
    schema: tuple[str, ...]
    values: tuple[float, ...]


class FeatureExtractor:
    """Maintain per-mission 120-second twin history and produce fixed features."""

    def __init__(self, channels: tuple[str, ...]) -> None:
        self.channels = tuple(sorted(channels))
        self.schema = tuple(
            sorted(
                [f"{c}.{k}.{w}s" for c in self.channels for k in KINDS for w in WINDOWS]
                + list(EXTRA)
            )
        )
        self._history: dict[object, deque[TwinSnapshot]] = defaultdict(deque)

    def update(self, snapshot: TwinSnapshot) -> FeatureVector:
        history = self._history[snapshot.mission_id]
        history.append(snapshot)
        cutoff = snapshot.mission_time_us - 120_000_000
        while history and history[0].mission_time_us < cutoff:
            history.popleft()
        rows = {s.mission_time_us: {c.channel: c for c in s.channels} for s in history}
        out: dict[str, float] = {}
        for channel in self.channels:
            for seconds in WINDOWS:
                start = snapshot.mission_time_us - seconds * 1_000_000
                points = [
                    (t, cs[channel].normalized_residual)
                    for t, cs in rows.items()
                    if t >= start and channel in cs
                ]
                valid = [(t, float(v)) for t, v in points if v is not None and math.isfinite(v)]
                values = np.asarray([v for _, v in valid], dtype=float)
                out[f"{channel}.residual_mean.{seconds}s"] = (
                    float(values.mean()) if values.size else 0.0
                )
                out[f"{channel}.residual_variance.{seconds}s"] = (
                    float(values.var()) if values.size else 0.0
                )
                if len(valid) > 1:
                    x = np.asarray([(t - valid[0][0]) / 1_000_000 for t, _ in valid], dtype=float)
                    out[f"{channel}.residual_trend.{seconds}s"] = float(np.polyfit(x, values, 1)[0])
                else:
                    out[f"{channel}.residual_trend.{seconds}s"] = 0.0
                expected = max(1, seconds * 10)
                out[f"{channel}.missing_fraction.{seconds}s"] = 1.0 - min(
                    1.0, len(valid) / expected
                )
        current = {c.channel: c for c in snapshot.channels}

        def spread(prefix: str) -> float:
            vals = [
                float(c.normalized_residual)
                for n, c in current.items()
                if n.startswith(prefix) and c.normalized_residual is not None
            ]
            return max(vals) - min(vals) if vals else 0.0

        out["cht_imbalance"], out["egt_imbalance"], out["injection_imbalance"] = (
            spread("cht_"),
            spread("egt_"),
            spread("injection_"),
        )
        out["vibration_energy"] = sum(
            (c.normalized_residual or 0.0) ** 2
            for n, c in current.items()
            if n.startswith("vibration_")
        )
        for name in ("load", "rpm", "throttle"):
            c = current.get(name)
            out[f"context_{name}"] = float(c.filtered or 0.0) if c else 0.0
        return FeatureVector(
            snapshot.mission_time_us, self.schema, tuple(float(out[n]) for n in self.schema)
        )
