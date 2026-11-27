"""Pure deterministic reduced-order aero-engine simulation."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

import numpy as np
import yaml
from garuda_can_gateway import Catalog, MissionRegistry, RawCanFrame, encode
from garuda_contracts.mission import MissionProfile

NAMESPACE = UUID("cab4da5a-dca2-5d8b-a573-08a7dbe117e3")


@dataclass(frozen=True)
class FaultSpec:
    """One deterministic synthetic fault instruction."""

    family: str
    submode: str = "default"
    onset_us: int = 0
    duration_us: int | None = None
    severity: float = 1.0
    behavior: str = "step"
    seed: int = 0
    cylinder: int = 1


@dataclass(frozen=True)
class SimulationConfig:
    """Canonical immutable mission input."""

    profile: MissionProfile
    seed: int
    duration_us: int
    faults: tuple[FaultSpec, ...] = ()
    schema_version: str = "1.0.0"
    engine_version: str = "1.0.0"

    def canonical(self) -> bytes:
        """Return stable JSON used for identity and reproducibility."""
        payload = {
            "duration_us": self.duration_us,
            "engine_version": self.engine_version,
            "faults": [fault.__dict__ for fault in self.faults],
            "profile": self.profile.value,
            "schema_version": self.schema_version,
            "seed": self.seed,
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()

    @property
    def mission_id(self) -> UUID:
        """Derive deterministic UUIDv5 from every versioned simulation input."""
        return uuid5(NAMESPACE, self.canonical().decode())


class SimulationClock:
    """Mission-relative uint64 microsecond clock without wall time."""

    def __init__(self, duration_us: int, step_us: int = 50_000) -> None:
        """Initialize the component with validated dependencies."""
        self.duration_us, self.step_us = duration_us, step_us

    def __iter__(self) -> Iterator[int]:
        """Yield every physics tick."""
        return iter(range(0, self.duration_us, self.step_us))


def load_simulation_config(
    path: Path,
    profile: MissionProfile,
    seed: int,
    duration_us: int | None = None,
    faults: tuple[FaultSpec, ...] = (),
) -> SimulationConfig:
    """Load a versioned profile file and select one validated profile."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text())
    if profile.value not in raw["profiles"]:
        raise ValueError("unknown profile")
    return SimulationConfig(
        profile,
        seed,
        duration_us or int(raw["default_duration_us"]),
        faults,
        str(raw["schema_version"]),
    )


def _commands(profile: MissionProfile, fraction: float) -> tuple[float, float, float]:
    if profile is MissionProfile.HIGH_ALTITUDE:
        altitude = 4500.0 * min(
            fraction / 0.35, 1.0, (1.0 - fraction) / 0.2 if fraction > 0.8 else 1.0
        )
        return 0.72, 0.78, altitude
    if profile is MissionProfile.HOT_WEATHER:
        return 0.68, 0.75, 500.0
    if profile is MissionProfile.RAPID_THROTTLE:
        return 0.3 + 0.6 * abs(((fraction * 12) % 2) - 1), 0.82, 1000.0
    return 0.62 + 0.04 * np.sin(fraction * np.pi * 4), 0.68, 1200.0


def _fault_level(fault: FaultSpec, time_us: int) -> float:
    elapsed = time_us - fault.onset_us
    if elapsed < 0 or (fault.duration_us is not None and elapsed >= fault.duration_us):
        return 0.0
    if fault.behavior == "ramp":
        return fault.severity * min(1.0, elapsed / max(1, fault.duration_us or 10_000_000))
    if fault.behavior == "intermittent":
        return fault.severity if ((elapsed // 500_000 + fault.seed) % 3) != 0 else 0.0
    return fault.severity


class MissionRunner:
    """Compose profiles, models, faults, seeded noise, CAN and isolated truth."""

    def __init__(self, catalog: Catalog, config: SimulationConfig, load_mode: bool = False) -> None:
        """Initialize the component with validated dependencies."""
        self.catalog, self.config, self.load_mode = catalog, config, load_mode
        self.registry = MissionRegistry()
        self.registry.register(config.mission_id)

    def run(self) -> tuple[tuple[RawCanFrame, ...], bytes]:
        """Return byte-stable frames and separate canonical NDJSON truth."""
        rng = np.random.default_rng(self.config.seed)
        frames: list[RawCanFrame] = []
        truth: list[bytes] = []
        sequence = 0
        multiplier = 5 if self.load_mode else 1
        state_rpm, oil_temp, battery = 800.0, 330.0, 12.6
        for tick, time_us in enumerate(SimulationClock(self.config.duration_us)):
            fraction = time_us / self.config.duration_us
            throttle, load, altitude = _commands(self.config.profile, fraction)
            ambient_temp = (
                313.15
                if self.config.profile is MissionProfile.HOT_WEATHER
                else 288.15 - 0.0065 * altitude
            )
            pressure = 101325.0 * max(0.1, (1 - 2.25577e-5 * altitude) ** 5.25588)
            density_ratio = (pressure / 101325.0) * (288.15 / ambient_temp)
            target_rpm = 650 + 2300 * throttle * density_ratio
            state_rpm += (target_rpm - state_rpm) * 0.18
            levels = {fault.family: _fault_level(fault, time_us) for fault in self.config.faults}
            misfire = levels.get("misfire", 0)
            injector = levels.get("injector_abnormality", 0)
            cooling = levels.get("cooling_degradation", 0)
            lubrication = levels.get("lubrication_issue", 0)
            instability = levels.get("combustion_instability", 0)
            abnormal_vib = levels.get("abnormal_vibration", 0)
            state_rpm -= 80 * misfire + rng.normal(0, 1.2 + 8 * instability)
            oil_temp += (345 + 35 * load + 35 * lubrication - oil_temp) * 0.015
            egt = np.array([780 + 310 * load] * 4) + rng.normal(0, 1.0 + 15 * instability, 4)
            cht = np.array([390 + 85 * load + 90 * cooling] * 4) + rng.normal(0, 0.4, 4)
            for fault in self.config.faults:
                level = _fault_level(fault, time_us)
                index = max(0, min(3, fault.cylinder - 1))
                if fault.family == "misfire":
                    egt[index] -= 220 * level
                if fault.family == "injector_abnormality":
                    egt[index] += (-120 if fault.submode == "restriction" else 90) * level
                if fault.family == "sensor_failure" and fault.submode == "drift":
                    cht[index] += 80 * level
                if fault.family == "sensor_failure" and fault.submode == "dropout":
                    cht[index] = 0
            fuel = max(0.0, 0.002 + state_rpm * load * 4.5e-6 * (1 + 0.25 * injector))
            oil_pressure = max(0.0, 120000 + state_rpm * 135 - 250000 * lubrication)
            vibration = (
                1.0
                + 4 * load
                + 14 * misfire
                + 9 * lubrication
                + 12 * instability
                + 25 * abnormal_vib
            )
            battery += (14.2 - battery) * 0.05
            values = {
                "core": (state_rpm, throttle, load),
                "cylinder_thermal": tuple(x for pair in zip(cht, egt, strict=True) for x in pair),
                "oil_fuel": (oil_pressure, oil_temp, fuel),
                "vibration": (
                    vibration,
                    vibration * 0.55,
                    vibration * 0.28,
                    vibration * (0.2 + instability),
                    vibration * (0.1 + abnormal_vib),
                ),
                "injection": tuple(
                    x for _ in range(4) for x in (0.18 + 0.04 * injector, 0.003 + fuel * 0.05)
                ),
                "electrical": (battery, 18 + 15 * load, 14.2),
                "environment": (altitude, ambient_temp, pressure),
            }
            for group in self.catalog.groups:
                rate = group.rate_hz * multiplier
                count = ((tick + 1) * rate) // 20 - (tick * rate) // 20
                for sub in range(count):
                    stamp = time_us + sub * 50_000 // max(1, count)
                    frames.append(
                        encode(
                            self.catalog,
                            self.registry,
                            self.config.mission_id,
                            stamp,
                            sequence,
                            group.name,
                            values[group.name],
                        )
                    )
                    sequence = (sequence + 1) % (1 << 32)
            truth.append(
                json.dumps(
                    {
                        "faults": levels,
                        "mission_id": str(self.config.mission_id),
                        "mission_time_us": time_us,
                        "profile": self.config.profile.value,
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode()
                + b"\n"
            )
        return tuple(frames), b"".join(truth)


def digest(data: bytes) -> str:
    """Return fixture SHA-256."""
    return hashlib.sha256(data).hexdigest()
