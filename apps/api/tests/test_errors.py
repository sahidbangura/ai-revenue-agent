"""Standardized error response tests."""

import pytest
from app.core.config import Settings
from app.core.errors import AppError
from app.main import create_app
from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_app_error_returns_standard_format(test_settings: Settings) -> None:
    app = create_app(test_settings)
    router = APIRouter()

    @router.get("/boom")
    async def boom() -> None:
        raise AppError(code="test_error", message="Something failed.", status_code=418)

    app.include_router(router)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.get("/boom", headers={"X-Correlation-Id": "test-correlation"})

    assert response.status_code == 418
    payload = response.json()
    assert payload["error"]["code"] == "test_error"
    assert payload["error"]["message"] == "Something failed."
    assert payload["error"]["correlation_id"] == "test-correlation"


@pytest.mark.asyncio
async def test_validation_error_returns_standard_format(client: AsyncClient) -> None:
    response = await client.post("/health")
    assert response.status_code == 405
    payload = response.json()
    assert "error" in payload
    assert payload["error"]["code"] == "http_error"
    assert "correlation_id" in payload["error"]
