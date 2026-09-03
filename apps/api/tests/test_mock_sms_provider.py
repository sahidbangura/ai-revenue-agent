"""Mock SMS provider tests."""

import uuid

import pytest
from app.providers.sms import MockSmsProvider, OutboundSms, reset_mock_sms_provider


@pytest.fixture(autouse=True)
def _reset_sms() -> None:
    reset_mock_sms_provider()


@pytest.mark.asyncio
async def test_mock_sms_provider_records_sent_messages() -> None:
    provider = MockSmsProvider()
    message = OutboundSms(
        to_number="+15551234567",
        body="Hello from Revenue Agent",
        idempotency_key="key-123",
        organization_id=uuid.uuid4(),
    )

    record = await provider.send(message)

    assert record.message_id.startswith("mock-sms-")
    assert len(provider.sent_messages) == 1
    assert provider.sent_messages[0].body == message.body


@pytest.mark.asyncio
async def test_mock_sms_provider_is_idempotent() -> None:
    provider = MockSmsProvider()
    message = OutboundSms(
        to_number="+15551234567",
        body="Duplicate check",
        idempotency_key="duplicate-key",
    )

    first = await provider.send(message)
    second = await provider.send(message)

    assert first.message_id == second.message_id
    assert len(provider.sent_messages) == 1
