"""Authentication and organization API schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.modules.auth.enums import MembershipStatus, OrganizationRole, UserStatus


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=255)
    organization_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    email: str
    display_name: str
    status: UserStatus
    email_verified_at: datetime | None


class MembershipSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    organization_id: uuid.UUID
    organization_name: str
    organization_slug: str
    role: OrganizationRole
    status: MembershipStatus


class CurrentUserResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user: UserProfileResponse
    memberships: list[MembershipSummaryResponse]


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    name: str
    slug: str


class UpdateOrganizationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)


class MembershipResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    display_name: str
    role: OrganizationRole
    status: MembershipStatus


class CreateMembershipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    role: OrganizationRole


class UpdateMembershipRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: OrganizationRole


class AuditEventResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    event_type: str
    resource_type: str
    resource_id: str | None
    actor_user_id: uuid.UUID | None
    metadata: dict[str, object]
    created_at: datetime


class PaginatedAuditEventsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AuditEventResponse]
    page: int
    page_size: int
    total_items: int
