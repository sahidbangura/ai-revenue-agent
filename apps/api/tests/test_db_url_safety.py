"""Unit tests for TEST_DATABASE_URL safety helpers."""

from __future__ import annotations

import pytest
from tests.db_url import (
    assert_safe_test_database_url,
    database_name_from_url,
    require_test_database_url,
)


def test_database_name_from_url() -> None:
    assert (
        database_name_from_url(
            "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test"
        )
        == "revenue_agent_test"
    )


def test_refuse_when_test_url_equals_app_url() -> None:
    url = "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test"
    with pytest.raises(ValueError, match="equals DATABASE_URL"):
        assert_safe_test_database_url(url, app_url=url)


def test_refuse_non_test_database_name() -> None:
    with pytest.raises(ValueError, match="does not clearly indicate a test database"):
        assert_safe_test_database_url(
            "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent",
            app_url="postgresql+asyncpg://postgres:postgres@localhost:5433/other",
        )


def test_require_test_database_url_no_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent",
    )
    with pytest.raises(ValueError, match="TEST_DATABASE_URL is not set"):
        require_test_database_url()


def test_accept_dedicated_test_url() -> None:
    url = assert_safe_test_database_url(
        "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test",
        app_url="postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent",
    )
    assert "revenue_agent_test" in url
