"""Portable Phase 4 typed API route tests."""
# ruff: noqa: D103

from datetime import UTC, datetime
from uuid import uuid4

import httpx2
import pytest
from fastapi import FastAPI
from garuda_contracts.common import RecordMetadata, SourceKind
from garuda_contracts.mission import Mission, MissionConfig, MissionProfile


def mission_record() -> Mission:
    mission_id = uuid4()
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return Mission(
        mission_id=mission_id,
        metadata=RecordMetadata(
            schema_version="1",
            source_timestamp=now,
            ingest_timestamp=now,
            sequence=0,
            config_version="1",
            source=SourceKind.SIMULATOR,
        ),
        config=MissionConfig(
            profile=MissionProfile.ENDURANCE,
            seed=1,
            duration_us=1_000_000,
            engine_config_version="1",
            fault_schedule_version="1",
        ),
    )


@pytest.mark.asyncio
async def test_replay_report_persistence_and_ml_routes(portable_app: FastAPI, tmp_path) -> None:
    transport = httpx2.ASGITransport(app=portable_app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        mission = mission_record()
        portable_app.state.runtime.missions[mission.mission_id] = mission
        portable_app.state.runtime.report_root = tmp_path
        invalid = await client.post(
            "/api/v1/replays", json={"mission_id": str(mission.mission_id), "speed": 3}
        )
        assert invalid.status_code == 422
        empty = await client.post(
            "/api/v1/replays", json={"mission_id": str(mission.mission_id), "speed": 10}
        )
        assert empty.status_code == 409
        from garuda_can_gateway import MissionRegistry, default_catalog, encode

        registry = MissionRegistry()
        registry.register(mission.mission_id)
        portable_app.state.runtime.raw_frames[mission.mission_id] = [
            encode(
                default_catalog(), registry, mission.mission_id, t, i, "core", (1000.0, 0.5, 0.6)
            )
            for i, t in enumerate((0, 1_000_000))
        ]
        created = await client.post(
            "/api/v1/replays", json={"mission_id": str(mission.mission_id), "speed": 10}
        )
        assert created.status_code == 201
        replay_id = created.json()["replay_id"]
        response = await client.get(f"/api/v1/replays/{replay_id}")
        assert response.status_code == 200
        response = await client.post(
            f"/api/v1/replays/{replay_id}/control",
            json={"action": "seek", "seek_us": 2_000_000},
        )
        assert response.status_code == 422
        report = await client.post(
            "/api/v1/reports",
            json={"mission_id": str(mission.mission_id), "formats": ["html"]},
        )
        assert report.status_code == 201 and report.json()["state"] == "complete"
        report_id = report.json()["report_id"]
        response = await client.get(f"/api/v1/reports/{report_id}/download/html")
        assert response.status_code == 200
        response = await client.get("/api/v1/persistence/status")
        assert response.status_code == 200
        outage = await client.post("/api/v1/analytics/model/circuit", json={"outage": True})
        assert outage.json()["rule_only"] is True
        system = (await client.get("/api/v1/system/status")).json()
        assert system["degraded"]["rul_available"] is False
