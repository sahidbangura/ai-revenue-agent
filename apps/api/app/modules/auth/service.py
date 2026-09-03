"""Authentication and registration service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.rate_limit import get_login_rate_limiter
from app.core.security import (
    generate_refresh_token,
    hash_password,
    hash_token,
    slugify,
    validate_password_strength,
)
from app.modules.audit.service import AuditService
from app.modules.auth.enums import OrganizationRole, UserStatus
from app.modules.auth.local_provider import LocalAuthProvider
from app.modules.auth.repository import RefreshSessionRepository
from app.modules.auth.tokens import create_access_token
from app.modules.organizations.repository import MembershipRepository, OrganizationRepository
from app.modules.users.models import User
from app.modules.users.repository import UserRepository


@dataclass(frozen=True, slots=True)
class AuthSessionResult:
    """Result of a successful authentication action."""

    user: User
    access_token: str
    access_expires_at: datetime
    refresh_token: str
    csrf_token: str


class AuthService:
    """Authentication flows for portfolio MVP."""

    GENERIC_LOGIN_FAILURE = "Invalid email or password."

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.users = UserRepository(session)
        self.organizations = OrganizationRepository(session)
        self.memberships = MembershipRepository(session)
        self.refresh_sessions = RefreshSessionRepository(session)
        self.audit = AuditService(session)
        self.auth_provider = LocalAuthProvider(session)
        self.rate_limiter = get_login_rate_limiter(
            max_attempts=settings.login_rate_limit_attempts,
            window_seconds=settings.login_rate_limit_window_seconds,
        )

    async def register(
        self,
        *,
        email: str,
        password: str,
        display_name: str,
        organization_name: str,
        correlation_id: str,
    ) -> AuthSessionResult:
        try:
            validate_password_strength(password)
        except ValueError as exc:
            raise AppError(
                code="validation_error",
                message=str(exc),
                status_code=422,
            ) from exc

        existing = await self.users.get_by_normalized_email(email)
        if existing is not None:
            raise AppError(
                code="duplicate_email",
                message="An account with this email already exists.",
                status_code=409,
            )

        slug = await self._generate_unique_slug(organization_name)
        user = await self.users.create(
            email=email,
            password_hash=hash_password(password),
            display_name=display_name,
        )
        organization = await self.organizations.create(name=organization_name, slug=slug)
        await self.memberships.create(
            user_id=user.id,
            organization_id=organization.id,
            role=OrganizationRole.OWNER,
        )
        await self.audit.record(
            event_type="user.registered",
            resource_type="user",
            resource_id=str(user.id),
            actor_user_id=user.id,
            organization_id=organization.id,
            request_correlation_id=correlation_id,
            metadata={"email": user.email, "organization_slug": organization.slug},
        )
        return await self._issue_session(
            user=user,
            correlation_id=correlation_id,
            audit_event="auth.login_succeeded",
        )

    async def login(
        self,
        *,
        email: str,
        password: str,
        correlation_id: str,
        user_agent: str | None,
        ip_address: str | None,
    ) -> AuthSessionResult:
        normalized = email.strip().lower()
        if not self.rate_limiter.check_allowed(normalized):
            raise AppError(
                code="rate_limited",
                message="Too many login attempts. Try again later.",
                status_code=429,
            )

        identity = await self.auth_provider.authenticate(email=email, password=password)
        if identity is None:
            self.rate_limiter.record_failure(normalized)
            await self.audit.record(
                event_type="auth.login_failed",
                resource_type="user",
                request_correlation_id=correlation_id,
                metadata={"email": normalized},
            )
            raise AppError(
                code="invalid_credentials",
                message=self.GENERIC_LOGIN_FAILURE,
                status_code=401,
            )

        if identity.user.status == UserStatus.DISABLED:
            raise AppError(
                code="invalid_credentials",
                message=self.GENERIC_LOGIN_FAILURE,
                status_code=401,
            )

        self.rate_limiter.reset(normalized)
        result = await self._issue_session(
            user=identity.user,
            correlation_id=correlation_id,
            audit_event="auth.login_succeeded",
            user_agent=user_agent,
            ip_address=ip_address,
        )
        return result

    async def refresh(
        self,
        *,
        raw_refresh_token: str,
        correlation_id: str,
        user_agent: str | None,
        ip_address: str | None,
    ) -> AuthSessionResult:
        token_hash = hash_token(raw_refresh_token)
        session = await self.refresh_sessions.get_by_token_hash(token_hash)
        now = datetime.now(UTC)

        if session is None:
            raise AppError(
                code="unauthenticated", message="Invalid refresh token.", status_code=401
            )

        if session.revoked_at is not None:
            await self.refresh_sessions.revoke_family(session.family_id)
            await self.audit.record(
                event_type="auth.refresh_reuse_detected",
                resource_type="refresh_session",
                resource_id=str(session.id),
                actor_user_id=session.user_id,
                request_correlation_id=correlation_id,
            )
            raise AppError(
                code="unauthenticated", message="Invalid refresh token.", status_code=401
            )

        if session.expires_at <= now:
            await self.refresh_sessions.revoke(session)
            raise AppError(
                code="unauthenticated", message="Refresh token expired.", status_code=401
            )

        user = await self.users.get_by_id(session.user_id)
        if user is None or user.status != UserStatus.ACTIVE:
            raise AppError(
                code="unauthenticated", message="Invalid refresh token.", status_code=401
            )

        new_raw = generate_refresh_token()
        new_session = await self.refresh_sessions.create(
            user_id=user.id,
            token_hash=hash_token(new_raw),
            family_id=session.family_id,
            expires_at=now + timedelta(days=self.settings.refresh_token_expire_days),
            user_agent=user_agent,
            ip_address=ip_address,
        )
        await self.refresh_sessions.revoke(session, replaced_by_id=new_session.id)
        await self.refresh_sessions.touch(new_session)

        access_token, access_expires_at = create_access_token(
            user_id=user.id,
            settings=self.settings,
        )
        await self.audit.record(
            event_type="auth.token_refreshed",
            resource_type="user",
            resource_id=str(user.id),
            actor_user_id=user.id,
            request_correlation_id=correlation_id,
        )
        return AuthSessionResult(
            user=user,
            access_token=access_token,
            access_expires_at=access_expires_at,
            refresh_token=new_raw,
            csrf_token=self._new_csrf_token(),
        )

    async def logout(
        self,
        *,
        raw_refresh_token: str | None,
        correlation_id: str,
        actor_user_id: uuid.UUID | None,
    ) -> None:
        if raw_refresh_token:
            session = await self.refresh_sessions.get_by_token_hash(hash_token(raw_refresh_token))
            if session is not None and session.revoked_at is None:
                await self.refresh_sessions.revoke(session)
        await self.audit.record(
            event_type="auth.logout",
            resource_type="user",
            resource_id=str(actor_user_id) if actor_user_id else None,
            actor_user_id=actor_user_id,
            request_correlation_id=correlation_id,
        )

    async def get_current_user(self, user_id: uuid.UUID) -> User:
        user = await self.users.get_by_id(user_id)
        if user is None or user.status != UserStatus.ACTIVE:
            raise AppError(
                code="unauthenticated", message="Authentication required.", status_code=401
            )
        return user

    async def _issue_session(
        self,
        *,
        user: User,
        correlation_id: str,
        audit_event: str,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> AuthSessionResult:
        now = datetime.now(UTC)
        raw_refresh = generate_refresh_token()
        family_id = uuid.uuid4()
        await self.refresh_sessions.create(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            family_id=family_id,
            expires_at=now + timedelta(days=self.settings.refresh_token_expire_days),
            user_agent=user_agent,
            ip_address=ip_address,
        )
        access_token, access_expires_at = create_access_token(
            user_id=user.id,
            settings=self.settings,
        )
        await self.audit.record(
            event_type=audit_event,
            resource_type="user",
            resource_id=str(user.id),
            actor_user_id=user.id,
            request_correlation_id=correlation_id,
        )
        return AuthSessionResult(
            user=user,
            access_token=access_token,
            access_expires_at=access_expires_at,
            refresh_token=raw_refresh,
            csrf_token=self._new_csrf_token(),
        )

    async def _generate_unique_slug(self, organization_name: str) -> str:
        base = slugify(organization_name)
        slug = base
        suffix = 1
        while await self.organizations.slug_exists(slug):
            suffix += 1
            slug = f"{base}-{suffix}"
        return slug

    def _new_csrf_token(self) -> str:
        from app.core.security import generate_csrf_token

        return generate_csrf_token()
