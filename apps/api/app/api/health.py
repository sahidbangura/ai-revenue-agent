"""Health and readiness endpoints."""

from __future__ import annotations

import logging

import redis.asyncio as redis
from fastapi import APIRouter, Response, status
from pydantic import BaseModel, ConfigDict

from app.core.config import get_settings
from app.db.session import check_database_connection

logger = logging.getLogger(__name__)

router = APIRouter()


class HealthResponse(BaseModel):
    """Liveness response."""

    model_config = ConfigDict(extra="forbid")

    status: str
    service: str


class ReadinessCheck(BaseModel):
    """Individual dependency readiness result."""

    model_config = ConfigDict(extra="forbid")

    name: str
    ready: bool


class ReadinessResponse(BaseModel):
    """Readiness response with dependency checks."""

    model_config = ConfigDict(extra="forbid")

    status: str
    checks: list[ReadinessCheck]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return liveness status."""
    settings = get_settings()
    return HealthResponse(status="ok", service=settings.app_name)


async def _check_redis_connection() -> bool:
    settings = get_settings()
    client = redis.from_url(settings.redis_url, decode_responses=True)
    try:
        pong = await client.ping()
        return bool(pong)
    except Exception:
        logger.warning("Redis readiness check failed", exc_info=True)
        return False
    finally:
        await client.close()


@router.get("/ready", response_model=ReadinessResponse)
async def ready(response: Response) -> ReadinessResponse:
    """Return readiness based on dependency connectivity."""
    db_ready = await check_database_connection()
    redis_ready = await _check_redis_connection()

    checks = [
        ReadinessCheck(name="database", ready=db_ready),
        ReadinessCheck(name="redis", ready=redis_ready),
    ]
    all_ready = all(check.ready for check in checks)
    payload = ReadinessResponse(
        status="ready" if all_ready else "not_ready",
        checks=checks,
    )
    if not all_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return payload
