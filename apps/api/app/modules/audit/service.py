"""Audit service."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.repository import AuditRepository


class AuditService:
    """Record append-only audit events."""

    def __init__(self, session: AsyncSession) -> None:
        self.repository = AuditRepository(session)

    async def record(
        self,
        *,
        event_type: str,
        resource_type: str,
        request_correlation_id: str,
        actor_user_id: uuid.UUID | None = None,
        organization_id: uuid.UUID | None = None,
        resource_id: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> None:
        await self.repository.create(
            event_type=event_type,
            resource_type=resource_type,
            request_correlation_id=request_correlation_id,
            actor_user_id=actor_user_id,
            organization_id=organization_id,
            resource_id=resource_id,
            metadata=metadata,
        )
