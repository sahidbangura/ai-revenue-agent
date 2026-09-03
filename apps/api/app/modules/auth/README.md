# Auth module

Authentication and tenant membership resolution.

Planned layers:
- `schemas.py` — login/register tokens
- `service.py` — email/password auth behind `AuthProvider` interface
- `providers/` — local JWT auth (P2), Cognito adapter (production)
- `middleware.py` — session/token validation, `TenantContext` injection

Rules:
- Never trust client-supplied `organization_id`
- Derive tenant access from authenticated membership
