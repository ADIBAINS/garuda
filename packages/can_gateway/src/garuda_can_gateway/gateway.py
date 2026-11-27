"""Auditable validation, de-duplication, ordering, and capture adapters."""

from __future__ import annotations

import heapq
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from garuda_contracts.system import FrameCounters

from .catalog import Catalog
from .codec import DecodedFrame, FrameError, MissionRegistry, RawCanFrame, decode


@dataclass(frozen=True)
class GatewayResult:
    """Frames released for persistence plus explicit rejected evidence."""

    accepted: tuple[DecodedFrame, ...] = ()
    quarantined: tuple[tuple[str, RawCanFrame], ...] = ()


class ReorderGateway:
    """Per-mission 250 ms timestamp reorder buffer with exact accounting."""

    def __init__(self, catalog: Catalog, registry: MissionRegistry) -> None:
        """Initialize the component with validated dependencies."""
        self.catalog, self.registry = catalog, registry
        self.counters = FrameCounters()
        self._seen: set[tuple[object, int, int]] = set()
        self._heaps: dict[object, list[tuple[int, int, DecodedFrame]]] = {}
        self._maximum: dict[object, int] = {}
        self._last_sequence: dict[object, int] = {}

    def ingest(self, raw: RawCanFrame) -> GatewayResult:
        """Account for every input and either buffer, duplicate, or quarantine it."""
        self.counters.received += 1
        try:
            frame = decode(self.catalog, self.registry, raw)
        except FrameError as exc:
            self.counters.quarantined += 1
            return GatewayResult(quarantined=((str(exc), raw),))
        self.counters.valid += 1
        identity = (frame.mission_id, frame.sequence, raw.can_id)
        if identity in self._seen:
            self.counters.duplicate += 1
            return GatewayResult()
        self._seen.add(identity)
        maximum = self._maximum.get(frame.mission_id, frame.mission_time_us)
        if frame.mission_time_us + self.catalog.reorder_window_us < maximum:
            self.counters.late += 1
            return GatewayResult(quarantined=(("late", raw),))
        if frame.mission_time_us < maximum:
            self.counters.reordered += 1
        self._maximum[frame.mission_id] = max(maximum, frame.mission_time_us)
        heap = self._heaps.setdefault(frame.mission_id, [])
        heapq.heappush(heap, (frame.mission_time_us, frame.sequence, frame))
        released: list[DecodedFrame] = []
        watermark = self._maximum[frame.mission_id] - self.catalog.reorder_window_us
        while heap and heap[0][0] <= watermark:
            released.append(heapq.heappop(heap)[2])
        return GatewayResult(tuple(released))

    def flush(self) -> tuple[DecodedFrame, ...]:
        """Release all buffered frames in deterministic source order."""
        frames: list[DecodedFrame] = []
        for heap in self._heaps.values():
            while heap:
                frames.append(heapq.heappop(heap)[2])
        return tuple(sorted(frames, key=lambda item: (item.mission_time_us, item.sequence)))


class CaptureFile:
    """Canonical NDJSON-free binary capture fallback."""

    @staticmethod
    def write(path: Path, frames: Iterable[RawCanFrame]) -> None:
        """Write length-delimited deterministic records."""
        with path.open("wb") as output:
            for frame in frames:
                flags = int(frame.is_extended_id) | (int(frame.is_fd) << 1)
                output.write(
                    frame.can_id.to_bytes(4, "big") + bytes((flags, len(frame.data))) + frame.data
                )

    @staticmethod
    def read(path: Path) -> tuple[RawCanFrame, ...]:
        """Read and strictly validate length-delimited records."""
        result: list[RawCanFrame] = []
        data = path.read_bytes()
        offset = 0
        while offset < len(data):
            if offset + 6 > len(data):
                raise FrameError("truncated_capture")
            can_id = int.from_bytes(data[offset : offset + 4], "big")
            flags = data[offset + 4]
            size = data[offset + 5]
            offset += 6
            if offset + size > len(data):
                raise FrameError("truncated_capture")
            result.append(
                RawCanFrame(can_id, data[offset : offset + size], bool(flags & 1), bool(flags & 2))
            )
            offset += size
        return tuple(result)
