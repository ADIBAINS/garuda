"""Ordered checksummed SQLite WAL outage spool."""

from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SpoolState:
    """Resource state controlling mission generation."""

    bytes_used: int
    warning: bool
    paused: bool


class SQLiteSpool:
    """Durable ordered idempotent write-batch spool."""

    def __init__(self, path: Path, cap_bytes: int = 2 * 1024**3) -> None:
        """Initialize the component with validated dependencies."""
        self.path, self.cap_bytes = path, cap_bytes
        self.connection = sqlite3.connect(path)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS batches (ordinal INTEGER PRIMARY KEY AUTOINCREMENT, idempotency_key TEXT UNIQUE NOT NULL, checksum TEXT NOT NULL, payload BLOB NOT NULL)"
        )
        self.connection.commit()

    @property
    def state(self) -> SpoolState:
        """Report warning at 80 percent and pause at full capacity."""
        used = sum(p.stat().st_size for p in self.path.parent.glob(self.path.name + "*"))
        return SpoolState(used, used >= self.cap_bytes * 0.8, used >= self.cap_bytes)

    def append(self, key: str, payload: bytes) -> bool:
        """Append once after checking capacity; never evict or drop."""
        if self.state.paused or self.state.bytes_used + len(payload) > self.cap_bytes:
            return False
        checksum = hashlib.sha256(payload).hexdigest()
        cursor = self.connection.execute(
            "INSERT OR IGNORE INTO batches(idempotency_key,checksum,payload) VALUES (?,?,?)",
            (key, checksum, payload),
        )
        self.connection.commit()
        return cursor.rowcount == 1

    @property
    def pending_count(self) -> int:
        """Return the exact durable backlog size."""
        row = self.connection.execute("SELECT COUNT(*) FROM batches").fetchone()
        return int(row[0])

    def contains(self, key: str) -> bool:
        """Return whether an idempotent batch already exists."""
        row = self.connection.execute(
            "SELECT 1 FROM batches WHERE idempotency_key=?", (key,)
        ).fetchone()
        return row is not None

    def pending(self, limit: int = 100) -> list[tuple[str, bytes]]:
        """Read verified batches in immutable source order."""
        result: list[tuple[str, bytes]] = []
        rows = self.connection.execute(
            "SELECT idempotency_key,checksum,payload FROM batches ORDER BY ordinal LIMIT ?",
            (limit,),
        ).fetchall()
        for key, checksum, payload in rows:
            if hashlib.sha256(payload).hexdigest() != checksum:
                raise ValueError("spool checksum mismatch")
            result.append((str(key), bytes(payload)))
        return result

    def delete(self, key: str) -> None:
        """Acknowledge one successfully persisted idempotency key."""
        self.connection.execute("DELETE FROM batches WHERE idempotency_key=?", (key,))
        self.connection.commit()

    def drain(self, consumer: Callable[[str, bytes], bool], limit: int = 100) -> int:
        """Drain strictly in ordinal order, stopping safely on first failure."""
        drained = 0
        for key, payload in self.pending(limit):
            if not consumer(key, payload):
                break
            self.delete(key)
            drained += 1
        return drained
