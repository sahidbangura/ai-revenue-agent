"""Organization and membership database models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.auth.enums import MembershipStatus, OrganizationRole, OrganizationStatus

if TYPE_CHECKING:
    from app.modules.users.models import User


class Organization(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Tenant organization."""

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    status: Mapped[OrganizationStatus] = mapped_column(
        String(32), nullable=False, default=OrganizationStatus.ACTIVE
    )

    memberships: Mapped[list[Membership]] = relationship(back_populates="organization")


class Membership(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """User membership within an organization."""

    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "organization_id", name="uq_memberships_user_id_organization_id"
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    role: Mapped[OrganizationRole] = mapped_column(String(32), nullable=False)
    status: Mapped[MembershipStatus] = mapped_column(
        String(32), nullable=False, default=MembershipStatus.ACTIVE
    )

    user: Mapped[User] = relationship(back_populates="memberships")
    organization: Mapped[Organization] = relationship(back_populates="memberships")
