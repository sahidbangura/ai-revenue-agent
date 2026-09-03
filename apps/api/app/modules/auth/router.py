"""Authentication routes."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app.modules.auth.cookies import clear_auth_cookies, set_auth_cookies
from app.modules.auth.dependencies import (
    AuthServiceDep,
    CorrelationIdDep,
    CurrentUserDep,
    DbSessionDep,
    SettingsDep,
)
from app.modules.auth.schemas import (
    CurrentUserResponse,
    LoginRequest,
    MembershipSummaryResponse,
    RegisterRequest,
    UserProfileResponse,
)
from app.modules.organizations.repository import MembershipRepository, OrganizationRepository

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_profile(user) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        status=user.status,
        email_verified_at=user.email_verified_at,
    )


@router.post("/register", response_model=CurrentUserResponse)
async def register(
    payload: RegisterRequest,
    response: Response,
    request: Request,
    correlation_id: CorrelationIdDep,
    auth_service: AuthServiceDep,
    settings: SettingsDep,
    session: DbSessionDep,
) -> CurrentUserResponse:
    result = await auth_service.register(
        email=str(payload.email),
        password=payload.password,
        display_name=payload.display_name,
        organization_name=payload.organization_name,
        correlation_id=correlation_id,
    )
    set_auth_cookies(
        response,
        settings=settings,
        access_token=result.access_token,
        access_expires_at=result.access_expires_at,
        refresh_token=result.refresh_token,
        csrf_token=result.csrf_token,
    )
    memberships = await _membership_summaries(session, result.user.id)
    return CurrentUserResponse(user=_user_profile(result.user), memberships=memberships)


@router.post("/login", response_model=CurrentUserResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    request: Request,
    correlation_id: CorrelationIdDep,
    auth_service: AuthServiceDep,
    settings: SettingsDep,
    session: DbSessionDep,
) -> CurrentUserResponse:
    result = await auth_service.login(
        email=str(payload.email),
        password=payload.password,
        correlation_id=correlation_id,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    set_auth_cookies(
        response,
        settings=settings,
        access_token=result.access_token,
        access_expires_at=result.access_expires_at,
        refresh_token=result.refresh_token,
        csrf_token=result.csrf_token,
    )
    memberships = await _membership_summaries(session, result.user.id)
    return CurrentUserResponse(user=_user_profile(result.user), memberships=memberships)


@router.post("/refresh", response_model=CurrentUserResponse)
async def refresh_session(
    request: Request,
    response: Response,
    correlation_id: CorrelationIdDep,
    auth_service: AuthServiceDep,
    settings: SettingsDep,
    session: DbSessionDep,
) -> CurrentUserResponse:
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    if not raw_refresh:
        from app.core.errors import AppError

        raise AppError(code="unauthenticated", message="Authentication required.", status_code=401)
    result = await auth_service.refresh(
        raw_refresh_token=raw_refresh,
        correlation_id=correlation_id,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    set_auth_cookies(
        response,
        settings=settings,
        access_token=result.access_token,
        access_expires_at=result.access_expires_at,
        refresh_token=result.refresh_token,
        csrf_token=result.csrf_token,
    )
    memberships = await _membership_summaries(session, result.user.id)
    return CurrentUserResponse(user=_user_profile(result.user), memberships=memberships)


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    response: Response,
    correlation_id: CorrelationIdDep,
    auth_service: AuthServiceDep,
    settings: SettingsDep,
    current_user: CurrentUserDep,
) -> Response:
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    await auth_service.logout(
        raw_refresh_token=raw_refresh,
        correlation_id=correlation_id,
        actor_user_id=current_user.id,
    )
    clear_auth_cookies(response, settings=settings)
    return Response(status_code=204)


@router.get("/me", response_model=CurrentUserResponse)
async def current_user(
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> CurrentUserResponse:
    memberships = await _membership_summaries(session, current_user.id)
    return CurrentUserResponse(user=_user_profile(current_user), memberships=memberships)


async def _membership_summaries(session, user_id) -> list[MembershipSummaryResponse]:
    memberships = await MembershipRepository(session).list_active_for_user(user_id)
    org_repo = OrganizationRepository(session)
    summaries: list[MembershipSummaryResponse] = []
    for membership in memberships:
        organization = await org_repo.get_by_id(membership.organization_id)
        if organization is None:
            continue
        summaries.append(
            MembershipSummaryResponse(
                id=membership.id,
                organization_id=organization.id,
                organization_name=organization.name,
                organization_slug=organization.slug,
                role=membership.role,
                status=membership.status,
            )
        )
    return summaries
