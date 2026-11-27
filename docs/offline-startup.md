# Offline startup and image workflow

Garuda is a localhost-only synthetic prototype; offline operation does not confer certification or real-engine validity.

## Connected preparation machine

```bash
docker pull timescale/timescaledb:2.18.2-pg17
docker pull ghcr.io/astral-sh/uv:0.9.11-python3.12-bookworm-slim
docker pull node:22.14.0-bookworm-slim
docker pull nginx:1.27.4-alpine
docker compose -f infra/compose.yaml build
docker save -o garuda-images.tar timescale/timescaledb:2.18.2-pg17 $(docker compose -f infra/compose.yaml config --images)
```

Transfer source, package caches and `garuda-images.tar` via controlled media. Record image IDs/digests in site release evidence.

## Offline judging machine

```bash
docker load -i garuda-images.tar
uv run python scripts/image_preflight.py
docker compose -f infra/compose.yaml config --quiet
make preflight
```

Only then, if 5432/8000/5173 are free, use `docker compose -f infra/compose.yaml up -d` (without `--build`). The connected preparation machine must build and export the Garuda application images as shown above; the offline machine only loads those images and starts them. Health is `/api/v1/system/health`; readiness is represented by `ready`. Do not use `--pull`, alter occupied ports, or enable network package installation. Models/config/report directories are copied/mounted locally and runtime performs no cloud calls.
