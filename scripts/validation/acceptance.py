"""Run offline acceptance against three disposable Compose stacks."""
# ruff: noqa: D103

import argparse
import json
import os
import socket
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from uuid import uuid4


def run(*command: str, env: dict[str, str] | None = None) -> str:
    return subprocess.check_output(command, text=True, env=env, timeout=240).strip()


def free_port() -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


def until(check: Callable[[], Any], description: str, seconds: int = 60) -> Any:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            result = check()
            if result:
                return result
        except OSError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {description}")


def verify(condition: bool, description: str) -> None:
    if not condition:
        raise RuntimeError(description)


def acceptance(evidence: Path, commit: str) -> None:
    project = "garuda-acceptance-" + uuid4().hex[:10]
    evidence.mkdir(parents=True)
    ports = [free_port() for _ in range(3)]
    verify(len(set(ports)) == 3, "Could not allocate three distinct loopback ports")
    base = f"http://127.0.0.1:{ports[2]}"
    env = os.environ | {
        "GARUDA_DB_PORT": ports[0],
        "GARUDA_API_PORT": ports[1],
        "GARUDA_WEB_PORT": ports[2],
        "GARUDA_RUNTIME_DIR": str(evidence),
        "GARUDA_SPOOL_CAP_BYTES": "524288",
        "GARUDA_ACCEPTANCE_URL": base,
        "GARUDA_ACCEPTANCE_DIR": str(evidence),
    }

    def compose(*args: str) -> str:
        return run(
            "docker",
            "compose",
            "-p",
            project,
            "-f",
            "infra/compose.yaml",
            "-f",
            "infra/compose.acceptance.yaml",
            *args,
            env=env,
        )

    def api(path: str, data: dict[str, Any] | None = None) -> Any:
        url = base + "/api/v1/" + path
        request = Request(
            url,
            data=None if data is None else json.dumps(data).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    def store_rows(mission: str) -> list[str]:
        sql = "SELECT sequence || ',' || can_id || ',' || encode(sha256(data), 'hex') "
        sql += f"FROM raw_frames WHERE mission_id = '{mission}' ORDER BY sequence, can_id;"
        return compose(
            "exec",
            "-T",
            "db",
            "psql",
            "-U",
            "garuda",
            "-d",
            "garuda",
            "-v",
            "ON_ERROR_STOP=1",
            "-Atc",
            sql,
        ).splitlines()

    def reconcile(mission: str) -> int:
        trace = (evidence / "transmissions" / f"{mission}.csv").read_text().splitlines()
        sent = [",".join(row.split(",")[i] for i in (0, 1, 3)) for row in trace]
        rows = store_rows(mission)
        verify(
            bool(sent) and len(sent) == len(set(sent)) and sorted(sent) == sorted(rows),
            f"Transmitted and stored frame identities differ for {mission}",
        )
        return len(rows)

    images = compose("config", "--images").splitlines()
    image_ids = {
        name: run("docker", "image", "inspect", "--format", "{{.Id}}", name) for name in images
    }
    metadata = {"commit": commit, "images": image_ids, "seed": 42}
    (evidence / "run.json").write_text(json.dumps(metadata, indent=2) + "\n")
    try:
        compose("up", "-d", "--wait", "--wait-timeout", "90", "--no-build", "--pull", "never")
        pid = run("docker", "inspect", "--format", "{{.State.Pid}}", compose("ps", "-q", "api"))
        run("sudo", "-n", "modprobe", "vcan")
        run("sudo", "-n", "nsenter", "-t", pid, "-n", "ip", "link", "add", "vcan0", "type", "vcan")
        run("sudo", "-n", "nsenter", "-t", pid, "-n", "ip", "link", "set", "vcan0", "up")
        until(lambda: api("system/health")["ready"], "stack readiness")
        print(
            run(
                "pnpm",
                "--filter",
                "@garuda/dashboard",
                "exec",
                "playwright",
                "test",
                "acceptance.spec.mjs",
                "--workers=1",
                "--retries=0",
                "--output",
                str(evidence / "playwright"),
                env=env,
            ),
            flush=True,
        )
        browser = json.loads((evidence / "browser.json").read_text())
        frames = reconcile(browser["mission"])
        verify(frames == 8000, f"Expected 8000 mission frames, saw {frames}")
        config = {
            "profile": "endurance",
            "seed": 42,
            "duration_us": 12_000_000,
            "engine_config_version": "baseline-v1",
            "fault_schedule_version": "library-v1",
        }
        start = api(
            "missions/control", {"action": "start", "transport": "socketcan", "config": config}
        )
        verify(start["accepted"], "Outage mission start rejected")
        mission = start["status"]["mission_id"]
        status_path = f"missions/{mission}/status"
        until(lambda: api(status_path)["state"] == "running", "running outage mission")
        compose("stop", "-t", "1", "db")
        until(lambda: api("persistence/status")["backlog_batches"] > 0, "durable spool backlog")
        until(lambda: api("persistence/status")["input_paused"], "spool capacity backpressure")
        compose("start", "db")
        recovered = until(
            lambda: value if (value := api("persistence/recover", {}))["reconciled"] else None,
            "spool reconciliation",
        )
        until(lambda: api(status_path)["state"] == "completed", "outage mission completion")
        verify(reconcile(mission) == 2400, "Outage mission frame accounting failed")
        config |= {"seed": 7, "duration_us": 200_000, "engine_config_version": "1.0.0"}
        capture = api(
            "missions/control", {"action": "start", "transport": "capture", "config": config}
        )
        verify(capture["accepted"], "Capture fallback rejected")
        capture_status = "missions/" + capture["status"]["mission_id"] + "/status"
        until(lambda: api(capture_status)["state"] == "completed", "capture fallback")
        with urlopen(base + browser["reportPath"], timeout=10) as response:
            report = response.read()
        compose("restart", "api")
        until(lambda: api("system/health")["ready"], "API restart")
        verify(api(status_path)["state"] == "completed", "Mission lost after restart")
        with urlopen(base + browser["reportPath"], timeout=10) as response:
            verify(response.read() == report, "Report changed after restart")
        (evidence / "run.json").write_text(
            json.dumps(
                metadata
                | {
                    "passed": True,
                    "browser": browser,
                    "frames_reconciled": frames,
                    "outage_frames_reconciled": 2400,
                    "outage": recovered,
                    "capacity_pause_observed": True,
                    "capture_completed": True,
                },
                indent=2,
            )
            + "\n"
        )
    finally:
        try:
            (evidence / "compose.log").write_text(compose("logs", "--no-color") + "\n")
        finally:
            compose("down", "--volumes", "--timeout", "3")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    root = args.evidence.resolve()
    commit = run("git", "rev-parse", "HEAD")
    verify(
        not run("git", "status", "--porcelain"), "Run acceptance from a clean candidate checkout"
    )
    root.mkdir(parents=True)
    for number in range(1, 4):
        print(f"Offline acceptance run {number}/3", flush=True)
        acceptance(root / f"run-{number}", commit)


if __name__ == "__main__":
    main()
