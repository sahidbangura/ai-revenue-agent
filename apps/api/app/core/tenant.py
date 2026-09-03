"""Tenant context for organization-scoped requests."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.errors import AppError
from app.modules.auth.enums import Permission
from app.modules.auth.permissions import permissions_for_role
from app.modules.organizations.models import Membership, Organization
from app.modules.users.models import User


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Resolved tenant context derived from authenticated membership."""

    user: User
    organization: Organization
    membership: Membership
    permissions: frozenset[Permission]

    @classmethod
    def from_membership(
        cls, *, user: User, organization: Organization, membership: Membership
    ) -> TenantContext:
        return cls(
            user=user,
            organization=organization,
            membership=membership,
            permissions=permissions_for_role(membership.role),
        )

    def require(self, permission: Permission) -> None:
        if permission not in self.permissions:
            raise AppError(
                code="forbidden",
                message="Insufficient permissions.",
                status_code=403,
            )
