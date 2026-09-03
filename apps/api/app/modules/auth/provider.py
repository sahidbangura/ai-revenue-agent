"""Authentication provider abstraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.modules.users.models import User


@dataclass(frozen=True, slots=True)
class AuthenticatedIdentity:
    """Authenticated user identity returned by a provider."""

    user: User


class AuthProvider(ABC):
    """Abstract authentication provider (local now, Cognito later)."""

    @abstractmethod
    async def authenticate(self, *, email: str, password: str) -> AuthenticatedIdentity | None:
        """Validate credentials and return identity when valid."""
