"""Organization-scoped routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query

from app.modules.auth.dependencies import (
    CorrelationIdDep,
    OrganizationServiceDep,
    TenantContextDep,
    verify_csrf,
)
from app.modules.auth.schemas import (
    AuditEventResponse,
    CreateMembershipRequest,
    MembershipResponse,
    OrganizationResponse,
    PaginatedAuditEventsResponse,
    UpdateMembershipRoleRequest,
    UpdateOrganizationRequest,
)

router = APIRouter(prefix="/organizations/{organization_slug}", tags=["organizations"])


@router.get("", response_model=OrganizationResponse)
async def get_organization(
    tenant: TenantContextDep,
    org_service: OrganizationServiceDep,
) -> OrganizationResponse:
    organization = await org_service.get_organization(tenant)
    return OrganizationResponse(id=organization.id, name=organization.name, slug=organization.slug)


@router.patch("", response_model=OrganizationResponse, dependencies=[Depends(verify_csrf)])
async def update_organization(
    payload: UpdateOrganizationRequest,
    tenant: TenantContextDep,
    org_service: OrganizationServiceDep,
    correlation_id: CorrelationIdDep,
) -> OrganizationResponse:
    organization = await org_service.update_organization_name(
        tenant=tenant,
        name=payload.name,
        correlation_id=correlation_id,
    )
    return OrganizationResponse(id=organization.id, name=organization.name, slug=organization.slug)


@router.get("/memberships", response_model=list[MembershipResponse])
async def list_memberships(
    tenant: TenantContextDep,
    org_service: OrganizationServiceDep,
) -> list[MembershipResponse]:
    memberships = await org_service.list_memberships(tenant)
    return [_membership_response(membership) for membership in memberships]


@router.post(
    "/memberships",
    response_model=MembershipResponse,
    status_code=201,
    dependencies=[Depends(verify_csrf)],
)
async def create_membership(
    payload: CreateMembershipRequest,
    tenant: TenantContextDep,
    org_service: OrganizationServiceDep,
    correlation_id: CorrelationIdDep,
) -> MembershipResponse:
    membership = await org_service.create_membership(
        tenant=tenant,
        email=str(payload.email),
        role=payload.role,
        correlation_id=correlation_id,
    )
    return _membership_response(membership)


@router.patch(
    "/memberships/{membership_id}",
    response_model=MembershipResponse,
    dependencies=[Depends(verify_csrf)],
)
async def update_membership_role(
    membership_id: uuid.UUID,
    payload: UpdateMembershipRoleRequest,
    tenant: TenantContextDep,
    org_service: OrganizationServiceDep,
    correlation_id: CorrelationIdDep,
) -> MembershipResponse:
    membership = await org_service.update_membership_role(
        tenant=tenant,
        membership_id=membership_id,
        role=payload.role,
        correlation_id=correlation_id,
    )
    return _membership_response(membership)


@router.post(
    "/memberships/{membership_id}/deactivate",
    response_model=MembershipResponse,
    dependencies=[Depends(verify_csrf)],
)
async def deactivate_membership(
    membership_id: uuid.UUID,
    tenant: TenantContextDep,
    org_service: OrganizationServiceDep,
    correlation_id: CorrelationIdDep,
) -> MembershipResponse:
    membership = await org_service.deactivate_membership(
        tenant=tenant,
        membership_id=membership_id,
        correlation_id=correlation_id,
    )
    return _membership_response(membership)


@router.get("/audit-events", response_model=PaginatedAuditEventsResponse)
async def list_audit_events(
    tenant: TenantContextDep,
    org_service: OrganizationServiceDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
) -> PaginatedAuditEventsResponse:
    items, total = await org_service.list_audit_events(
        tenant=tenant,
        page=page,
        page_size=page_size,
    )
    return PaginatedAuditEventsResponse(
        items=[
            AuditEventResponse(
                id=item.id,
                event_type=item.event_type,
                resource_type=item.resource_type,
                resource_id=item.resource_id,
                actor_user_id=item.actor_user_id,
                metadata=item.metadata_json,
                created_at=item.created_at,
            )
            for item in items
        ],
        page=page,
        page_size=page_size,
        total_items=total,
    )


def _membership_response(membership) -> MembershipResponse:
    return MembershipResponse(
        id=membership.id,
        user_id=membership.user_id,
        email=membership.user.email,
        display_name=membership.user.display_name,
        role=membership.role,
        status=membership.status,
    )
