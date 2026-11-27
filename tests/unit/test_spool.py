"""Outage spool tests."""

from pathlib import Path

import pytest
from garuda_api.persistence import SQLiteSpool


def test_spool_idempotency_order_checksum_and_drain(tmp_path: Path) -> None:
    """Verify the named Phase 1 behavior."""
    spool = SQLiteSpool(tmp_path / "spool.db", 1_000_000)
    assert spool.append("a", b"one")
    assert not spool.append("a", b"one")
    assert spool.append("b", b"two")
    seen = []
    assert spool.drain(lambda key, payload: not seen.append((key, payload))) == 2
    assert seen == [("a", b"one"), ("b", b"two")]
    assert spool.append("c", b"bad")
    spool.connection.execute(
        "UPDATE batches SET payload=? WHERE idempotency_key='c'", (b"changed",)
    )
    spool.connection.commit()
    with pytest.raises(ValueError, match="checksum"):
        spool.drain(lambda _key, _payload: True)


def test_spool_cap_pause(tmp_path: Path) -> None:
    """Verify the named Phase 1 behavior."""
    spool = SQLiteSpool(tmp_path / "small.db", 1)
    assert spool.state.paused
    assert not spool.append("a", b"x")


def test_migration_contains_hypertable_and_isolated_truth() -> None:
    """Verify the named Phase 1 behavior."""
    sql = Path("infra/db/migrations/versions/0002_phase1_telemetry.py").read_text()
    assert "create_hypertable" in sql and "simulation_truth" in sql and "UniqueConstraint" in sql
