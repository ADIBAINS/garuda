"""Deterministic, simulator-isolated digital twin state engine."""
# ruff: noqa: D107

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from statistics import median
from uuid import UUID

from garuda_contracts.common import Quality, RecordMetadata, SourceKind, Unit
from garuda_contracts.telemetry import TelemetrySample
from garuda_contracts.twin import ChannelState, SubsystemState, TwinConfidence, TwinSnapshot

SUBSYSTEMS = (
    "combustion",
    "cooling",
    "lubrication",
    "fuel_injection",
    "vibration",
    "electrical",
    "sensor_data_quality",
)


@dataclass(frozen=True)
class TwinConfig:
    """Versioned filtering and healthy residual calibration."""

    analysis_period_us: int = 100_000
    hampel_window_seconds: float = 2.0
    hampel_sigma: float = 3.0
    smoothing_alpha: float = 0.25
    trend_window_seconds: float = 5.0
    residual_scales: dict[str, float] = field(default_factory=dict)
    version: str = "twin-1.0.0"


@dataclass
class _History:
    measured: float | None = None
    quality: Quality = Quality.UNAVAILABLE
    last_valid_us: int | None = None
    raw: deque[tuple[int, float]] = field(default_factory=deque)
    filtered: float | None = None
    filtered_history: deque[tuple[int, float]] = field(default_factory=deque)


_DEFAULT_SCALES = {
    "rpm": 15.0,
    "throttle": 0.01,
    "load": 0.02,
    "oil_pressure": 15000.0,
    "oil_temperature": 3.0,
    "fuel_flow": 0.0003,
    "battery_voltage": 0.2,
    "alternator_current": 2.0,
    "alternator_voltage": 0.2,
    "altitude": 10.0,
    "ambient_temperature": 1.0,
    "ambient_pressure": 150.0,
}
_CONTEXT = {"throttle", "load", "altitude", "ambient_temperature", "ambient_pressure", "rpm"}


class HealthyExpectationModel:
    """Nominal reduced-order expectations using observable, validated context only."""

    def expected(self, channel: str, observations: dict[str, float]) -> float:
        """Return an independent synthetic healthy expectation."""
        throttle = float(observations.get("throttle", 0.62))
        load = float(observations.get("load", 0.68))
        altitude = float(observations.get("altitude", 1200.0))
        ambient = float(observations.get("ambient_temperature", 288.15 - 0.0065 * altitude))
        pressure = float(
            observations.get(
                "ambient_pressure", 101325.0 * max(0.1, (1 - 2.25577e-5 * altitude) ** 5.25588)
            )
        )
        density = pressure / 101325.0 * 288.15 / max(ambient, 1.0)
        rpm = float(observations.get("rpm", 650.0 + 2300.0 * throttle * density))
        if channel in observations and channel in _CONTEXT - {"rpm"}:
            return observations[channel]
        if channel == "rpm":
            return 650.0 + 2300.0 * throttle * density
        if channel.startswith("cht_"):
            return 390.0 + 85.0 * load
        if channel.startswith("egt_"):
            return 780.0 + 310.0 * load
        if channel == "oil_pressure":
            return 120000.0 + 135.0 * rpm
        if channel == "oil_temperature":
            return 345.0 + 35.0 * load
        if channel == "fuel_flow":
            return max(0.0, 0.002 + rpm * load * 4.5e-6)
        vibration = 1.0 + 4.0 * load
        factors = {
            "vibration_rms": 1.0,
            "vibration_order_1": 0.55,
            "vibration_order_2": 0.28,
            "vibration_broadband": 0.2,
            "vibration_bearing": 0.1,
        }
        if channel in factors:
            return vibration * factors[channel]
        if channel.startswith("injection_timing_"):
            return 0.18
        if channel.startswith("injection_pulse_width_"):
            return 0.003 + self.expected("fuel_flow", observations) * 0.05
        if channel in {"battery_voltage", "alternator_voltage"}:
            return 14.2
        if channel == "alternator_current":
            return 18.0 + 15.0 * load
        return 0.0


def hampel_filter(values: list[float], sigma: float = 3.0) -> float:
    """Replace a latest-window outlier with the median (MAD robust scale)."""
    if not values:
        raise ValueError("Hampel filtering requires values")
    center = median(values)
    mad = median(abs(value - center) for value in values)
    if mad == 0.0:
        return center if len(values) >= 3 and values[-1] != center else values[-1]
    return center if abs(values[-1] - center) > sigma * 1.4826 * mad else values[-1]


def subsystem_for_channel(channel: str) -> str:
    """Map every canonical channel deterministically to one of seven subsystems."""
    if channel.startswith(("egt_",)) or channel in {"rpm", "throttle", "load"}:
        return "combustion"
    if channel.startswith("cht_") or channel in {
        "ambient_temperature",
        "ambient_pressure",
        "altitude",
    }:
        return "cooling"
    if channel.startswith("oil_"):
        return "lubrication"
    if channel.startswith("injection_") or channel == "fuel_flow":
        return "fuel_injection"
    if channel.startswith("vibration_"):
        return "vibration"
    if channel in {"battery_voltage", "alternator_current", "alternator_voltage"}:
        return "electrical"
    return "sensor_data_quality"


class DigitalTwin:
    """Maintain complete per-channel state on explicit 100 ms analysis ticks."""

    def __init__(
        self,
        channels: dict[str, tuple[Unit, int]],
        config: TwinConfig | None = None,
        expectation: HealthyExpectationModel | None = None,
    ) -> None:
        self.channels = channels
        self.config = config or TwinConfig()
        self.expectation = expectation or HealthyExpectationModel()
        self._states = {name: _History() for name in channels}
        self._context: dict[str, float] = {}
        self._last_tick_us: int | None = None
        self.unknown_channels = 0
        self.invalid_samples = 0

    def ingest(self, samples: list[TelemetrySample]) -> None:
        """Preserve raw values while excluding unknown/invalid samples from model context."""
        for sample in samples:
            state = self._states.get(sample.channel)
            if state is None:
                self.unknown_channels += 1
                continue
            state.measured = sample.value
            state.quality = sample.quality
            if sample.quality in {Quality.INVALID, Quality.UNAVAILABLE}:
                self.invalid_samples += 1
                continue
            state.last_valid_us = sample.mission_time_us
            state.raw.append((sample.mission_time_us, sample.value))
            if sample.channel in _CONTEXT:
                self._context[sample.channel] = sample.value

    def snapshot(
        self,
        mission_id: UUID,
        mission_time_us: int,
        sequence: int,
        ingest_timestamp: datetime | None = None,
        source: SourceKind = SourceKind.LIVE_CAN,
    ) -> TwinSnapshot:
        """Advance all channels at a monotonic 10 Hz tick and return synchronized state."""
        if (
            self._last_tick_us is not None
            and mission_time_us < self._last_tick_us + self.config.analysis_period_us
        ):
            raise ValueError("twin snapshots require monotonic 10 Hz tick semantics")
        self._last_tick_us = mission_time_us
        states: list[ChannelState] = []
        for name, (unit, period) in self.channels.items():
            history = self._states[name]
            age = (
                mission_time_us - history.last_valid_us
                if history.last_valid_us is not None
                else period * 10
            )
            expected = self.expectation.expected(name, self._context)
            unavailable, stale = age >= period * 10, age >= period * 3
            valid = history.last_valid_us is not None and history.quality not in {
                Quality.INVALID,
                Quality.UNAVAILABLE,
            }
            cutoff = mission_time_us - int(self.config.hampel_window_seconds * 1_000_000)
            while history.raw and history.raw[0][0] < cutoff:
                history.raw.popleft()
            estimated = not valid or stale
            candidate = (
                hampel_filter([value for _, value in history.raw], self.config.hampel_sigma)
                if valid and history.raw
                else expected
            )
            if estimated and history.filtered is not None:
                candidate = (expected + history.filtered) / 2.0
            history.filtered = (
                candidate
                if history.filtered is None
                else self.config.smoothing_alpha * candidate
                + (1 - self.config.smoothing_alpha) * history.filtered
            )
            filtered = history.filtered
            assert filtered is not None
            history.filtered_history.append((mission_time_us, filtered))
            trend_cutoff = mission_time_us - int(self.config.trend_window_seconds * 1_000_000)
            while history.filtered_history and history.filtered_history[0][0] < trend_cutoff:
                history.filtered_history.popleft()
            trend = 0.0
            if len(history.filtered_history) > 1:
                first_t, first_v = history.filtered_history[0]
                trend = (filtered - first_v) / max((mission_time_us - first_t) / 1_000_000, 1e-9)
            measured = history.measured
            residual = (
                measured - expected if measured is not None and valid and not unavailable else None
            )
            scale = self.config.residual_scales.get(name, self._fallback_scale(name))
            quality = (
                Quality.UNAVAILABLE
                if unavailable
                else Quality.STALE
                if stale
                else Quality.ESTIMATED
                if estimated
                else history.quality
            )
            confidence = 0.0 if unavailable else max(0.1, 1.0 - max(0, age) / (period * 10))
            states.append(
                ChannelState(
                    channel=name,
                    unit=unit,
                    measured=history.measured,
                    expected=expected,
                    residual=residual,
                    normalized_residual=residual / scale if residual is not None else None,
                    filtered=None if unavailable else history.filtered,
                    trend=None if unavailable else trend,
                    freshness_us=max(0, age),
                    quality=quality,
                    confidence=confidence,
                    is_estimated=estimated,
                )
            )
        available = sum(item.quality is not Quality.UNAVAILABLE for item in states)
        overall = sum(item.confidence for item in states) / len(states)
        subsystem_states = []
        for subsystem in SUBSYSTEMS:
            members = [item for item in states if subsystem_for_channel(item.channel) == subsystem]
            confidence = (
                sum(item.confidence for item in members) / len(members) if members else overall
            )
            subsystem_states.append(
                SubsystemState(name=subsystem, confidence=confidence, degraded=confidence < 0.5)
            )
        ingest = ingest_timestamp or datetime.now(UTC)
        source_time = datetime(2000, 1, 1, tzinfo=UTC) + timedelta(microseconds=mission_time_us)
        return TwinSnapshot(
            mission_id=mission_id,
            mission_time_us=mission_time_us,
            channels=states,
            subsystems=subsystem_states,
            confidence=TwinConfidence(
                overall=overall, available_channels=available, total_channels=len(states)
            ),
            metadata=RecordMetadata(
                schema_version="1.0.0",
                source_timestamp=source_time,
                ingest_timestamp=ingest,
                sequence=sequence,
                config_version=self.config.version,
                source=source,
            ),
        )

    @staticmethod
    def _fallback_scale(channel: str) -> float:
        if channel in _DEFAULT_SCALES:
            return _DEFAULT_SCALES[channel]
        if channel.startswith("cht_"):
            return 3.0
        if channel.startswith("egt_"):
            return 8.0
        if channel.startswith("vibration_"):
            return 0.5
        if channel.startswith("injection_timing_"):
            return 0.01
        if channel.startswith("injection_pulse_width_"):
            return 0.0002
        return 1.0
