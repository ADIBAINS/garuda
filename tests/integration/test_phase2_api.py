"""Portable typed API and WebSocket journal tests."""
# ruff: noqa: D103

from uuid import uuid4

import httpx2
import pytest
from fastapi import FastAPI
from garuda_api.stream import StreamJournal
from garuda_contracts.stream import ResyncRequired


@pytest.mark.asyncio
async def test_bounded_typed_routes_without_postgres_or_can(portable_app: FastAPI) -> None:
    transport = httpx2.ASGITransport(app=portable_app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        mission = str(uuid4())
        response = await client.get("/api/v1/missions")
        assert response.json() == {"items": [], "total": 0}
        response = await client.get(
            f"/api/v1/telemetry/history?mission_id={mission}&channel=rpm&max_points=2"
        )
        assert response.status_code == 200
        response = await client.get(
            f"/api/v1/telemetry/history?mission_id={mission}&channel=rpm&start_us=10&end_us=0"
        )
        assert response.status_code == 422
        response = await client.get(f"/api/v1/events?mission_id={mission}")
        assert response.json()["items"] == []
        response = await client.get("/api/v1/metadata")
        assert response.json()["analytics_active"] is False
        response = await client.get("/api/v1/system/status")
        assert "counters" in response.json()
        response = await client.post(
            "/api/v1/missions/control",
            json={
                "action": "start",
                "config": {
                    "profile": "endurance",
                    "seed": 42,
                    "duration_us": 1_800_000_000,
                    "engine_config_version": "baseline-v1",
                    "fault_schedule_version": "library-v1",
                },
            },
        )
        assert response.status_code == 200
        response = await client.get("/api/v1/missions")
        assert response.json()["total"] == 1
        response = await client.post("/api/v1/missions/control", json={"action": "stop"})
        assert response.json()["status"]["state"] == "stopped"


def test_stream_journal_backfill_and_resync() -> None:
    journal = StreamJournal(capacity=2)
    journal.append(ResyncRequired(oldest_available_sequence=0))
    second = journal.append(ResyncRequired(oldest_available_sequence=0))
    third = journal.append(ResyncRequired(oldest_available_sequence=0))
    assert [x.stream_sequence for x in journal.since(second.stream_sequence)] == [
        third.stream_sequence
    ]
    resync = journal.since(0)
    assert len(resync) == 1 and resync[0].payload.type == "resync_required"
