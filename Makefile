.PHONY: help setup infra-up infra-down infra-logs api-install api-dev api-lint api-format api-typecheck \
	api-test test-unit test-integration test test-db-prepare test-ready \
	web-install web-dev web-lint web-typecheck web-test web-build check pre-commit

PYTHON ?= python
VENV ?= apps/api/.venv
ifeq ($(OS),Windows_NT)
VENV_BIN := $(VENV)/Scripts
else
VENV_BIN := $(VENV)/bin
endif

# Default URLs for Docker Compose Postgres on host port 5433.
DATABASE_URL ?= postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent
TEST_DATABASE_URL ?= postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test

export DATABASE_URL
export TEST_DATABASE_URL

help:
	@echo "Revenue Agent Platform — common commands"
	@echo "  make setup              Install backend + frontend dependencies"
	@echo "  make infra-up           Start PostgreSQL (host :5433), Redis, MinIO"
	@echo "  make infra-down         Stop infrastructure containers"
	@echo "  make test-db-prepare    Wait for Postgres, create test DB, migrate both DBs"
	@echo "  make test-unit          Backend unit tests (no database)"
	@echo "  make test-integration   Backend integration tests (requires TEST_DATABASE_URL)"
	@echo "  make test               Unit + integration (fails if integration skipped)"
	@echo "  make test-ready         infra + prepare + full backend suite"
	@echo "  make api-dev            Run FastAPI locally"
	@echo "  make web-dev            Run Next.js locally"
	@echo "  make check              Lint, typecheck, and tests (backend+frontend)"

setup: api-install web-install

infra-up:
	docker compose up -d

infra-down:
	docker compose down

infra-logs:
	docker compose logs -f

api-install:
	$(PYTHON) -m venv $(VENV)
	$(VENV_BIN)/python -m pip install --upgrade pip
	$(VENV_BIN)/pip install -e "apps/api[dev]"

api-dev:
	$(VENV_BIN)/uvicorn app.main:app --app-dir apps/api --reload --host 0.0.0.0 --port 8000

api-lint:
	$(VENV_BIN)/ruff check apps/api/app apps/api/tests
	$(VENV_BIN)/ruff format --check apps/api/app apps/api/tests

api-format:
	$(VENV_BIN)/ruff format apps/api/app apps/api/tests

api-typecheck:
	$(VENV_BIN)/mypy apps/api/app

# Legacy alias — prefer make test
api-test: test

test-unit:
	$(VENV_BIN)/python scripts/run-backend-tests.py unit

test-integration:
	$(VENV_BIN)/python scripts/run-backend-tests.py integration

test:
	$(VENV_BIN)/python scripts/run-backend-tests.py all

test-db-prepare:
	$(VENV_BIN)/python scripts/prepare-test-db.py

test-ready: infra-up test-db-prepare test

web-install:
	npm install

web-dev:
	npm run dev:web

web-lint:
	npm run lint:web

web-typecheck:
	npm run typecheck:web

web-test:
	npm run test:web

web-build:
	npm run build:web

check: api-format api-lint api-typecheck test web-lint web-typecheck web-test web-build

pre-commit:
	pre-commit run --all-files
