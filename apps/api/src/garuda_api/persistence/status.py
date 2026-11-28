"""Read persistence health from the same circuit used for durable writes."""

from typing import Any

from garuda_contracts.system import CircuitState, PersistenceStatus


def current_status(state: Any) -> PersistenceStatus:
    """Describe the live store, including capacity-blocked input."""
    store = state.runtime.store
    if store is None:
        return PersistenceStatus(
            database_available=False, circuit=CircuitState.OPEN, reconciled=False
        )
    queue = store.queue
    disk = queue.spool.state
    circuit = queue.state
    backlog = queue.spool.pending_count
    return PersistenceStatus(
        database_available=circuit.database_available,
        circuit=CircuitState.OPEN if circuit.circuit_open else CircuitState.CLOSED,
        spool_bytes=disk.bytes_used,
        spool_cap_bytes=queue.spool.cap_bytes,
        spool_warning=disk.warning,
        input_paused=queue.input_paused,
        backlog_batches=backlog,
        spooled_batches=circuit.spooled_batches,
        drained_batches=circuit.drained_batches,
        failed_writes=circuit.failed_writes,
        reconciled=not backlog and not circuit.circuit_open and not queue.input_paused,
        last_error=circuit.last_error,
    )
