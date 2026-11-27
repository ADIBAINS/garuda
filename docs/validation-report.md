# Phase 5 validation report

All evidence is for synthetic, simulation-calibrated data and is **not** certification, production diagnostic accuracy, manufacturer calibration, or real-engine validation. Machine-readable evidence is authoritative under `validation/results/*.json`; unsupported metrics are `null`, never inferred.

## Portable measured criteria

| Criterion | Target | Evidence / measured value | Status |
|---|---:|---|---|
| CAN codec/gateway nominal | 200 fps-equivalent over 1,800 simulated s | `results/load.json`; 360,000 unthrottled frames; 207.680 frames/wall s; 1,733.440218 wall s | threshold enforced |
| CAN burst | 1,000 fps-equivalent over 10 simulated s | `results/load.json`; 10,000 unthrottled frames; 213.160 frames/wall s; 46.913153 wall s | threshold enforced |
| Accounting | >=99.9%, zero silent drops | both smoke cases report 1.0 accounting ratio, 0 silent drops, source order preserved | threshold enforced |
| Replay source benchmark | >=2,000 samples/s, ordered | 50,000 committed capture decodes; 272,583.265 samples/s; ordering preserved | threshold enforced; not Timescale throughput |
| In-process API latency | portable p95 <=500 ms, p99 <=1,000 ms | ASGI `/system/health`, 200 iterations; mean 0.273 ms, p95 0.3224 ms, p99 0.5941 ms | threshold enforced; not CAN-to-browser |
| ML outage/recovery | <=5 / <=30 logical s | outage 5.000001 logical s; recovery 0.3 logical s; rule-only RUL suppressed | threshold enforced |
| DB spool recovery | ordered and reconciled | 2 records spooled, drained in order `1`, `2`, pending count reconciled | threshold enforced |
| Malformed CAN / WS reconnect | quarantine, no silent loss / backfill-resync | 1 malformed frame quarantined as `invalid_dlc`; WebSocket backfill sequence `[3]`; resync type `resync_required` | threshold enforced |
| Soak/resource smoke | configurable | 1.133841 wall s for 1 configured second; 1 cycle; CPU 1.123482 s; max RSS 158,556 KiB; container OOM/restarts `null` | process smoke only |

## Analytics evidence

`validation/analytics-metrics.json` reports the untouched mission-group synthetic-vector split: confusion-matrix labels/values, all eight classes (healthy + seven faults), per-class precision/recall/F1, macro metrics, profile accuracy, sensor-drift/cooling recall, and false alarms per synthetic mission hour. The current bounded dataset reports macro precision/recall/F1 of 1.0 and zero vector-classification false alarms. This is a deliberately separable compact synthetic feature dataset and **must not be read as event-level trajectory or real-engine performance**.

The following remain unmeasured and machine-readable as `null` with reasons:

- Alert latency after each required model window: no held-out long-trajectory event fixture carries window-ready timestamps.
- Developing-overheat early-warning lead time: no accepted trajectory fixture reaches and annotates both warning and hard-threshold crossing.
- Synthetic RUL MAE and 90% interval coverage: no held-out run-to-failure fixture supports a denominator or coverage trial.
- Actual SocketCAN-to-browser/proxy p95/p99, dashboard >=2 Hz, and >1 s UI freeze: `vcan0` and Playwright browsers are absent.
- Actual Timescale stored-sample throughput: localhost 5432 is occupied and the stack was not started.
- Container restart/OOM and full soak: Compose was not started; only a portable process smoke was run.
- Full 30-minute simulated load: 360,000 nominal frames over 1,800 simulated seconds and 10,000 burst frames over 10 simulated seconds passed with zero silent drops; measured throughput and wall time are recorded above.

## Host gates

Known host state is frozen in `validation/manifest.json`: `vcan0` absent; loopback 5432 occupied; Playwright browser tooling absent. Compose syntax and Dockerfiles may be validated, but no full startup is claimed. A captured CAN-FD fallback is `tests/fixtures/phase1/healthy_endurance.gcap` and traverses the same decoder/shared pipeline boundary.

## Commands

```bash
make verify
make validate-load       # full 30 simulated min + burst, unthrottled
make validate-latency
make validate-soak       # short smoke; SOAK_SECONDS=7200 for full process soak
make validate-demo
make validate-release
```

JSON resource samples are chart-ready series/scalars. No graphical chart is generated because the smoke has one terminal sample; the full soak command can be periodically sampled by extending the configured run rather than fabricating a curve.
