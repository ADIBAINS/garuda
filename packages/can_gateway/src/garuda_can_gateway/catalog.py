"""Authoritative versioned CAN channel catalog loader."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class Channel:
    """One canonical SI channel encoding."""

    name: str
    unit: str
    scale: float
    minimum: float
    maximum: float


@dataclass(frozen=True)
class Group:
    """One CAN-FD payload group and schedule entry."""

    name: str
    can_id: int
    rate_hz: int
    channels: tuple[Channel, ...]


@dataclass(frozen=True)
class Catalog:
    """Validated immutable CAN catalog."""

    version: str
    groups: tuple[Group, ...]
    nominal_fps: int
    load_fps: int
    reorder_window_us: int

    def by_can_id(self, can_id: int) -> Group:
        """Resolve a group by stable extended CAN identifier."""
        return next(group for group in self.groups if group.can_id == can_id)

    def by_name(self, name: str) -> Group:
        """Resolve a group by stable name."""
        return next(group for group in self.groups if group.name == name)


def load_catalog(path: Path) -> Catalog:
    """Load and cross-validate the sole catalog YAML."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text())
    channels = {
        name: Channel(
            name,
            str(item["unit"]),
            float(item["scale"]),
            float(item["minimum"]),
            float(item["maximum"]),
        )
        for name, item in raw["channels"].items()
    }
    groups = tuple(
        Group(
            str(item["name"]),
            int(item["can_id"]),
            int(item["rate_hz"]),
            tuple(channels[name] for name in item["channels"]),
        )
        for item in raw["groups"]
    )
    if len({group.can_id for group in groups}) != len(groups) or any(
        group.can_id > 0x1FFFFFFF for group in groups
    ):
        raise ValueError("CAN IDs must be unique extended identifiers")
    nominal = sum(group.rate_hz for group in groups)
    if (
        nominal != int(raw["nominal_frames_per_second"])
        or nominal != 200
        or int(raw["load_frames_per_second"]) != 1000
    ):
        raise ValueError("catalog schedules must be exactly 200/1000 fps")
    protocol = raw["protocol"]
    return Catalog(
        str(raw["schema_version"]),
        groups,
        nominal,
        int(raw["load_frames_per_second"]),
        int(protocol["reorder_window_us"]),
    )


def default_catalog() -> Catalog:
    """Load the repository canonical catalog."""
    return load_catalog(Path(__file__).parents[4] / "config/can/prototype-v1.yaml")
