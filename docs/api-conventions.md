# API Conventions — Revenue Agent Platform

## Base URL & Versioning

| Environment | Base URL |
|-------------|----------|
| Local | `http://localhost:8000` |
| Staging | `https://api.staging.revenue-agent.example` |
| Production | `https://api.revenue-agent.example` |

All tenant API routes are prefixed:

```
/api/v1/{resource}
```

**Versioning policy:**

- URL path versioning (`v1`, `v2`)
- Breaking changes require new major version
- Deprecation notice minimum 90 days for production
- OpenAPI spec published at `/api/v1/openapi.json`

## REST Conventions

| Method | Usage |
|--------|-------|
| GET | Read; idempotent |
| POST | Create or actions |
| PATCH | Partial update |
| PUT | Full replace (rare) |
| DELETE | Soft-delete where supported |

**Resource naming:**

- Plural nouns: `/leads`, `/appointments`
- Nested only for strong containment: `/conversations/{id}/messages`
- Actions as sub-resources: `/approvals/{id}/decide`

**Examples:**

```
GET    /api/v1/leads?status=qualifying&page=1
POST   /api/v1/leads
GET    /api/v1/leads/{lead_id}
PATCH  /api/v1/leads/{lead_id}
POST   /api/v1/webhooks/leads/{integration_id}
POST   /api/v1/webhooks/sms/twilio
POST   /api/v1/approvals/{id}/decide
```

## Authentication Assumptions

### Dashboard / User API

- **Portfolio MVP (P2):** Local email/password auth behind `AuthProvider` abstraction (not production-ready)
- **Transport:** HttpOnly cookies for access (`rap_access`) and refresh (`rap_refresh`) tokens; readable CSRF cookie (`rap_csrf`) plus `X-CSRF-Token` header on `POST`, `PATCH`, `PUT`, `DELETE`
- **Browser client:** Next.js rewrites `/api/v1/*` to FastAPI; frontend uses `fetch(..., { credentials: "include" })`
- **Production:** Amazon Cognito tokens (Bearer JWT) — migration path via `AuthProvider`
- Optional Bearer JWT may be supported for non-browser clients later; browser MVP does **not** store refresh tokens in `localStorage`
- Token validated on every request; claims do **not** include trusted `organization_id` alone—membership resolved server-side

### Organization Context

- **Portfolio MVP:** Organization selected via URL path: `/api/v1/organizations/{organization_slug}/...`
- Server resolves organization by slug, verifies active membership, and constructs `TenantContext`
- Do **not** trust `organization_id` from request body or query for authorization
- Cross-tenant resource access returns **404**; missing permission within org returns **403**; missing auth returns **401**
- Header `X-Organization-Id` is deferred; path-based tenant selection is the MVP mechanism

### Webhooks

- No Bearer auth; use signature verification
- Lead webhooks: `X-Signature` HMAC-SHA256 of raw body with integration secret
- Twilio: `X-Twilio-Signature` validation

### System / Internal

- Service account credentials for workers (mTLS or signed internal token—TBD at implementation)

## Request Validation

- All bodies validated with Pydantic v2 models
- Reject unknown fields (`model_config = extra=forbid`)
- Return `422` with field-level errors
- Phone numbers normalized to E.164 on ingest
- UUIDs in path parameters validated

## Error Format

RFC 7807-inspired JSON:

```json
{
  "error": {
    "code": "lead_not_found",
    "message": "Lead not found.",
    "details": {},
    "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### Standard HTTP Status Codes

| Code | Usage |
|------|-------|
| 200 | Success |
| 201 | Created |
| 204 | No content (delete) |
| 400 | Bad request / validation |
| 401 | Unauthenticated |
| 403 | Forbidden (role or org) |
| 404 | Resource not found (including cross-tenant disguise) |
| 409 | Conflict (duplicate, invalid state transition) |
| 422 | Validation error |
| 429 | Rate limited |
| 500 | Internal error |
| 503 | Service unavailable (retry) |

**Security:** Cross-tenant access returns `404`, not `403`, for resource-by-ID routes.

## Pagination

Cursor-based preferred for messages and audit logs; offset acceptable for MVP lists.

**Offset:**

```
GET /api/v1/leads?page=1&page_size=25
```

```json
{
  "items": [],
  "pagination": {
    "page": 1,
    "page_size": 25,
    "total_items": 142,
    "total_pages": 6
  }
}
```

**Cursor:**

```
GET /api/v1/messages?conversation_id=...&cursor=eyJ...&limit=50
```

```json
{
  "items": [],
  "pagination": {
    "next_cursor": "eyJ...",
    "has_more": true
  }
}
```

Default `page_size` / `limit`: 25; max: 100.

## Sorting & Filtering

```
GET /api/v1/leads?status=qualifying,qualified&sort=-created_at
```

- Filter params documented per resource
- Sort whitelist only (`created_at`, `updated_at`, `status`)

## Idempotency

### Inbound Webhooks

- Store provider event ID; duplicate → `200 OK` with same body
- Lead form: client sends `Idempotency-Key` header (UUID)

### Outbound Actions

```
POST /api/v1/conversations/{id}/messages
Idempotency-Key: 7c9e6679-7425-40de-944b-e07fc1f90ae7
```

- Same key + same org within 24h returns original response
- Agent tools use deterministic keys internally

## Correlation IDs

- Client may send `X-Correlation-Id` (UUID)
- Server generates if absent
- Returned in response header and error body
- Propagated to logs, agent runs, audit events, jobs

## Rate Limiting

| Scope | Limit (initial) |
|-------|-----------------|
| Authenticated API per user | 300 req/min |
| Webhook per integration | 1000 req/min |
| Login | 10 req/min per IP |

Response headers:

```
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 299
X-RateLimit-Reset: 1719000000
Retry-After: 60
```

## Webhook Conventions

### Lead Ingestion Webhook

```
POST /api/v1/webhooks/leads/{integration_id}
Content-Type: application/json
X-Signature: sha256=...
Idempotency-Key: optional
```

**Payload (example):**

```json
{
  "external_id": "form-123",
  "contact": {
    "name": "Jane Doe",
    "phone": "+15551234567",
    "email": "jane@example.com"
  },
  "message": "Need AC repair",
  "metadata": {
    "source_url": "https://example.com/contact"
  }
}
```

**Response:** `201` with `lead_id` or `200` if duplicate.

### SMS Provider Webhook (Twilio)

```
POST /api/v1/webhooks/sms/twilio
X-Twilio-Signature: ...
```

- Respond quickly (< 500ms); process async in worker
- Return empty TwiML or 200 with no body per provider spec

### Webhook Processing Status

Internal model exposes: `received`, `processing`, `completed`, `failed`.

## Timestamps

- All API timestamps ISO 8601 UTC: `2026-07-20T19:58:00Z`
- Client displays in local timezone

## CORS (Dashboard)

- Allow frontend origin only
- Credentials included for cookie auth if used

## OpenAPI & Client Generation

- FastAPI auto-generates OpenAPI 3.1
- TypeScript client generated for frontend (optional phase 2)

## Related Documents

- Authorization: `docs/authorization-matrix.md`
- Security: `docs/security-threat-model.md`
- Failure recovery: `docs/failure-recovery.md`
