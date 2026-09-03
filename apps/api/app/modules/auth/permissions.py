"""Centralized role-to-permission mapping."""

from app.modules.auth.enums import OrganizationRole, Permission

ALL_PERMISSIONS: frozenset[Permission] = frozenset(Permission)

ROLE_PERMISSIONS: dict[OrganizationRole, frozenset[Permission]] = {
    OrganizationRole.OWNER: ALL_PERMISSIONS,
    OrganizationRole.ADMINISTRATOR: frozenset(
        {
            Permission.ORGANIZATION_READ,
            Permission.ORGANIZATION_UPDATE,
            Permission.MEMBERSHIP_READ,
            Permission.MEMBERSHIP_INVITE,
            Permission.MEMBERSHIP_UPDATE_ROLE,
            Permission.MEMBERSHIP_DEACTIVATE,
            Permission.AUDIT_READ,
        }
    ),
    OrganizationRole.MANAGER: frozenset(
        {
            Permission.ORGANIZATION_READ,
            Permission.MEMBERSHIP_READ,
        }
    ),
    OrganizationRole.AGENT: frozenset({Permission.ORGANIZATION_READ}),
    OrganizationRole.VIEWER: frozenset({Permission.ORGANIZATION_READ}),
}


def permissions_for_role(role: OrganizationRole) -> frozenset[Permission]:
    """Return permissions granted to a role."""
    return ROLE_PERMISSIONS[role]


def role_can_assign(target_role: OrganizationRole, actor_role: OrganizationRole) -> bool:
    """Return whether actor may assign target_role."""
    if actor_role == OrganizationRole.OWNER:
        return True
    if actor_role == OrganizationRole.ADMINISTRATOR:
        return target_role != OrganizationRole.OWNER
    return False


def role_can_modify_membership(target_role: OrganizationRole, actor_role: OrganizationRole) -> bool:
    """Return whether actor may modify a membership with target_role."""
    if actor_role == OrganizationRole.OWNER:
        return True
    if actor_role == OrganizationRole.ADMINISTRATOR:
        return target_role != OrganizationRole.OWNER
    return False
