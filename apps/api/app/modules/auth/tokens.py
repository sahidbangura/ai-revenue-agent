"""JWT access token helpers."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.core.config import Settings


class AccessTokenError(Exception):
    """Raised when an access token is invalid."""


def create_access_token(*, user_id: uuid.UUID, settings: Settings) -> tuple[str, datetime]:
    """Create a signed JWT access token."""
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "exp": expires_at,
        "iat": datetime.now(UTC),
        "jti": str(uuid.uuid4()),
        "type": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_access_token(token: str, settings: Settings) -> uuid.UUID:
    """Decode and validate an access token, returning the user ID."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise AccessTokenError("Invalid access token.") from exc
    if payload.get("type") != "access":
        raise AccessTokenError("Invalid access token type.")
    sub = payload.get("sub")
    if not isinstance(sub, str):
        raise AccessTokenError("Invalid access token subject.")
    return uuid.UUID(sub)
