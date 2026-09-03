"""Authentication and tenant foundation tests."""

from __future__ import annotations

import pytest
from app.core.security import hash_password, verify_password
from app.modules.audit.sanitize import sanitize_audit_metadata
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from tests.helpers import REGISTER_PAYLOAD, csrf_headers, login_user, register_owner


@pytest.mark.asyncio
async def test_register_creates_user_organization_and_owner_membership(
    db_client: AsyncClient,
) -> None:
    payload = await register_owner(db_client)
    assert payload["user"]["email"] == "owner@example.com"
    assert len(payload["memberships"]) == 1
    assert payload["memberships"][0]["role"] == "owner"
    assert payload["memberships"][0]["organization_slug"]


@pytest.mark.asyncio
async def test_duplicate_email_rejected(db_client: AsyncClient) -> None:
    await register_owner(db_client)
    response = await db_client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)
    assert response.status_code == 409


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("SecurePass123")
    assert hashed != "SecurePass123"
    assert verify_password("SecurePass123", hashed)
    assert not verify_password("WrongPass123", hashed)


@pytest.mark.asyncio
async def test_login_success(db_client: AsyncClient) -> None:
    await register_owner(db_client)
    db_client.cookies.clear()
    payload = await login_user(db_client, email="owner@example.com")
    assert payload["user"]["email"] == "owner@example.com"


@pytest.mark.asyncio
async def test_login_failure_is_generic(db_client: AsyncClient) -> None:
    await register_owner(db_client)
    db_client.cookies.clear()
    response = await db_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "WrongPass123"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password."


@pytest.mark.asyncio
async def test_disabled_user_login_rejected(db_client: AsyncClient, db_engine) -> None:
    await register_owner(db_client, email="disabled@example.com")
    from app.modules.auth.enums import UserStatus
    from app.modules.users.models import User
    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import async_sessionmaker

    session_factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        user = await session.scalar(
            select(User).where(User.normalized_email == "disabled@example.com")
        )
        assert user is not None
        user.status = UserStatus.DISABLED
        await session.commit()

    db_client.cookies.clear()
    response = await db_client.post(
        "/api/v1/auth/login",
        json={"email": "disabled@example.com", "password": "SecurePass123"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_current_user_excludes_sensitive_fields(db_client: AsyncClient) -> None:
    await register_owner(db_client)
    response = await db_client.get("/api/v1/auth/me")
    body = response.json()
    assert "password_hash" not in body["user"]
    assert "refresh_token" not in body


@pytest.mark.asyncio
async def test_refresh_rotation(db_client: AsyncClient) -> None:
    await register_owner(db_client)
    old_refresh = db_client.cookies.get("rap_refresh")
    response = await db_client.post("/api/v1/auth/refresh")
    assert response.status_code == 200
    assert db_client.cookies.get("rap_refresh") != old_refresh


@pytest.mark.asyncio
async def test_revoked_refresh_token_rejected(db_client: AsyncClient) -> None:
    await register_owner(db_client)
    old_refresh = db_client.cookies.get("rap_refresh")
    await db_client.post("/api/v1/auth/refresh")
    db_client.cookies.set("rap_refresh", old_refresh)
    response = await db_client.post("/api/v1/auth/refresh")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_refresh(db_client: AsyncClient) -> None:
    await register_owner(db_client)
    refresh = db_client.cookies.get("rap_refresh")
    headers = csrf_headers(db_client)
    response = await db_client.post("/api/v1/auth/logout", headers=headers)
    assert response.status_code == 204
    db_client.cookies.set("rap_refresh", refresh)
    refresh_response = await db_client.post("/api/v1/auth/refresh")
    assert refresh_response.status_code == 401


@pytest.mark.asyncio
async def test_tenant_b_cannot_access_tenant_a(db_client: AsyncClient) -> None:
    await register_owner(db_client, email="owner-a@example.com")
    slug_a = (await db_client.get("/api/v1/auth/me")).json()["memberships"][0]["organization_slug"]

    db_client.cookies.clear()
    await register_owner(db_client, email="owner-b@example.com")

    response = await db_client.get(f"/api/v1/organizations/{slug_a}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_viewer_cannot_update_organization(db_client: AsyncClient) -> None:
    await register_owner(db_client, email="owner@example.com")
    slug = (await db_client.get("/api/v1/auth/me")).json()["memberships"][0]["organization_slug"]

    await register_owner(db_client, email="viewer@example.com")
    db_client.cookies.clear()
    await login_user(db_client, email="owner@example.com")
    owner_headers = csrf_headers(db_client)
    await db_client.post(
        f"/api/v1/organizations/{slug}/memberships",
        headers=owner_headers,
        json={"email": "viewer@example.com", "role": "viewer"},
    )

    db_client.cookies.clear()
    await login_user(db_client, email="viewer@example.com")
    viewer_headers = csrf_headers(db_client)
    response = await db_client.patch(
        f"/api/v1/organizations/{slug}",
        headers=viewer_headers,
        json={"name": "Renamed"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_administrator_cannot_assign_owner(db_client: AsyncClient) -> None:
    await register_owner(db_client, email="owner@example.com")
    slug = (await db_client.get("/api/v1/auth/me")).json()["memberships"][0]["organization_slug"]

    await register_owner(db_client, email="admin@example.com")
    db_client.cookies.clear()
    await login_user(db_client, email="owner@example.com")
    owner_headers = csrf_headers(db_client)
    await db_client.post(
        f"/api/v1/organizations/{slug}/memberships",
        headers=owner_headers,
        json={"email": "admin@example.com", "role": "administrator"},
    )

    await register_owner(db_client, email="target@example.com")
    db_client.cookies.clear()
    await login_user(db_client, email="admin@example.com")
    admin_headers = csrf_headers(db_client)
    response = await db_client.post(
        f"/api/v1/organizations/{slug}/memberships",
        headers=admin_headers,
        json={"email": "target@example.com", "role": "owner"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_last_owner_cannot_be_deactivated(db_client: AsyncClient) -> None:
    payload = await register_owner(db_client)
    slug = payload["memberships"][0]["organization_slug"]
    membership_id = payload["memberships"][0]["id"]
    headers = csrf_headers(db_client)
    response = await db_client.post(
        f"/api/v1/organizations/{slug}/memberships/{membership_id}/deactivate",
        headers=headers,
    )
    assert response.status_code == 409


def test_audit_metadata_redaction() -> None:
    metadata = sanitize_audit_metadata(
        {
            "password": "secret",
            "authorization": "Bearer abc",
            "note": "safe",
        }
    )
    assert "password" not in metadata
    assert "authorization" not in metadata
    assert metadata["note"] == "safe"


@pytest.mark.asyncio
async def test_unauthenticated_requests_return_401(db_client: AsyncClient) -> None:
    response = await db_client.get("/api/v1/auth/me")
    assert response.status_code == 401
