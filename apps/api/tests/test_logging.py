"""Logging redaction tests."""

from app.core.logging import redact_message


def test_redact_message_masks_phone_numbers() -> None:
    message = "Contact +15551234567 about appointment"
    redacted = redact_message(message)
    assert "+15551234567" not in redacted


def test_redact_message_masks_secrets() -> None:
    message = "authorization: Bearer secret-token-value"
    redacted = redact_message(message)
    assert "secret-token-value" not in redacted
