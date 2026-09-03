"""Correlation ID middleware tests."""

import uuid

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_correlation_id_is_generated_when_missing(client: AsyncClient) -> None:
    response = await client.get("/health")
    correlation_id = response.headers.get("X-Correlation-Id")
    assert correlation_id is not None
    uuid.UUID(correlation_id)


@pytest.mark.asyncio
async def test_correlation_id_is_propagated_from_request(client: AsyncClient) -> None:
    expected = str(uuid.uuid4())
    response = await client.get("/health", headers={"X-Correlation-Id": expected})
    assert response.headers.get("X-Correlation-Id") == expected
