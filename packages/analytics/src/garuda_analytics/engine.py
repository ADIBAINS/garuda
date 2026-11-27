"""Fusion, event hysteresis, exact health formula, and synthetic RUL."""
# ruff: noqa: D101, D102, D103, D107

from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from uuid import NAMESPACE_URL, UUID, uuid5

import numpy as np
from garuda_contracts.common import Lifecycle, RecordMetadata, Severity, SourceKind
from garuda_contracts.faults import Evidence, FaultEvent, FaultFamily, RankedDiagnosis
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.rul import RulEstimate, RulUnavailableReason
from garuda_contracts.twin import TwinSnapshot
from scipy.stats import spearmanr, theilslopes  # type: ignore[import-untyped]
from sklearn.metrics import r2_score  # type: ignore[import-untyped]

from .features import FeatureExtractor, FeatureVector
from .ml import ArtifactRuntime, CircuitBreaker, Inference
from .rules import RuleHit, evaluate_rules

FAMILIES = tuple(FaultFamily)
SUBSYSTEMS = (
    "combustion",
    "cooling",
    "lubrication",
    "fuel_injection",
    "vibration",
    "electrical",
    "sensor_data_quality",
)
MAPPING = {
    FaultFamily.MISFIRE: "combustion",
    FaultFamily.INJECTOR_ABNORMALITY: "fuel_injection",
    FaultFamily.COOLING_DEGRADATION: "cooling",
    FaultFamily.LUBRICATION_ISSUE: "lubrication",
    FaultFamily.SENSOR_FAILURE: "sensor_data_quality",
    FaultFamily.COMBUSTION_INSTABILITY: "combustion",
    FaultFamily.ABNORMAL_VIBRATION: "vibration",
}


def degradation_indicator(normalized_residuals: Iterable[float | None]) -> float:
    """Return bounded health from the worst required normalized residual."""
    severity = max((abs(value or 0.0) * 10 for value in normalized_residuals), default=0.0)
    return max(0.0, min(100.0, 100.0 - severity))


@dataclass(frozen=True)
class AnalyticsResult:
    vector: FeatureVector
    rules: tuple[RuleHit, ...]
    diagnoses: tuple[RankedDiagnosis, ...]
    event: FaultEvent | None
    health: HealthSnapshot
    rul: RulEstimate | None
    degraded: bool


@dataclass
class _State:
    lifecycle: Lifecycle = Lifecycle.NORMAL
    candidate_since: int | None = None
    below_since: int | None = None
    event_id: UUID | None = None
    onset_us: int = 0
    prior: Lifecycle = Lifecycle.WARNING


class AnalyticsEngine:
    """The sole stateful analytics stage inserted into ProcessingPipeline."""

    def __init__(self, extractor: FeatureExtractor, model: ArtifactRuntime | None = None) -> None:
        self.extractor = extractor
        self.model = model
        self.circuit = CircuitBreaker()
        self.states: dict[tuple[UUID, FaultFamily], _State] = defaultdict(_State)
        self.rul_history: dict[tuple[UUID, FaultFamily], deque[tuple[int, float]]] = defaultdict(
            lambda: deque(maxlen=2000)
        )
        if model is not None:
            self.circuit.open = False
            self.circuit.reason = "healthy"

    def process(self, snapshot: TwinSnapshot, now: datetime) -> AnalyticsResult:
        vector = self.extractor.update(snapshot)
        rules = evaluate_rules(snapshot)
        inference = None
        if self.model is not None and not self.circuit.forced:
            try:
                inference = self.model.infer(vector)
                self.circuit.success(snapshot.mission_time_us)
            except Exception as exc:
                self.circuit.fail(
                    f"inference_failure:{type(exc).__name__}", snapshot.mission_time_us
                )
        else:
            self.circuit.heartbeat(snapshot.mission_time_us)
        diagnoses = self._diagnoses(snapshot, rules, inference)
        event = self._event(snapshot, diagnoses, rules, now)
        health = self._health(snapshot, diagnoses, inference, now)
        rul = self._rul(snapshot, diagnoses, now)
        return AnalyticsResult(vector, rules, diagnoses, event, health, rul, self.circuit.open)

    def _diagnoses(
        self, s: TwinSnapshot, rules: tuple[RuleHit, ...], inf: Inference | None
    ) -> tuple[RankedDiagnosis, ...]:
        by = {f: 0.0 for f in FAMILIES}
        for h in rules:
            by[h.family] = max(
                by[h.family], 1.0 if h.hard else 0.75 if h.prelimit or h.severe else 0.6
            )
        if inf is not None and not self.circuit.open:
            for f in FAMILIES:
                by[f] = max(by[f], inf.probabilities.get(f.value, 0.0))
        channels = {c.channel: c for c in s.channels}
        result = []
        ordered = sorted(FAMILIES, key=lambda f: (-by[f], f.value))
        for rank, f in enumerate(ordered, 1):
            evidence = []
            for h in [x for x in rules if x.family is f][:5]:
                c = channels.get(h.channel)
                evidence.append(
                    Evidence(
                        signal=h.channel,
                        direction="inconsistent" if f is FaultFamily.SENSOR_FAILURE else "high",
                        measured=c.measured if c else None,
                        expected=c.expected if c else None,
                        residual=c.residual if c else None,
                        trend=c.trend if c else None,
                        unit=c.unit if c else next(iter(channels.values())).unit,
                        confidence=h.confidence,
                        source=f"rule:{h.rule_id}",
                    )
                )
            result.append(
                RankedDiagnosis(family=f, probability=by[f], rank=rank, evidence=evidence)
            )
        return tuple(result)

    def _event(
        self,
        s: TwinSnapshot,
        d: tuple[RankedDiagnosis, ...],
        rules: tuple[RuleHit, ...],
        now: datetime,
    ) -> FaultEvent | None:
        top = d[0]
        key = (s.mission_id, top.family)
        st = self.states[key]
        t = s.mission_time_us
        hard = any(x.hard for x in rules)
        pre = any(x.prelimit or x.severe for x in rules)
        corroborated = len(top.evidence) >= 2 or any(
            "corroborated" in e.source for e in top.evidence
        )
        target = st.lifecycle
        condition = False
        duration = 0
        if hard:
            target = Lifecycle.CRITICAL
            condition = True
        elif st.lifecycle is Lifecycle.NORMAL and top.probability >= 0.55:
            target = Lifecycle.WATCH
            condition = True
            duration = 3_000_000
        elif st.lifecycle is Lifecycle.WATCH and (top.probability >= 0.70 or pre):
            target = Lifecycle.WARNING
            condition = True
            duration = 5_000_000
        elif st.lifecycle is Lifecycle.WARNING and top.probability >= 0.90 and corroborated:
            target = Lifecycle.CRITICAL
            condition = True
            duration = 3_000_000
        if condition:
            st.below_since = None
            st.candidate_since = st.candidate_since if st.candidate_since is not None else t
            if t - st.candidate_since >= duration:
                if st.lifecycle is Lifecycle.NORMAL:
                    st.onset_us = st.candidate_since
                    st.event_id = uuid5(NAMESPACE_URL, f"{s.mission_id}:{top.family}:{st.onset_us}")
                st.prior = (
                    target
                    if target in {Lifecycle.WATCH, Lifecycle.WARNING, Lifecycle.CRITICAL}
                    else st.prior
                )
                st.lifecycle = target
                st.candidate_since = None
        elif st.lifecycle in {Lifecycle.WATCH, Lifecycle.WARNING, Lifecycle.CRITICAL}:
            st.candidate_since = None
            if top.probability < 0.45 and not pre:
                st.below_since = st.below_since if st.below_since is not None else t
                if t - st.below_since >= 10_000_000:
                    st.lifecycle = Lifecycle.RECOVERING
                    st.below_since = t
            else:
                st.below_since = None
        elif st.lifecycle is Lifecycle.RECOVERING:
            if top.probability >= 0.55 or pre:
                st.lifecycle = st.prior
                st.below_since = None
            elif st.below_since is not None and t - st.below_since >= 30_000_000:
                st.lifecycle = Lifecycle.RESOLVED
        if st.lifecycle is Lifecycle.NORMAL or st.event_id is None:
            return None
        severity = {
            Lifecycle.WATCH: Severity.WATCH,
            Lifecycle.WARNING: Severity.WARNING,
            Lifecycle.CRITICAL: Severity.CRITICAL,
            Lifecycle.RECOVERING: Severity.INFO,
            Lifecycle.RESOLVED: Severity.INFO,
        }[st.lifecycle]
        return FaultEvent(
            event_id=st.event_id,
            mission_id=s.mission_id,
            family=top.family,
            severity=severity,
            probability=top.probability,
            lifecycle=st.lifecycle,
            onset_us=st.onset_us,
            detected_us=t,
            diagnoses=list(d),
            metadata=self._meta(s, now),
        )

    def _health(
        self, s: TwinSnapshot, d: tuple[RankedDiagnosis, ...], inf: Inference | None, now: datetime
    ) -> HealthSnapshot:
        scores = {}
        for sub in SUBSYSTEMS:
            members = [
                c
                for c in s.channels
                if (sub == "sensor_data_quality" and c.quality.value != "good")
                or (sub != "sensor_data_quality" and self._channel_sub(c.channel) == sub)
            ]
            residual = sum(min(100, abs(c.normalized_residual or 0) * 10) for c in members) / max(
                1, len(members)
            )
            trend = sum(min(100, abs(c.trend or 0) * 10) for c in members) / max(1, len(members))
            candidates = [x.probability for x in d if MAPPING[x.family] == sub]
            prob = (
                max(candidates, default=0) * 100 if inf is not None and not self.circuit.open else 0
            )
            persistence = max(
                (
                    min(100, (s.mission_time_us - st.onset_us) / 100_000)
                    for (m, f), st in self.states.items()
                    if m == s.mission_id
                    and MAPPING[f] == sub
                    and st.lifecycle is not Lifecycle.NORMAL
                ),
                default=0,
            )
            scores[sub] = max(
                0,
                min(100, 100 - (0.35 * residual + 0.25 * persistence + 0.25 * prob + 0.15 * trend)),
            )
        mean = sum(scores.values()) / 7
        overall = min(mean, 0.65 * min(scores.values()) + 0.35 * mean)
        return HealthSnapshot(
            mission_id=s.mission_id,
            mission_time_us=s.mission_time_us,
            overall=overall,
            metadata=self._meta(s, now),
            **scores,
        )

    def _rul(
        self, s: TwinSnapshot, d: tuple[RankedDiagnosis, ...], now: datetime
    ) -> RulEstimate | None:
        top = d[0]
        reason = None
        if self.circuit.open:
            reason = RulUnavailableReason.ML_UNAVAILABLE
        required = [c for c in s.channels if self._channel_sub(c.channel) == MAPPING[top.family]]
        if reason is None and (not required or any(c.filtered is None for c in required)):
            reason = RulUnavailableReason.CHANNELS_UNAVAILABLE
        indicator = degradation_indicator(c.normalized_residual for c in required)
        hist = self.rul_history[(s.mission_id, top.family)]
        hist.append((s.mission_time_us, indicator))
        if reason is None and (s.mission_time_us < 120_000_000 or len(hist) < 30):
            reason = RulUnavailableReason.INSUFFICIENT_HISTORY
        estimate = None
        if reason is None:
            x = np.array([(t - hist[0][0]) / 1e6 for t, _ in hist])
            y = np.array([v for _, v in hist])
            rho = float(spearmanr(x, y).statistic)
            slope, intercept, _, _ = theilslopes(y, x)
            pred = intercept + slope * x
            r2 = float(r2_score(y, pred))
            if not np.isfinite(rho) or rho > -0.8 or slope >= 0:
                reason = RulUnavailableReason.NON_MONOTONIC
            elif r2 < 0.65:
                reason = RulUnavailableReason.POOR_FIT
            else:
                remaining = (20 - (intercept + slope * x[-1])) / slope
                if remaining <= 0 or remaining > 3600:
                    reason = RulUnavailableReason.OUTSIDE_HORIZON
                else:
                    rng = np.random.default_rng(26054)
                    residual = y - pred
                    boots = []
                    for _ in range(200):
                        fit = pred + rng.choice(residual, len(residual))
                        bs, bi, _, _ = theilslopes(fit, x)
                        value = (20 - (bi + bs * x[-1])) / bs if bs < 0 else np.nan
                        if np.isfinite(value) and value > 0:
                            boots.append(value)
                    lo, hi = np.quantile(boots, [0.05, 0.95]) if boots else (remaining, remaining)
                    estimate = (remaining, float(lo), float(hi))
        meta = self._meta(s, now)
        if reason is not None:
            return RulEstimate(
                mission_id=s.mission_id,
                family=top.family,
                model_version=self.model.version if self.model else "unavailable",
                metadata=meta,
                unavailable_reason=reason,
            )
        assert estimate is not None
        return RulEstimate(
            mission_id=s.mission_id,
            family=top.family,
            model_version=self.model.version if self.model else "unavailable",
            metadata=meta,
            median_seconds=estimate[0],
            lower_seconds=estimate[1],
            upper_seconds=estimate[2],
            confidence=0.9,
        )

    @staticmethod
    def _channel_sub(c: str) -> str:
        if c.startswith("cht_") or c.startswith("ambient") or c == "altitude":
            return "cooling"
        if c.startswith("oil_"):
            return "lubrication"
        if c.startswith("injection_") or c == "fuel_flow":
            return "fuel_injection"
        if c.startswith("vibration_"):
            return "vibration"
        if c.startswith(("battery", "alternator")):
            return "electrical"
        return "combustion"

    def _meta(self, s: TwinSnapshot, now: datetime) -> RecordMetadata:
        return s.metadata.model_copy(
            update={
                "ingest_timestamp": now,
                "model_version": self.model.version
                if self.model and not self.circuit.open
                else None,
                "source": SourceKind.MODEL
                if self.model and not self.circuit.open
                else SourceKind.RULE,
            }
        )
