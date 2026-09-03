"""Auth and tenant integration test helpers."""

from __future__ import annotations

from httpx import AsyncClient

REGISTER_PAYLOAD = {
    "email": "owner@example.com",
    "password": "SecurePass123",
    "display_name": "Owner User",
    "organization_name": "Acme HVAC",
}


async def register_owner(client: AsyncClient, *, email: str = "owner@example.com") -> dict:
    payload = {**REGISTER_PAYLOAD, "email": email}
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def csrf_headers(client: AsyncClient) -> dict[str, str]:
    token = client.cookies.get("rap_csrf")
    assert token is not None
    return {"X-CSRF-Token": token}


async def login_user(client: AsyncClient, *, email: str, password: str = "SecurePass123") -> dict:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()
