"""Local email/password authentication provider."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import normalize_email, verify_password
from app.modules.auth.enums import UserStatus
from app.modules.auth.provider import AuthenticatedIdentity, AuthProvider
from app.modules.users.repository import UserRepository


class LocalAuthProvider(AuthProvider):
    """Portfolio MVP local authentication provider."""

    def __init__(self, session: AsyncSession) -> None:
        self.users = UserRepository(session)

    async def authenticate(self, *, email: str, password: str) -> AuthenticatedIdentity | None:
        user = await self.users.get_by_normalized_email(normalize_email(email))
        if user is None or user.status != UserStatus.ACTIVE:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return AuthenticatedIdentity(user=user)
