#!/usr/bin/env python3
"""Run backend pytest suites with explicit unit/integration separation."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes"}


def _fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def _pytest(*extra: str) -> int:
    cmd = [sys.executable, "-m", "pytest", "tests", "-q", *extra]
    print(" ", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(API_DIR))


def run_unit() -> int:
    print("Running unit tests (excluding integration)...", flush=True)
    return _pytest("-m", "not integration")


def run_integration(*, allow_skip: bool) -> int:
    if _truthy(os.environ.get("SKIP_INTEGRATION_TESTS")):
        if allow_skip:
            print("SKIP_INTEGRATION_TESTS=1 — skipping integration suite.", flush=True)
            return 0
        _fail(
            "Integration suite refused SKIP_INTEGRATION_TESTS. "
            "Unset the variable and ensure TEST_DATABASE_URL points at revenue_agent_test."
        )

    test_url = (os.environ.get("TEST_DATABASE_URL") or "").strip()
    app_url = (os.environ.get("DATABASE_URL") or "").strip()
    if not test_url:
        _fail(
            "TEST_DATABASE_URL is not set. "
            "Example: postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test"
        )
    if app_url and test_url == app_url:
        _fail("TEST_DATABASE_URL must not equal DATABASE_URL.")
    if "test" not in test_url.rsplit("/", 1)[-1].lower():
        _fail(
            "TEST_DATABASE_URL database name must contain 'test' "
            "(e.g. revenue_agent_test)."
        )

    print("Running integration tests against TEST_DATABASE_URL...", flush=True)
    return _pytest("-m", "integration", "--tb=short")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "suite",
        choices=("unit", "integration", "all"),
        help="Which suite to run",
    )
    args = parser.parse_args()

    if args.suite == "unit":
        raise SystemExit(run_unit())
    if args.suite == "integration":
        raise SystemExit(run_integration(allow_skip=False))

    # all — both suites; never succeed if integration is skipped via env flag
    unit_code = run_unit()
    if unit_code != 0:
        raise SystemExit(unit_code)
    raise SystemExit(run_integration(allow_skip=False))


if __name__ == "__main__":
    main()
