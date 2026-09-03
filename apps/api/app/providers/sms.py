"""SMS provider interface and in-memory mock implementation."""

from __future__ import annotations

import hashlib
import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict

from app.core.config import get_settings


class OutboundSms(BaseModel):
    """Outbound SMS payload."""

    model_config = ConfigDict(extra="forbid")

    to_number: str
    body: str
    idempotency_key: str
    organization_id: uuid.UUID | None = None


class SentSmsRecord(BaseModel):
    """Record of a sent SMS message."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    to_number: str
    body: str
    idempotency_key: str
    provider: str
    sent_at: datetime


class SmsProvider(ABC):
    """Abstract SMS provider."""

    @abstractmethod
    async def send(self, message: OutboundSms) -> SentSmsRecord:
        """Send an outbound SMS message."""


class MockSmsProvider(SmsProvider):
    """Deterministic in-memory SMS provider for tests and local dev."""

    provider_name = "mock"

    def __init__(self) -> None:
        self.sent_messages: list[SentSmsRecord] = []
        self._idempotency_index: dict[str, SentSmsRecord] = {}

    async def send(self, message: OutboundSms) -> SentSmsRecord:
        existing = self._idempotency_index.get(message.idempotency_key)
        if existing is not None:
            return existing

        digest = hashlib.sha256(
            f"{message.to_number}:{message.body}:{message.idempotency_key}".encode()
        ).hexdigest()
        record = SentSmsRecord(
            message_id=f"mock-sms-{digest[:16]}",
            to_number=message.to_number,
            body=message.body,
            idempotency_key=message.idempotency_key,
            provider=self.provider_name,
            sent_at=datetime.now(UTC),
        )
        self.sent_messages.append(record)
        self._idempotency_index[message.idempotency_key] = record
        return record


_mock_sms_provider = MockSmsProvider()


def get_sms_provider() -> SmsProvider:
    """Return configured SMS provider instance."""
    settings = get_settings()
    if settings.sms_provider == "mock":
        return _mock_sms_provider
    raise NotImplementedError(f"SMS provider '{settings.sms_provider}' is not implemented in P1")


def reset_mock_sms_provider() -> None:
    """Reset singleton mock provider state (tests only)."""
    global _mock_sms_provider
    _mock_sms_provider = MockSmsProvider()
