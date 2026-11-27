# Recovery runbook

All recovered data and predictions remain synthetic/simulation-calibrated and are not real-engine or certification evidence.

## Database/spool

Observe `/api/v1/persistence/status`: open circuit, `database_available=false`, spool bytes/backlog, 80% warning and full-cap input pause. Do not delete spool files. Restore TimescaleDB, call `POST /api/v1/persistence/recover` repeatedly, and require source-ordered drain, zero backlog, closed circuit and `reconciled=true`. At the 2 GiB default cap input pauses; never bypass it or discard records. Preserve recovery audit evidence.

## ML

During a model hash/load/inference/heartbeat failure, verify explicit rule-only state, continued twin/rules/health and unavailable RUL. Correct the artifact/dependency, clear the development circuit only when appropriate, and require consecutive successful probes. Detection target is <=5 logical seconds and recovery <=30; portable evidence is `validation/results/resilience.json`.

## WebSocket

Reconnect with the last stream sequence. Consume retained backfill; on typed `resync_required`, fetch bounded REST history and reset to the returned boundary. Publisher failure must increment audit/backlog and cannot undo persisted processing.

## Malformed CAN

Do not retry corrupt bytes blindly. Preserve quarantine reason/raw hex and counters, correct version/flags/DLC/CRC/catalog/range/timestamp, then resume with a valid sequence. Reconcile accounted frames.

## Clean recovery

Follow `docs/clean-state.md`; do not remove `validation/` release evidence. Host-level Timescale/SocketCAN/browser recovery must be rerun on the actual deployment host before any claim.
