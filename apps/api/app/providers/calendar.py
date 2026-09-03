"""Calendar provider interface and mock implementation."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.config import get_settings


class CalendarSlot(BaseModel):
    """Available appointment slot."""

    model_config = ConfigDict(extra="forbid")

    slot_id: uuid.UUID
    starts_at: datetime
    ends_at: datetime


class CalendarProvider(ABC):
    """Abstract calendar integration provider."""

    @abstractmethod
    async def list_available_slots(
        self,
        *,
        organization_id: uuid.UUID,
        location_id: uuid.UUID,
        start: datetime,
        end: datetime,
    ) -> list[CalendarSlot]:
        """List available slots in a time range."""


class MockCalendarProvider(CalendarProvider):
    """Deterministic mock calendar provider."""

    provider_name = "mock"

    async def list_available_slots(
        self,
        *,
        organization_id: uuid.UUID,
        location_id: uuid.UUID,
        start: datetime,
        end: datetime,
    ) -> list[CalendarSlot]:
        _ = (organization_id, location_id, start, end)
        return []


def get_calendar_provider() -> CalendarProvider:
    """Return configured calendar provider."""
    _ = get_settings()
    return MockCalendarProvider()
