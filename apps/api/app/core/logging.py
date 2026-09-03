"""Structured logging with secret redaction."""

from __future__ import annotations

import logging
import re
from typing import Any

REDACT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(?i)(authorization|api[_-]?key|secret|token|password)\s*[:=]\s*\S+(?:\s+\S+)*"
        ),
        r"\1=***",
    ),
    (re.compile(r"\+1\d{10}"), "+1***REDACTED"),
    (re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b"), "***-***-****"),
)


def redact_message(message: str) -> str:
    """Redact sensitive values from log messages."""
    redacted = message
    for pattern, replacement in REDACT_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


class RedactingFormatter(logging.Formatter):
    """Formatter that redacts sensitive substrings."""

    def format(self, record: logging.LogRecord) -> str:
        original = super().format(record)
        return redact_message(original)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger for structured console output."""
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level.upper())

    handler = logging.StreamHandler()
    handler.setFormatter(RedactingFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root.addHandler(handler)


def log_context(**kwargs: Any) -> dict[str, Any]:
    """Build a logging context dictionary with redacted values."""
    context: dict[str, Any] = {}
    for key, value in kwargs.items():
        if value is None:
            continue
        if isinstance(value, str):
            context[key] = redact_message(value)
        else:
            context[key] = value
    return context
