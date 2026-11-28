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


@pytest.mark.asyncio
async def test_replay_preserves_source_and_remains_controllable(portable_app: FastAPI) -> None:
    """Replay one 600-frame recording twice through the operator routes."""
    from uuid import UUID

    runtime = portable_app.state.runtime
    api = "/api/v1"
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=portable_app), base_url="http://testserver"
    ) as client:
        result = await client.post(
            f"{api}/missions/control",
            json={
                "action": "start",
                "config": {
                    "profile": "endurance",
                    "seed": 7,
                    "duration_us": 3_000_000,
                    "engine_config_version": "baseline-v1",
                    "fault_schedule_version": "library-v1",
                },
            },
        )
        mission = UUID(result.json()["status"]["mission_id"])
        await asyncio.wait_for(runtime.mission_workers[mission], 15)
        original = tuple(runtime.raw_frames[mission])
        assert len(original) == 600
        for i in range(2):
            result = await client.post(
                f"{api}/replays", json={"mission_id": str(mission), "speed": 10}
            )
            replay_id = UUID(result.json()["replay_id"])
            url = f"{api}/replays/{replay_id}"
            task = runtime.replay_tasks[replay_id]
            if i == 0:
                await asyncio.sleep(0.03)
                paused = (await client.post(url + "/control", json={"action": "pause"})).json()
                await asyncio.sleep(0.05)
                assert (await client.get(url)).json() == paused
                assert (
                    await client.post(url + "/control", json={"action": "seek", "seek_us": 100_000})
                ).is_success
                assert (await client.post(url + "/control", json={"action": "resume"})).is_success
            await asyncio.wait_for(task, 15)
            finished = (await client.get(url)).json()
            assert (finished["state"], finished["frames_replayed"]) == ("completed", 600)
            assert tuple(runtime.raw_frames[mission]) == original
        assert (await client.get(api + "/persistence/status")).json()["database_available"] is False
