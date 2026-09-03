"""Organization and membership service."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.tenant import TenantContext
from app.modules.audit.service import AuditService
from app.modules.auth.enums import MembershipStatus, OrganizationRole, Permission
from app.modules.auth.permissions import role_can_assign, role_can_modify_membership
from app.modules.organizations.models import Membership, Organization
from app.modules.organizations.repository import MembershipRepository, OrganizationRepository
from app.modules.users.repository import UserRepository


class OrganizationService:
    """Organization-scoped operations with authorization."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.organizations = OrganizationRepository(session)
        self.memberships = MembershipRepository(session)
        self.users = UserRepository(session)
        self.audit = AuditService(session)

    async def resolve_tenant_context(
        self, *, user_id: uuid.UUID, organization_slug: str
    ) -> TenantContext:
        organization = await self.organizations.get_by_slug(organization_slug)
        if organization is None:
            raise AppError(code="not_found", message="Organization not found.", status_code=404)

        user = await self.users.get_by_id(user_id)
        if user is None:
            raise AppError(
                code="unauthenticated", message="Authentication required.", status_code=401
            )

        membership = await self.memberships.get_active_membership(
            user_id=user.id,
            organization_id=organization.id,
        )
        if membership is None:
            raise AppError(code="not_found", message="Organization not found.", status_code=404)

        return TenantContext.from_membership(
            user=user,
            organization=organization,
            membership=membership,
        )

    async def get_organization(self, tenant: TenantContext) -> Organization:
        tenant.require(Permission.ORGANIZATION_READ)
        return tenant.organization

    async def update_organization_name(
        self,
        *,
        tenant: TenantContext,
        name: str,
        correlation_id: str,
    ) -> Organization:
        tenant.require(Permission.ORGANIZATION_UPDATE)
        tenant.organization.name = name
        await self.session.flush()
        await self.audit.record(
            event_type="organization.updated",
            resource_type="organization",
            resource_id=str(tenant.organization.id),
            actor_user_id=tenant.user.id,
            organization_id=tenant.organization.id,
            request_correlation_id=correlation_id,
            metadata={"name": name},
        )
        return tenant.organization

    async def list_memberships(self, tenant: TenantContext) -> list[Membership]:
        tenant.require(Permission.MEMBERSHIP_READ)
        return await self.memberships.list_for_organization(tenant.organization.id)

    async def create_membership(
        self,
        *,
        tenant: TenantContext,
        email: str,
        role: OrganizationRole,
        correlation_id: str,
    ) -> Membership:
        tenant.require(Permission.MEMBERSHIP_INVITE)
        if not role_can_assign(role, tenant.membership.role):
            await self._record_denied(tenant, correlation_id, "membership.invite")
            raise AppError(code="forbidden", message="Insufficient permissions.", status_code=403)

        user = await self.users.get_by_normalized_email(email)
        if user is None:
            raise AppError(
                code="user_not_found",
                message="User must register before being added to an organization.",
                status_code=404,
            )

        existing = await self.memberships.get_active_membership(
            user_id=user.id,
            organization_id=tenant.organization.id,
        )
        if existing is not None:
            raise AppError(
                code="membership_exists",
                message="User is already a member of this organization.",
                status_code=409,
            )

        membership = await self.memberships.create(
            user_id=user.id,
            organization_id=tenant.organization.id,
            role=role,
        )
        loaded = await self.memberships.get_by_id_for_organization_with_user(
            membership_id=membership.id,
            organization_id=tenant.organization.id,
        )
        if loaded is None:
            raise AppError(
                code="internal_error", message="Membership creation failed.", status_code=500
            )
        membership = loaded
        await self.audit.record(
            event_type="membership.created",
            resource_type="membership",
            resource_id=str(membership.id),
            actor_user_id=tenant.user.id,
            organization_id=tenant.organization.id,
            request_correlation_id=correlation_id,
            metadata={"email": user.email, "role": role.value},
        )
        return membership

    async def update_membership_role(
        self,
        *,
        tenant: TenantContext,
        membership_id: uuid.UUID,
        role: OrganizationRole,
        correlation_id: str,
    ) -> Membership:
        tenant.require(Permission.MEMBERSHIP_UPDATE_ROLE)
        membership = await self._get_membership_or_404(tenant, membership_id)

        if membership.role == OrganizationRole.OWNER and role != OrganizationRole.OWNER:
            await self._ensure_owner_can_be_changed(tenant, membership)

        if not role_can_modify_membership(membership.role, tenant.membership.role):
            await self._record_denied(tenant, correlation_id, "membership.update_role")
            raise AppError(code="forbidden", message="Insufficient permissions.", status_code=403)
        if not role_can_assign(role, tenant.membership.role):
            await self._record_denied(tenant, correlation_id, "membership.update_role")
            raise AppError(code="forbidden", message="Insufficient permissions.", status_code=403)

        membership.role = role
        await self.session.flush()
        await self.audit.record(
            event_type="membership.role_updated",
            resource_type="membership",
            resource_id=str(membership.id),
            actor_user_id=tenant.user.id,
            organization_id=tenant.organization.id,
            request_correlation_id=correlation_id,
            metadata={"role": role.value},
        )
        return membership

    async def deactivate_membership(
        self,
        *,
        tenant: TenantContext,
        membership_id: uuid.UUID,
        correlation_id: str,
    ) -> Membership:
        tenant.require(Permission.MEMBERSHIP_DEACTIVATE)
        membership = await self._get_membership_or_404(tenant, membership_id)

        if membership.role == OrganizationRole.OWNER:
            await self._ensure_owner_can_be_changed(tenant, membership)

        if not role_can_modify_membership(membership.role, tenant.membership.role):
            await self._record_denied(tenant, correlation_id, "membership.deactivate")
            raise AppError(code="forbidden", message="Insufficient permissions.", status_code=403)

        membership.status = MembershipStatus.INACTIVE
        await self.session.flush()
        await self.audit.record(
            event_type="membership.deactivated",
            resource_type="membership",
            resource_id=str(membership.id),
            actor_user_id=tenant.user.id,
            organization_id=tenant.organization.id,
            request_correlation_id=correlation_id,
        )
        return membership

    async def list_audit_events(
        self,
        *,
        tenant: TenantContext,
        page: int,
        page_size: int,
    ) -> tuple[list, int]:
        tenant.require(Permission.AUDIT_READ)
        from app.modules.audit.repository import AuditRepository

        repo = AuditRepository(self.session)
        offset = (page - 1) * page_size
        return await repo.list_for_organization(
            organization_id=tenant.organization.id,
            limit=page_size,
            offset=offset,
        )

    async def _get_membership_or_404(
        self, tenant: TenantContext, membership_id: uuid.UUID
    ) -> Membership:
        membership = await self.memberships.get_by_id_for_organization_with_user(
            membership_id=membership_id,
            organization_id=tenant.organization.id,
        )
        if membership is None:
            raise AppError(code="not_found", message="Membership not found.", status_code=404)
        return membership

    async def _ensure_owner_can_be_changed(
        self, tenant: TenantContext, membership: Membership
    ) -> None:
        owner_count = await self.memberships.count_active_owners(tenant.organization.id)
        if owner_count <= 1 and membership.status == MembershipStatus.ACTIVE:
            raise AppError(
                code="last_owner_protected",
                message="The organization must retain at least one active owner.",
                status_code=409,
            )

    async def _record_denied(self, tenant: TenantContext, correlation_id: str, action: str) -> None:
        await self.audit.record(
            event_type="authorization.denied",
            resource_type="organization",
            resource_id=str(tenant.organization.id),
            actor_user_id=tenant.user.id,
            organization_id=tenant.organization.id,
            request_correlation_id=correlation_id,
            metadata={"action": action},
        )
