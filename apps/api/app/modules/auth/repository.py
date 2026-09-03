"""Refresh session repository."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import RefreshSession


class RefreshSessionRepository:
    """Refresh token session data access."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        family_id: uuid.UUID,
        expires_at: datetime,
        user_agent: str | None,
        ip_address: str | None,
    ) -> RefreshSession:
        session = RefreshSession(
            user_id=user_id,
            token_hash=token_hash,
            family_id=family_id,
            expires_at=expires_at,
            created_at=datetime.now(UTC),
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.session.add(session)
        await self.session.flush()
        return session

    async def get_by_token_hash(self, token_hash: str) -> RefreshSession | None:
        return await self.session.scalar(
            select(RefreshSession).where(RefreshSession.token_hash == token_hash)
        )

    async def revoke(
        self, session: RefreshSession, *, replaced_by_id: uuid.UUID | None = None
    ) -> None:
        session.revoked_at = datetime.now(UTC)
        session.replaced_by_id = replaced_by_id
        await self.session.flush()

    async def revoke_family(self, family_id: uuid.UUID) -> None:
        await self.session.execute(
            update(RefreshSession)
            .where(
                RefreshSession.family_id == family_id,
                RefreshSession.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )
        await self.session.flush()

    async def touch(self, session: RefreshSession) -> None:
        session.last_used_at = datetime.now(UTC)
        await self.session.flush()

    async def revoke_by_id(self, session_id: uuid.UUID) -> None:
        session = await self.session.get(RefreshSession, session_id)
        if session is not None and session.revoked_at is None:
            session.revoked_at = datetime.now(UTC)
            await self.session.flush()
