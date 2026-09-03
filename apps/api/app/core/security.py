"""Security helpers for password and token hashing."""

from __future__ import annotations

import hashlib
import re
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_PASSWORD_HASHER = PasswordHasher()
_EMAIL_NORMALIZE_RE = re.compile(r"\s+")


def normalize_email(email: str) -> str:
    """Normalize email for uniqueness checks."""
    return email.strip().lower()


def hash_password(password: str) -> str:
    """Hash a password with Argon2id."""
    return _PASSWORD_HASHER.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash."""
    try:
        _PASSWORD_HASHER.verify(password_hash, password)
        return True
    except VerifyMismatchError:
        return False


def validate_password_strength(password: str) -> None:
    """Validate password complexity for portfolio MVP."""
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include an uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include a lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must include a number.")


def generate_refresh_token() -> str:
    """Generate an opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_token(raw_token: str) -> str:
    """Hash a token for storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_csrf_token() -> str:
    """Generate a CSRF token."""
    return secrets.token_urlsafe(32)


def slugify(value: str) -> str:
    """Create a URL-safe slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "organization"
