# Setup runbook

This starts a synthetic, simulation-calibrated prototype only. It is not certified or validated on a real engine.

## Native portable setup

Install Python 3.12, `uv`, Node/pnpm 10 and Docker/Compose from offline media. Copy `.env.example` to `.env`; replace the local password without committing it. Run:

```bash
make bootstrap
make preflight
make verify
```

API: `uv run uvicorn garuda_api.main:app --host 127.0.0.1 --port 8000`. Dashboard development: `pnpm --filter @garuda/dashboard dev` (127.0.0.1:5173). Never bind externally.

## CAN

If privilege permits, `infra/socketcan/setup-vcan.sh vcan0`; after use, `infra/socketcan/teardown-vcan.sh vcan0`. If absent, use `tests/fixtures/phase1/healthy_endurance.gcap`; it uses the same codec/shared pipeline and is the documented judging fallback.

## Compose safety

Run `docker compose -f infra/compose.yaml config --quiet` first. Do not start when 5432/8000/5173 is occupied; do not kill or rebind another process. Preload images per `docs/offline-startup.md`. This repository validation does not claim a full Compose startup on the current host.
