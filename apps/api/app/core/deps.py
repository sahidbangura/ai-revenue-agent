"""Dependency injection helpers."""

from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.middleware import get_correlation_id
from app.db.session import get_db_session
from app.providers.ai import AiProvider, get_ai_provider
from app.providers.job_queue import JobQueue, get_job_queue
from app.providers.sms import SmsProvider, get_sms_provider


async def get_settings_dep() -> Settings:
    """FastAPI dependency for settings."""
    return get_settings()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database sessions."""
    async for session in get_db_session():
        yield session


def get_correlation_id_dep(request: Request) -> str:
    """FastAPI dependency for correlation ID."""
    return get_correlation_id(request)


def get_ai_provider_dep() -> AiProvider:
    """FastAPI dependency for AI provider."""
    return get_ai_provider()


def get_sms_provider_dep() -> SmsProvider:
    """FastAPI dependency for SMS provider."""
    return get_sms_provider()


def get_job_queue_dep() -> JobQueue:
    """FastAPI dependency for job queue."""
    return get_job_queue()
