"""Integration smoke for live synthetic runtime production."""

from __future__ import annotations

import asyncio

import httpx2
import pytest
from fastapi import FastAPI


@pytest.mark.asyncio
async def test_mission_start_produces_pipeline_outputs(portable_app: FastAPI) -> None:
    """Starting a mission writes telemetry, twin, health and accounting state."""
    transport = httpx2.ASGITransport(app=portable_app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        started = await client.post(
            "/api/v1/missions/control",
            json={
                "action": "start",
                "config": {
                    "profile": "endurance",
                    "seed": 7,
                    "duration_us": 10_000_000,
                    "engine_config_version": "baseline-v1",
                    "fault_schedule_version": "library-v1:Misfire",
                },
            },
        )
        assert started.status_code == 200
        mission_id = started.json()["status"]["mission_id"]
        for _ in range(200):
            status = await client.get(f"/api/v1/missions/{mission_id}/status")
            assert status.status_code == 200
            if status.json()["state"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.02)
        assert status.json()["state"] == "completed"
        assert (await client.get(f"/api/v1/health/current?mission_id={mission_id}")).json()["items"]
        assert (await client.get(f"/api/v1/twin/current?mission_id={mission_id}")).json()["items"]
        counters = (await client.get("/api/v1/system/status")).json()["counters"]
        assert counters["produced"] > 0
        assert counters["received"] > 0
        assert counters["persisted"] > 0
