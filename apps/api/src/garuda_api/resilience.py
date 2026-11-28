"""Persistence circuit/spool adapter and non-lossy stream publisher boundary."""
# ruff: noqa: D102, D107

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from garuda_can_gateway import DecodedFrame
from garuda_contracts.health import HealthSnapshot
from garuda_contracts.telemetry import QuarantineRecord, TelemetrySample
from garuda_contracts.twin import TwinSnapshot

from garuda_api.persistence.spool import SQLiteSpool


class InputPausedError(RuntimeError):
    """Raised when spool capacity requires backpressure instead of data loss."""


@dataclass
class PersistenceRecoveryState:
    """Auditable database circuit and reconciliation state."""

    database_available: bool = True
    circuit_open: bool = False
    spooled_batches: int = 0
    drained_batches: int = 0
    failed_writes: int = 0
    last_error: str | None = None


Writer = Callable[[str, bytes], Awaitable[None]]


class ResilientPersistence:
    """Wrap pipeline writes with ordered checksummed SQLite fallback."""

    def __init__(self, writer: Writer, spool: SQLiteSpool) -> None:
        self.writer, self.spool = writer, spool
        self.state = PersistenceRecoveryState(circuit_open=bool(spool.pending_count))
        self._lock = asyncio.Lock()
        self._space = asyncio.Event()
        self._writers = asyncio.Lock()
        self.input_paused = False

    async def submit(self, key: str, payload: bytes) -> None:
        """Retain a capacity-blocked write until recovery makes room."""
        async with self._writers:
            while True:
                async with self._lock:
                    try:
                        await self._store(key, payload)
                        return
                    except InputPausedError:
                        self.input_paused = True
                        self._space.clear()
                try:
                    await self._space.wait()
                finally:
                    self.input_paused = False

    async def persist_frame(self, frame: DecodedFrame, samples: list[TelemetrySample]) -> None:
        await self._write(
            f"frame:{frame.mission_id}:{frame.mission_time_us}:{frame.sequence}:{frame.raw.can_id}",
            {"kind": "frame", "frame": _frame(frame), "samples": _models(samples)},
        )

    async def persist_quarantine(self, record: QuarantineRecord) -> None:
        identity = record.sequence if record.sequence is not None else record.raw_hex
        await self._write(
            f"quarantine:{record.mission_id}:{identity}:{record.reason}",
            {"kind": "quarantine", "record": record.model_dump(mode="json")},
        )

    async def persist_snapshots(self, twin: TwinSnapshot, health: HealthSnapshot) -> None:
        await self._write(
            f"snapshot:{twin.mission_id}:{twin.mission_time_us}:{twin.metadata.sequence}",
            {
                "kind": "snapshots",
                "twin": twin.model_dump(mode="json"),
                "health": health.model_dump(mode="json"),
            },
        )

    async def _write(self, key: str, value: dict[str, Any]) -> None:
        payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        await self._store(key, payload)

    async def _store(self, key: str, payload: bytes) -> None:
        if not self.state.circuit_open:
            try:
                await self.writer(key, payload)
                self.state.database_available = True
                return
            except Exception as exc:
                self.state.database_available = False
                self.state.circuit_open = True
                self.state.failed_writes += 1
                self.state.last_error = f"{type(exc).__name__}: {exc}"
        appended = self.spool.append(key, payload)
        if appended:
            self.state.spooled_batches += 1
            return
        # Existing idempotency key is safe; otherwise cap means explicit input pause.
        if self.spool.contains(key):
            return
        raise InputPausedError("SQLite spool full; mission/replay input paused, no data dropped")

    async def recover(self, limit: int = 100) -> int:
        """Probe and drain in source order, deleting only acknowledged writes."""
        async with self._lock:
            drained = await self._drain(limit)
            if drained or not self.state.circuit_open:
                self._space.set()
            return drained

    async def _drain(self, limit: int) -> int:
        drained = 0
        for key, payload in self.spool.pending(limit):
            try:
                await self.writer(key, payload)
            except Exception as exc:
                self.state.database_available = False
                self.state.circuit_open = True
                self.state.last_error = f"{type(exc).__name__}: {exc}"
                break
            self.spool.delete(key)
            drained += 1
        self.state.drained_batches += drained
        if self.spool.pending_count == 0:
            self.state.database_available = True
            self.state.circuit_open = False
            self.state.last_error = None
        return drained


@dataclass
class PublisherAudit:
    """Stream failure counters; persisted pipeline execution remains successful."""

    published: int = 0
    failed: int = 0
    backlog: int = 0
    last_error: str | None = None


class ResilientPublisher:
    """Catch publisher failures and journal/audit retryable typed updates."""

    def __init__(
        self,
        publish: Callable[[TwinSnapshot, HealthSnapshot], Awaitable[None]],
        backlog: Callable[[TwinSnapshot, HealthSnapshot], None] | None = None,
    ) -> None:
        self._publish, self._backlog = publish, backlog
        self.audit = PublisherAudit()

    async def publish(self, twin: TwinSnapshot, health: HealthSnapshot) -> None:
        try:
            await self._publish(twin, health)
            self.audit.published += 1
        except Exception as exc:
            self.audit.failed += 1
            self.audit.backlog += 1
            self.audit.last_error = f"{type(exc).__name__}: {exc}"
            if self._backlog is not None:
                self._backlog(twin, health)


def _models(items: list[TelemetrySample]) -> list[dict[str, Any]]:
    return [item.model_dump(mode="json") for item in items]


def _frame(frame: DecodedFrame) -> dict[str, Any]:
    return {
        "mission_id": str(frame.mission_id),
        "mission_time_us": frame.mission_time_us,
        "sequence": frame.sequence,
        "can_id": frame.raw.can_id,
        "raw_hex": frame.raw.data.hex(),
    }
