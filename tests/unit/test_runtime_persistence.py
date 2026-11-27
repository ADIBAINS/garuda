"""Restart and durable-stream invariants for the runtime persistence boundary."""

from datetime import UTC, datetime
from uuid import uuid4

from garuda_api.persistence import DatabaseRuntimeStore
from garuda_api.stream import StreamJournal
from garuda_contracts.stream import ResyncRequired, StreamEnvelope


def test_persisted_stream_sequence_is_restored_before_new_messages() -> None:
    """A reconnect after API restart continues from the persisted sequence."""
    journal = StreamJournal(capacity=3)
    journal.restore(
        StreamEnvelope(
            stream_sequence=42,
            emitted_at=datetime.now(UTC),
            mission_id=uuid4(),
            payload=ResyncRequired(oldest_available_sequence=42),
        )
    )

    next_envelope = journal.append(ResyncRequired(oldest_available_sequence=42))

    assert next_envelope.stream_sequence == 43
    assert [item.stream_sequence for item in journal.since(41)] == [42, 43]


def test_database_ids_are_stable_for_retry_safe_writes() -> None:
    """Deterministic BIGINT identities make queued frame writes retry-safe."""
    first = DatabaseRuntimeStore._stable_id("frame:mission:1:100")
    second = DatabaseRuntimeStore._stable_id("frame:mission:1:100")

    assert first == second
    assert first > 0
