"""Audit metadata sanitization and event recording."""

from __future__ import annotations

import re
from typing import Any

SENSITIVE_METADATA_KEYS = {
    "password",
    "password_hash",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
    "token",
}

SENSITIVE_VALUE_PATTERNS = (
    re.compile(r"(?i)authorization"),
    re.compile(r"(?i)bearer\s+\S+"),
)


def sanitize_audit_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Remove sensitive values from audit metadata."""
    if not metadata:
        return {}

    sanitized: dict[str, Any] = {}
    for key, value in metadata.items():
        lowered = key.lower()
        if lowered in SENSITIVE_METADATA_KEYS:
            continue
        if isinstance(value, str):
            redacted = value
            for pattern in SENSITIVE_VALUE_PATTERNS:
                redacted = pattern.sub("***", redacted)
            sanitized[key] = redacted
        elif isinstance(value, dict):
            sanitized[key] = sanitize_audit_metadata(value)
        else:
            sanitized[key] = value
    return sanitized
