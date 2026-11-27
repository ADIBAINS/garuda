"""Deterministic CAN-FD wire codec and mission registry."""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from garuda_contracts.common import Quality, RecordMetadata, SourceKind, Unit
from garuda_contracts.telemetry import TelemetrySample

from .catalog import Catalog, Group

_HEADER = struct.Struct(">BBIQIBB")
_UINT32 = 1 << 32


class FrameError(ValueError):
    """A machine-classifiable malformed frame error."""


@dataclass(frozen=True)
class RawCanFrame:
    """Transport-neutral raw CAN frame preserving FD and identifier flags."""

    can_id: int
    data: bytes
    is_extended_id: bool = True
    is_fd: bool = True


@dataclass(frozen=True)
class DecodedFrame:
    """Validated frame envelope and canonical values."""

    mission_id: UUID
    mission_key: int
    mission_time_us: int
    sequence: int
    group: Group
    quality: Quality
    values: tuple[float, ...]
    raw: RawCanFrame


class MissionRegistry:
    """Resolve deterministic 32-bit wire keys to registered mission UUIDs."""

    def __init__(self) -> None:
        """Initialize the component with validated dependencies."""
        self._missions: dict[int, UUID] = {}

    @staticmethod
    def key(mission_id: UUID) -> int:
        """Derive the key as the first 32 bits of SHA-256(UUID bytes)."""
        import hashlib

        return int.from_bytes(hashlib.sha256(mission_id.bytes).digest()[:4], "big")

    def register(self, mission_id: UUID) -> int:
        """Register a mission, rejecting the astronomically rare key collision."""
        key = self.key(mission_id)
        existing = self._missions.get(key)
        if existing is not None and existing != mission_id:
            raise ValueError("mission key collision")
        self._missions[key] = mission_id
        return key

    def resolve(self, key: int) -> UUID:
        """Resolve a key or require quarantine by raising FrameError."""
        try:
            return self._missions[key]
        except KeyError as exc:
            raise FrameError("unknown_mission_key") from exc


def sequence_after(left: int, right: int) -> bool:
    """Return whether uint32 left follows right under RFC1982 half-range ordering."""
    distance = (left - right) % _UINT32
    return 0 < distance < (_UINT32 // 2)


def encode(
    catalog: Catalog,
    registry: MissionRegistry,
    mission_id: UUID,
    mission_time_us: int,
    sequence: int,
    group_name: str,
    values: tuple[float, ...],
    quality: Quality = Quality.GOOD,
) -> RawCanFrame:
    """Encode one validated group into a compact big-endian CAN-FD frame."""
    group = catalog.by_name(group_name)
    if (
        len(values) != len(group.channels)
        or not 0 <= sequence < _UINT32
        or not 0 <= mission_time_us < 1 << 64
    ):
        raise FrameError("invalid_envelope")
    encoded: list[int] = []
    for channel, value in zip(group.channels, values, strict=True):
        if not channel.minimum <= value <= channel.maximum:
            raise FrameError("value_out_of_range")
        encoded.append(round(value / channel.scale))
    quality_code = list(Quality).index(quality)
    body = _HEADER.pack(
        1,
        quality_code,
        registry.key(mission_id),
        mission_time_us,
        sequence,
        catalog.groups.index(group),
        len(values),
    ) + struct.pack(f">{len(encoded)}i", *encoded)
    return RawCanFrame(group.can_id, body + struct.pack(">I", zlib.crc32(body)))


def decode(catalog: Catalog, registry: MissionRegistry, raw: RawCanFrame) -> DecodedFrame:
    """Validate flags, ID, DLC, CRC, envelope, channel scales, and mission key."""
    if not raw.is_fd or not raw.is_extended_id:
        raise FrameError("can_flags")
    if len(raw.data) < _HEADER.size + 4 or len(raw.data) > 64:
        raise FrameError("invalid_dlc")
    body, crc_bytes = raw.data[:-4], raw.data[-4:]
    if zlib.crc32(body) != struct.unpack(">I", crc_bytes)[0]:
        raise FrameError("crc")
    version, quality_code, key, timestamp, sequence, group_index, count = _HEADER.unpack(
        body[: _HEADER.size]
    )
    if version != 1:
        raise FrameError("protocol_version")
    try:
        group = catalog.groups[group_index]
        quality = list(Quality)[quality_code]
    except IndexError as exc:
        raise FrameError("envelope_enum") from exc
    if (
        group.can_id != raw.can_id
        or count != len(group.channels)
        or len(body) != _HEADER.size + count * 4
    ):
        raise FrameError("catalog_mismatch")
    packed = struct.unpack(f">{count}i", body[_HEADER.size :])
    values = tuple(
        item * channel.scale for item, channel in zip(packed, group.channels, strict=True)
    )
    if any(
        not channel.minimum <= value <= channel.maximum
        for channel, value in zip(group.channels, values, strict=True)
    ):
        raise FrameError("decoded_range")
    return DecodedFrame(
        registry.resolve(key), key, timestamp, sequence, group, quality, values, raw
    )


def telemetry(
    frame: DecodedFrame,
    ingest_timestamp: datetime | None = None,
    provenance: SourceKind = SourceKind.LIVE_CAN,
) -> list[TelemetrySample]:
    """Create samples preserving source time while marking boundary provenance."""
    ingest = ingest_timestamp or datetime.now(UTC)
    source = datetime(2000, 1, 1, tzinfo=UTC) + timedelta(microseconds=frame.mission_time_us)
    return [
        TelemetrySample(
            mission_id=frame.mission_id,
            mission_time_us=frame.mission_time_us,
            can_id=frame.raw.can_id,
            channel=channel.name,
            value=value,
            unit=Unit(channel.unit),
            quality=frame.quality,
            metadata=RecordMetadata(
                schema_version="1.0.0",
                source_timestamp=source,
                ingest_timestamp=ingest,
                sequence=frame.sequence,
                config_version="1.0.0",
                source=provenance,
            ),
        )
        for channel, value in zip(frame.group.channels, frame.values, strict=True)
    ]
