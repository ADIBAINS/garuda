"""Bounded monotonic WebSocket stream journal."""
# ruff: noqa: D107

from collections import deque
from datetime import UTC, datetime
from uuid import UUID

from garuda_contracts.stream import ResyncRequired, StreamEnvelope, StreamPayload


class StreamJournal:
    """Assign monotonic sequence numbers and provide bounded reconnect backfill."""

    def __init__(self, capacity: int = 1000) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self._items: deque[StreamEnvelope] = deque(maxlen=capacity)
        self._sequence = 0

    def append(self, payload: StreamPayload, mission_id: UUID | None = None) -> StreamEnvelope:
        """Append and return a canonical envelope."""
        self._sequence += 1
        envelope = StreamEnvelope(
            stream_sequence=self._sequence,
            emitted_at=datetime.now(UTC),
            mission_id=mission_id,
            payload=payload,
        )
        self._items.append(envelope)
        return envelope

    def restore(self, envelope: StreamEnvelope) -> None:
        """Restore a persisted envelope while preserving its sequence number."""
        self._sequence = max(self._sequence, envelope.stream_sequence)
        self._items.append(envelope)

    def since(self, last_sequence: int) -> list[StreamEnvelope]:
        """Backfill after last_sequence or return a canonical resync instruction."""
        if not self._items:
            return []
        oldest = self._items[0].stream_sequence
        if last_sequence < oldest - 1:
            return [
                StreamEnvelope(
                    stream_sequence=self._sequence,
                    emitted_at=datetime.now(UTC),
                    payload=ResyncRequired(oldest_available_sequence=oldest),
                )
            ]
        return [item for item in self._items if item.stream_sequence > last_sequence]
