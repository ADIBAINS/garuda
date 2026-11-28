.PHONY: bootstrap generate-types check-generated lint typecheck test test-contract test-unit test-api test-websocket test-dashboard test-e2e-live fixtures check-fixtures check-models dashboard-build migration-offline compose-config preflight verify validate-load validate-latency validate-soak validate-demo validate-release

bootstrap:
	uv sync --all-packages --dev
	pnpm install --frozen-lockfile

generate-types:
	uv run python packages/contracts/generate_schema.py
	pnpm run generate:types

check-generated:
	uv run python scripts/check_generated.py

fixtures:
	uv run python scripts/generate_phase1_fixtures.py

check-fixtures:
	@mkdir -p $${COMMANDCODE_SCRATCHPAD:-validation/.scratch}
	@cp tests/fixtures/phase1/manifest.json $${COMMANDCODE_SCRATCHPAD:-validation/.scratch}/phase1-manifest.json
	@uv run python scripts/generate_phase1_fixtures.py
	@cmp tests/fixtures/phase1/manifest.json $${COMMANDCODE_SCRATCHPAD:-validation/.scratch}/phase1-manifest.json

check-models:
	uv run python scripts/check_models.py

lint:
	uv run ruff format --check .
	uv run ruff check .
	pnpm run lint

typecheck:
	uv run mypy
	pnpm run typecheck

test-contract:
	uv run pytest tests/contract

test-unit:
	uv run pytest tests/unit

test-api:
	uv run pytest tests/integration

test-websocket:
	uv run pytest tests/integration/test_phase2_api.py -k stream

test-dashboard:
	pnpm run test

test-e2e-live:
	@if [ "$${GARUDA_E2E_LIVE:-0}" = "1" ] && [ -x apps/dashboard/node_modules/.bin/playwright ] && browser_path=$$(pnpm --filter @garuda/dashboard exec node -e 'process.stdout.write(require("@playwright/test").chromium.executablePath())') && [ -x "$$browser_path" ]; then pnpm --filter @garuda/dashboard exec playwright test; else echo "UNAVAILABLE: Playwright browser gate disabled or unavailable; recorded in validation/manifest.json"; fi

test:
	uv run pytest
	pnpm run test

dashboard-build:
	pnpm run build

migration-offline:
	@mkdir -p $${COMMANDCODE_SCRATCHPAD:-validation/.scratch}
	uv run alembic -c infra/db/alembic.ini upgrade head --sql > $${COMMANDCODE_SCRATCHPAD:-validation/.scratch}/migration.sql

compose-config:
	docker compose -f infra/compose.yaml config --quiet

preflight:
	uv run python scripts/preflight.py

verify: check-generated check-fixtures check-models lint typecheck test dashboard-build migration-offline compose-config test-e2e-live

validate-load:
	uv run python scripts/validation/harness.py load --nominal-seconds $${NOMINAL_SECONDS:-1800} --burst-seconds $${BURST_SECONDS:-10}

validate-latency:
	uv run python scripts/validation/harness.py latency --iterations $${LATENCY_ITERATIONS:-200}
	uv run python scripts/validation/harness.py resilience

validate-soak:
	uv run python scripts/validation/harness.py soak --seconds $${SOAK_SECONDS:-2}

validate-demo:
	uv run python scripts/demo.py

validate-release:
	uv run python scripts/validate_release.py --write

.PHONY: validate-acceptance
validate-acceptance:
	uv run python scripts/validation/acceptance.py "$${GARUDA_ACCEPTANCE_OUTPUT:-validation/.scratch/acceptance}"
