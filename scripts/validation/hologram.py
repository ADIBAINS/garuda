"""Capture public dashboard payloads using the actual mission API and model."""

# ruff: noqa: D103

import argparse
import asyncio
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx2
import yaml
from garuda_api.main import create_app
from garuda_api.settings import get_settings

PROFILES = ("endurance", "high_altitude", "hot_weather", "rapid_throttle")
FAULTS = (
    "",
    "Misfire",
    "Injector abnormality",
    "Cooling degradation",
    "Lubrication issue",
    "Sensor drift / failure",
    "Combustion instability",
    "Abnormal vibration",
)


async def capture(profile: str, fault: str, duration_us: int) -> dict[str, Any]:
    os.environ["GARUDA_DATABASE_URL"] = ""
    get_settings.cache_clear()
    app = create_app()
    async with app.router.lifespan_context(app):
        if app.state.analytics.model is None:
            raise RuntimeError("Model artifacts must load for fixture generation")
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app), base_url="http://testserver/api/v1/"
        ) as client:
            config = {
                "profile": profile,
                "seed": 42,
                "duration_us": duration_us,
                "engine_config_version": "baseline-v1",
                "fault_schedule_version": "library-v1" + (f":{fault}" if fault else ""),
            }
            response = await client.post(
                "missions/control", json={"action": "start", "config": config}
            )
            response.raise_for_status()
            mission_id = UUID(response.json()["status"]["mission_id"])
            runtime = app.state.runtime
            await runtime.mission_workers[mission_id]
            status_response = await client.get(f"missions/{mission_id}/status")
            if status_response.json()["state"] != "completed":
                raise RuntimeError(f"{profile}/{fault} did not complete: {runtime.audit[-5:]}")
            record = {"config": config}
            for path, field in (
                ("twin/current", "twin"),
                ("health/current", "health"),
                ("analytics/events", "events"),
            ):
                response = await client.get(path, params={"mission_id": str(mission_id)})
                response.raise_for_status()
                items = response.json()["items"]
                for item in items:
                    item["metadata"]["source_timestamp"] = item["metadata"]["ingest_timestamp"] = (
                        "2000-01-01T00:00:00Z"
                    )
                record[field] = items[-1] if field != "events" else items
            print(f"Captured {profile} / {fault or 'none'}", flush=True)
            return record


def run_case(pair: tuple[str, str, int]) -> dict[str, Any]:
    return asyncio.run(capture(*pair))


def check_catalog() -> None:
    source = Path("apps/dashboard/src/hologram/catalog.ts").read_text()
    for key, path in (
        ("channelCatalog", "config/can/prototype-v1.yaml"),
        ("syntheticLimits", "config/limits/synthetic-v1.yaml"),
    ):
        actual = json.loads(source.split(f"export const {key} = ", 1)[1].split(" as const;", 1)[0])
        if actual != yaml.safe_load(Path(path).read_text())["channels"]:
            raise ValueError(f"{key} differs from {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--duration-seconds", type=int, default=180, choices=(20, 180))
    parser.add_argument("--check-catalog", action="store_true")
    parser.add_argument(
        "--output", type=Path, default=Path("apps/dashboard/src/hologram/fixtures.json")
    )
    args = parser.parse_args()
    check_catalog()
    if args.check_catalog:
        return
    pairs = [
        (profile, fault, args.duration_seconds * 1_000_000)
        for profile in PROFILES
        for fault in FAULTS
    ]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(run_case, pairs))
    args.output.write_text(json.dumps(results, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
