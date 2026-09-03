"""Readiness endpoint tests."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_ready_returns_200_when_dependencies_available(client: AsyncClient) -> None:
    with (
        patch("app.api.health.check_database_connection", new=AsyncMock(return_value=True)),
        patch("app.api.health._check_redis_connection", new=AsyncMock(return_value=True)),
    ):
        response = await client.get("/ready")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert {check["name"]: check["ready"] for check in payload["checks"]} == {
        "database": True,
        "redis": True,
    }


@pytest.mark.asyncio
async def test_ready_returns_503_when_database_unavailable(client: AsyncClient) -> None:
    with (
        patch("app.api.health.check_database_connection", new=AsyncMock(return_value=False)),
        patch("app.api.health._check_redis_connection", new=AsyncMock(return_value=True)),
    ):
        response = await client.get("/ready")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "not_ready"
    checks = {check["name"]: check["ready"] for check in payload["checks"]}
    assert checks["database"] is False
    assert checks["redis"] is True
