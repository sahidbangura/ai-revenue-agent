"""Authentication module placeholder."""

from abc import ABC, abstractmethod

from pydantic import BaseModel, ConfigDict


class AuthenticatedUser(BaseModel):
    """Authenticated user identity."""

    model_config = ConfigDict(extra="forbid")

    user_id: str
    email: str


class AuthProvider(ABC):
    """Abstract authentication provider (local now, Cognito later)."""

    @abstractmethod
    async def authenticate(self, *, email: str, password: str) -> AuthenticatedUser:
        """Validate credentials and return authenticated user."""
