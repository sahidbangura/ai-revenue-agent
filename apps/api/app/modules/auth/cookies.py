"""Authentication cookie helpers."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import Response

from app.core.config import Settings


def set_auth_cookies(
    response: Response,
    *,
    settings: Settings,
    access_token: str,
    access_expires_at: datetime,
    refresh_token: str,
    csrf_token: str,
) -> None:
    """Set HTTP-only auth cookies and readable CSRF cookie."""
    secure = settings.cookie_secure
    samesite: Literal["lax", "strict", "none"] = settings.cookie_samesite
    domain = settings.cookie_domain

    response.set_cookie(
        key=settings.access_cookie_name,
        value=access_token,
        expires=access_expires_at,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
        domain=domain,
    )
    refresh_max_age = settings.refresh_token_expire_days * 24 * 60 * 60
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        max_age=refresh_max_age,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
        domain=domain,
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        max_age=refresh_max_age,
        httponly=False,
        secure=secure,
        samesite=samesite,
        path="/",
        domain=domain,
    )


def clear_auth_cookies(response: Response, *, settings: Settings) -> None:
    """Clear authentication cookies."""
    for name in (
        settings.access_cookie_name,
        settings.refresh_cookie_name,
        settings.csrf_cookie_name,
    ):
        response.delete_cookie(key=name, path="/", domain=settings.cookie_domain)
