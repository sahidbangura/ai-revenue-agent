"""Audit event repository."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditEvent
from app.modules.audit.sanitize import sanitize_audit_metadata


class AuditRepository:
    """Data access for audit events."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        event_type: str,
        resource_type: str,
        request_correlation_id: str,
        actor_user_id: uuid.UUID | None = None,
        organization_id: uuid.UUID | None = None,
        resource_id: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            actor_user_id=actor_user_id,
            organization_id=organization_id,
            event_type=event_type,
            resource_type=resource_type,
            resource_id=resource_id,
            request_correlation_id=request_correlation_id,
            metadata_json=sanitize_audit_metadata(metadata),
            created_at=datetime.now(UTC),
        )
        self.session.add(event)
        await self.session.flush()
        return event

    async def list_for_organization(
        self,
        *,
        organization_id: uuid.UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[AuditEvent], int]:
        query = (
            select(AuditEvent)
            .where(AuditEvent.organization_id == organization_id)
            .order_by(AuditEvent.created_at.desc())
        )
        total = int(
            await self.session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.organization_id == organization_id)
            )
            or 0
        )
        items = list(await self.session.scalars(query.limit(limit).offset(offset)))
        return items, total
