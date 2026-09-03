"""Helpers for resolving and validating the integration-test database URL."""

from __future__ import annotations

import os
from urllib.parse import urlparse


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes"}


def skip_integration_tests_requested() -> bool:
    """Return True when the operator explicitly opted out of integration tests."""
    return _truthy(os.environ.get("SKIP_INTEGRATION_TESTS"))


def database_name_from_url(url: str) -> str:
    """Extract the database name from a SQLAlchemy / libpq-style URL."""
    parsed = urlparse(url)
    name = (parsed.path or "").lstrip("/")
    if not name:
        raise ValueError(f"Database URL is missing a database name: {url!r}")
    return name.split("?")[0]


def assert_safe_test_database_url(test_url: str, *, app_url: str | None = None) -> str:
    """
    Validate TEST_DATABASE_URL before destructive integration fixtures run.

    Raises ValueError with a clear diagnostic when the URL is unsafe.
    Returns the validated test URL.
    """
    if not test_url.strip():
        raise ValueError(
            "TEST_DATABASE_URL is empty. Set it to the dedicated test database, e.g. "
            "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test"
        )

    app_url = app_url if app_url is not None else os.environ.get("DATABASE_URL", "")
    if app_url and test_url.strip() == app_url.strip():
        raise ValueError(
            "Refusing to run integration tests: TEST_DATABASE_URL equals DATABASE_URL. "
            "Use a separate database (revenue_agent_test) so destructive fixtures "
            "cannot wipe local development data."
        )

    db_name = database_name_from_url(test_url)
    if "test" not in db_name.lower():
        raise ValueError(
            f"Refusing to run integration tests: database name {db_name!r} does not "
            "clearly indicate a test database (expected a name containing 'test', "
            "e.g. revenue_agent_test)."
        )

    return test_url.strip()


def require_test_database_url() -> str:
    """
    Return TEST_DATABASE_URL or raise with a clear diagnostic.

    Never falls back to DATABASE_URL or a hard-coded host/port.
    """
    test_url = os.environ.get("TEST_DATABASE_URL")
    if test_url is None or not test_url.strip():
        raise ValueError(
            "TEST_DATABASE_URL is not set. Integration tests require an explicit "
            "test database URL and never fall back to DATABASE_URL.\n"
            "Example (Docker Compose on host port 5433):\n"
            "  TEST_DATABASE_URL="
            "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test\n"
            "To skip intentionally: SKIP_INTEGRATION_TESTS=1"
        )
    return assert_safe_test_database_url(test_url)
