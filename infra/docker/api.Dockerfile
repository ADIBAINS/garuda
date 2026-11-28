FROM ghcr.io/astral-sh/uv:0.9.11-python3.12-bookworm-slim
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY apps/api apps/api
COPY packages packages
COPY config config
COPY infra/db infra/db
COPY training/registry training/registry
COPY validation validation
COPY tests/fixtures/phase1/healthy_endurance.gcap tests/fixtures/phase1/healthy_endurance.gcap
RUN uv sync --frozen --package garuda-api --no-dev
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=10 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/system/health')"]
CMD ["sh", "-c", "/app/.venv/bin/alembic -c infra/db/alembic.ini upgrade head && exec /app/.venv/bin/uvicorn garuda_api.main:app --host 0.0.0.0 --port 8000"]
