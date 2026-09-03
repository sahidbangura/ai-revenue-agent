"""FastAPI dependencies for authentication and tenant context."""

from __future__ import annotations

from typing import Annotated

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.deps import get_correlation_id_dep, get_db
from app.core.errors import AppError
from app.core.tenant import TenantContext
from app.modules.auth.enums import Permission
from app.modules.auth.service import AuthService
from app.modules.auth.tokens import AccessTokenError, decode_access_token
from app.modules.organizations.service import OrganizationService
from app.modules.users.models import User


async def get_settings_dep() -> Settings:
    return get_settings()


async def get_auth_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings_dep)],
) -> AuthService:
    return AuthService(session, settings)


async def get_organization_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> OrganizationService:
    return OrganizationService(session)


def _extract_access_token(
    request: Request,
    settings: Settings,
    access_cookie: str | None,
) -> str:
    if access_cookie:
        return access_cookie
    authorization = request.headers.get("Authorization")
    if authorization and authorization.startswith("Bearer "):
        return authorization.removeprefix("Bearer ").strip()
    raise AppError(code="unauthenticated", message="Authentication required.", status_code=401)


async def get_current_user(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings_dep)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    access_cookie: Annotated[str | None, Cookie(alias="rap_access")] = None,
) -> User:
    token = _extract_access_token(request, settings, access_cookie)
    try:
        user_id = decode_access_token(token, settings)
    except AccessTokenError as exc:
        raise AppError(
            code="unauthenticated",
            message="Authentication required.",
            status_code=401,
        ) from exc
    return await auth_service.get_current_user(user_id)


async def get_tenant_context(
    organization_slug: str,
    current_user: Annotated[User, Depends(get_current_user)],
    org_service: Annotated[OrganizationService, Depends(get_organization_service)],
) -> TenantContext:
    return await org_service.resolve_tenant_context(
        user_id=current_user.id,
        organization_slug=organization_slug,
    )


def require_permission(permission: Permission):
    async def _dependency(
        tenant: Annotated[TenantContext, Depends(get_tenant_context)],
    ) -> TenantContext:
        tenant.require(permission)
        return tenant

    return _dependency


async def verify_csrf(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings_dep)],
    csrf_header: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
    csrf_cookie: Annotated[str | None, Cookie(alias="rap_csrf")] = None,
) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    exempt_paths = {
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
    }
    if request.url.path in exempt_paths:
        return
    if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
        raise AppError(code="csrf_failed", message="CSRF validation failed.", status_code=403)


CurrentUserDep = Annotated[User, Depends(get_current_user)]
TenantContextDep = Annotated[TenantContext, Depends(get_tenant_context)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id_dep)]
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
OrganizationServiceDep = Annotated[OrganizationService, Depends(get_organization_service)]
DbSessionDep = Annotated[AsyncSession, Depends(get_db)]
