"""User repository."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import normalize_email
from app.modules.users.models import User


class UserRepository:
    """Tenant-agnostic user data access."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_normalized_email(self, email: str) -> User | None:
        normalized = normalize_email(email)
        return await self.session.scalar(select(User).where(User.normalized_email == normalized))

    async def create(
        self,
        *,
        email: str,
        password_hash: str,
        display_name: str,
    ) -> User:
        user = User(
            email=email.strip(),
            normalized_email=normalize_email(email),
            password_hash=password_hash,
            display_name=display_name,
        )
        self.session.add(user)
        await self.session.flush()
        return user
