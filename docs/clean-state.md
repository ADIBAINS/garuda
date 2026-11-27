# Clean-state definition

A clean run is: stop only Garuda-owned processes; `docker compose -f infra/compose.yaml down -v` for test-only Garuda volumes; remove `runtime/` and test spool/WAL files; retain `validation/` release evidence; regenerate contracts/types and fixtures; verify frozen model hashes; recreate schema from committed Alembic migrations; start offline from preloaded images; and pass preflight/readiness before scenarios.

Never delete another service, bind around an occupied port, retrain in ordinary verification, or delete release evidence. The authoritative three clean P0 demo runs require vcan0, free loopback ports, full Compose and browser tooling. They were not performed on this host and remain a deployment acceptance gate.
