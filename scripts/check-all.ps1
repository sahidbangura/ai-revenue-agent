$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$env:DATABASE_URL = if ($env:DATABASE_URL) { $env:DATABASE_URL } else { "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent" }
$env:TEST_DATABASE_URL = if ($env:TEST_DATABASE_URL) { $env:TEST_DATABASE_URL } else { "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test" }

if (Test-Path "apps/api/.venv/Scripts/Activate.ps1") {
    . "apps/api/.venv/Scripts/Activate.ps1"
}

Write-Host "Running backend checks..."
apps/api/.venv/Scripts/ruff format --check apps/api/app apps/api/tests
apps/api/.venv/Scripts/ruff check apps/api/app apps/api/tests
apps/api/.venv/Scripts/mypy apps/api/app
apps/api/.venv/Scripts/python scripts/run-backend-tests.py all

Write-Host "Running frontend checks..."
npm run lint:web
npm run typecheck:web
npm run test:web
npm run build:web

Write-Host "All checks passed."
