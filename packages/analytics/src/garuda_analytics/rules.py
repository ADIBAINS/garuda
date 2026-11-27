"""Always-active synthetic safety and cross-signal diagnostic rules."""

from __future__ import annotations

from dataclasses import dataclass

from garuda_contracts.common import Quality
from garuda_contracts.faults import FaultFamily
from garuda_contracts.twin import TwinSnapshot


@dataclass(frozen=True)
class RuleHit:
    """One deterministic safety-rule hit."""

    rule_id: str
    family: FaultFamily
    channel: str
    hard: bool = False
    prelimit: bool = False
    severe: bool = False
    confidence: float = 1.0


LIMITS = {
    "rpm": (None, 2750, None, 3000),
    "oil_pressure": (180000, None, 100000, None),
    "oil_temperature": (None, 410, None, 430),
    "battery_voltage": (11.5, None, 10.5, None),
    "vibration_rms": (None, 18, None, 30),
}


def evaluate_rules(snapshot: TwinSnapshot) -> tuple[RuleHit, ...]:
    """Evaluate limits, quality, and physically corroborated cross-signal checks."""
    channels = {c.channel: c for c in snapshot.channels}
    hits = []
    for name, c in channels.items():
        family = FaultFamily.SENSOR_FAILURE
        if name.startswith("cht_"):
            family = FaultFamily.COOLING_DEGRADATION
        elif name.startswith("egt_"):
            family = FaultFamily.COMBUSTION_INSTABILITY
        elif name.startswith("oil_"):
            family = FaultFamily.LUBRICATION_ISSUE
        elif name.startswith("vibration_"):
            family = FaultFamily.ABNORMAL_VIBRATION
        low, high, hard_low, hard_high = LIMITS.get(name, (None, None, None, None))
        value = c.measured
        if value is not None:
            hard = (hard_low is not None and value <= hard_low) or (
                hard_high is not None and value >= hard_high
            )
            pre = (low is not None and value <= low) or (high is not None and value >= high)
            if hard or pre:
                hits.append(
                    RuleHit(
                        f"limit.{name}",
                        family,
                        name,
                        hard,
                        pre,
                        abs(c.normalized_residual or 0) >= 5,
                    )
                )
        if c.quality in {Quality.STALE, Quality.UNAVAILABLE, Quality.INVALID}:
            hits.append(
                RuleHit(
                    f"quality.{c.quality.value}",
                    FaultFamily.SENSOR_FAILURE,
                    name,
                    confidence=1 - c.confidence,
                )
            )
        if abs(c.normalized_residual or 0) >= 5:
            hits.append(
                RuleHit(
                    "residual.severe",
                    family,
                    name,
                    severe=True,
                    confidence=min(1, abs(c.normalized_residual or 0) / 10),
                )
            )
    cht = [c for n, c in channels.items() if n.startswith("cht_")]
    hot = [c for c in cht if (c.normalized_residual or 0) > 3]
    oil = channels.get("oil_temperature")
    corroborated = len(hot) >= 2 or bool(oil and (oil.normalized_residual or 0) > 2)
    if len(hot) == 1 and not corroborated:
        hits.append(
            RuleHit(
                "cross_signal.isolated_cht_drift",
                FaultFamily.SENSOR_FAILURE,
                hot[0].channel,
                severe=True,
                confidence=0.95,
            )
        )
        hits = [
            h
            for h in hits
            if not (h.family is FaultFamily.COOLING_DEGRADATION and h.channel == hot[0].channel)
        ]
    elif corroborated:
        hits.append(
            RuleHit(
                "cross_signal.cooling_corroborated",
                FaultFamily.COOLING_DEGRADATION,
                "cht_group",
                severe=True,
                confidence=0.95,
            )
        )
    return tuple(hits)
