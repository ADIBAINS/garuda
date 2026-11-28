# Exact eight-step judging demonstration

Every screen, report and result is **synthetic/simulation-calibrated**; explicitly state no certification, manufacturer calibration, production diagnostic accuracy, maintenance approval, or real-engine validation.

Portable orchestration: `make validate-demo` or `uv run python scripts/demo.py`. When a prepared loopback stack is running, use the REST routes in `docs/api.md`; otherwise the committed `.gcap` evidence path is valid and must be described as fallback, not SocketCAN measurement.

1. **Offline startup/preflight/traceability/status.** Disconnect networking, run image preflight and `make preflight`; open architecture, traceability, `/api/v1/system/status` and the persistent banner.
2. **Healthy endurance over `vcan0`.** If `vcan0` exists, transmit the deterministic healthy mission. If absent, ingest `tests/fixtures/phase1/healthy_endurance.gcap`. Show synchronized state and no fabricated transport claim.
3. **Hot/high-altitude cooling degradation.** Use the hot/high-altitude profile and cooling fixture; show CHT residual, event evidence, health, suppression/available RUL and reviewed advisory. State that early-warning lead and RUL accuracy are unmeasured unless results JSON provides numbers.
4. **CHT sensor drift.** Use `fault_sensor_failure.gcap`; show isolated CHT inconsistency classified as sensor/data quality rather than corroborated cooling/overheat.
5. **Rapid-throttle misfire/injector.** Use `profile_rapid_throttle.gcap`, then the misfire/injector captures; show cylinder imbalance/vibration/injection evidence and ranked diagnosis.
6. **10x replay/report.** Start replay speed 10, verify ordered progress/event markers, request HTML and optionally PDF only when capability reports available. Replay traverses `ProcessingPipeline`; export checksummed report.
7. **Logical ML outage/recovery.** `POST /api/v1/analytics/model/circuit` with `{"outage":true}`; show rule-only banner, continuing twin/rules/health and unavailable RUL. Clear with `false`; require three probes and <=30 logical seconds. Never kill an external service for this demo.
8. **Validation/limitations/roadmap.** Open `docs/validation-report.md`, JSON results, known limitations and roadmap. Distinguish portable measurements from actual browser/SocketCAN/Timescale/container gates.

The authoritative acceptance requests three clean full-stack P0 runs. They remain host-unavailable here because `vcan0` is absent, 5432 occupied and Playwright browsers unavailable; no clean-run success is claimed.

## Phase 6 offline acceptance

On the preparation machine, build the images from the candidate checkout and install Chromium.

```bash
docker compose -f infra/compose.yaml build
pnpm --filter @garuda/dashboard exec playwright install chromium
```

Load the candidate images on the offline Linux host and install the same locked project dependencies and Chromium. The host needs Docker access and permission to run `modprobe` and `nsenter` through noninteractive sudo. From the clean candidate checkout, choose a new output directory and run:

```bash
GARUDA_ACCEPTANCE_OUTPUT=validation/.scratch/candidate make validate-acceptance
```

Each of the three runs uses a fresh Compose project. The command records the commit, image IDs, browser timing, frame identities, recovery, and restart results alongside Compose logs. Required checks fail the command if their evidence is missing. The browser gate uses a paced 40-second virtual CAN mission. The healthy capture is a separate smoke test.
