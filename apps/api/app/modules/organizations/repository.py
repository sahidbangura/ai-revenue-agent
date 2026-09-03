"""Organization and membership repository."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.auth.enums import MembershipStatus, OrganizationRole
from app.modules.organizations.models import Membership, Organization


class OrganizationRepository:
    """Organization data access."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_slug(self, slug: str) -> Organization | None:
        return await self.session.scalar(select(Organization).where(Organization.slug == slug))

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        return await self.session.get(Organization, organization_id)

    async def slug_exists(self, slug: str) -> bool:
        existing = await self.get_by_slug(slug)
        return existing is not None

    async def create(self, *, name: str, slug: str) -> Organization:
        organization = Organization(name=name, slug=slug)
        self.session.add(organization)
        await self.session.flush()
        return organization


class MembershipRepository:
    """Membership data access with tenant scoping."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_active_membership(
        self, *, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Membership | None:
        return await self.session.scalar(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == organization_id,
                Membership.status == MembershipStatus.ACTIVE,
            )
        )

    async def get_by_id_for_organization(
        self, *, membership_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Membership | None:
        return await self.session.scalar(
            select(Membership).where(
                Membership.id == membership_id,
                Membership.organization_id == organization_id,
            )
        )

    async def list_for_organization(self, organization_id: uuid.UUID) -> list[Membership]:
        result = await self.session.scalars(
            select(Membership)
            .where(Membership.organization_id == organization_id)
            .options(selectinload(Membership.user))
            .order_by(Membership.created_at.asc())
        )
        return list(result)

    async def get_by_id_for_organization_with_user(
        self, *, membership_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Membership | None:
        return await self.session.scalar(
            select(Membership)
            .where(
                Membership.id == membership_id,
                Membership.organization_id == organization_id,
            )
            .options(selectinload(Membership.user))
        )

    async def create(
        self,
        *,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        role: OrganizationRole,
    ) -> Membership:
        membership = Membership(
            user_id=user_id,
            organization_id=organization_id,
            role=role,
        )
        self.session.add(membership)
        await self.session.flush()
        return membership

    async def count_active_owners(self, organization_id: uuid.UUID) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(Membership)
            .where(
                Membership.organization_id == organization_id,
                Membership.role == OrganizationRole.OWNER,
                Membership.status == MembershipStatus.ACTIVE,
            )
        )
        return int(count or 0)

    async def list_active_for_user(self, user_id: uuid.UUID) -> list[Membership]:
        result = await self.session.scalars(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.status == MembershipStatus.ACTIVE,
            )
        )
        return list(result)
