# AGENTS.md — Revenue Agent Platform

Permanent instructions for AI coding assistants working in this repository.

## Project Summary

Revenue Agent Platform is a **multi-tenant SMS-first AI revenue recovery SaaS** for home-service businesses. MVP is a **modular monolith**: Next.js dashboard + FastAPI backend + PostgreSQL. Voice calling is **not** in scope.

Read planning docs in `docs/` before implementing features.

## Architecture Rules

1. **Modular monolith only** — No microservices, no premature service extraction.
2. **Module boundaries** — Backend modules: `auth`, `organizations`, `locations`, `users`, `leads`, `contacts`, `conversations`, `messaging`, `qualification`, `scheduling`, `knowledge`, `agents`, `approvals`, `escalations`, `integrations`, `audit`, `usage`. Cross-module access via service interfaces only.
3. **Thin routers** — FastAPI routes validate input, resolve tenant context, delegate to services. No business logic in routers.
4. **Service layer owns business logic** — All rules for qualification, booking, escalation live in deterministic service code.
5. **AI provider abstraction** — Use `AiProvider` interface; no direct Bedrock/OpenAI SDK calls outside `ai/` adapters.
6. **No LLM database access** — Models never receive DB credentials or raw SQL capability.
7. **Tool-gated agent actions** — Agent may only act through registered tools with typed schemas.
8. **Frontend does not call LLMs** for agent workflows.

## Tenant Isolation Rules

1. Every tenant-owned table includes `organization_id`.
2. **Never trust** `organization_id` from request body or query alone.
3. Derive tenant from authenticated **Membership** in auth middleware → `TenantContext`.
4. Every repository query on tenant data MUST filter by `organization_id`.
5. Cross-tenant resource access returns **404** (not 403) for ID-based routes.
6. Webhooks resolve org via verified integration connection, not client-supplied org fields.
7. Agent tools receive org scope from orchestrator; tools MUST NOT accept org ID from model-generated arguments.

## Security Requirements

1. Enforce authorization in **service layer** — No implementation may bypass service-layer authorization.
2. Verify webhook signatures before processing.
3. Never commit secrets; use environment variables and `.env.example` as template only.
4. Redact PII in logs (phones, full message bodies at INFO level).
5. Idempotency for all inbound webhooks and outbound SMS.
6. Prompt-injection defenses: tool allowlist, schema validation, escalation on suspicion.
7. Append-only audit events for consequential actions.
8. Rate limiting on public and authenticated endpoints.

## Agent & Tool Requirements

Every new agent tool MUST have:

- Typed input/output schema (Pydantic / JSON Schema)
- Permission check aligned with `docs/authorization-matrix.md`
- Audit record on invocation
- Configured timeout
- Documented retry/idempotency policy
- Unit and integration tests

Tools MUST NOT: execute SQL, arbitrary HTTP, shell, or unscoped reads.

Default behavior: **read-only**; write tools require explicit design review.

## Endpoint Requirements

Every new API endpoint MUST include:

1. **Authentication** (except signed webhooks)
2. **Authorization** via service layer and role matrix
3. **Request validation** (Pydantic, forbid extra fields)
4. **Tests** — at minimum auth forbidden cases + happy path
5. **Audit considerations** — mutating operations emit `AuditEvent`
6. **Error handling** — use standard error format from `docs/api-conventions.md`
7. **Correlation ID** propagation

## Testing Requirements

- **Pytest** — backend services, tools, authorization, state machines
- **Vitest** — frontend utilities and components
- **Playwright** — critical dashboard E2E flows
- Cross-tenant leakage tests mandatory for any data access change
- Agent tests use **MockAiProvider** in CI by default
- See `docs/evaluation-strategy.md`

## Coding Conventions

### Python (Backend)

- Python 3.12+
- FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2
- Type hints on all public functions
- Async where I/O bound (HTTP, DB via async session if adopted)
- Structured logging (JSON) with `correlation_id`, `organization_id`

### TypeScript (Frontend)

- Next.js App Router, strict TypeScript
- Tailwind CSS for styling
- API client types aligned with OpenAPI
- No secrets in `NEXT_PUBLIC_*`

### Database

- Alembic migrations for all schema changes
- UUID primary keys
- Timestamps UTC

## Prohibited Behaviors

AI assistants MUST NOT:

- Implement voice/telephony features in MVP
- Give LLMs direct database or HTTP access
- Invent prices, discounts, services, or availability in agent responses
- Skip authorization checks "for simplicity"
- Log secrets or full PII
- Create microservices or new deployables without explicit instruction
- Bypass audit logging for mutating operations
- Trust client-supplied tenant identifiers
- Add dependencies without justification in PR/commit message
- Implement features marked as non-goals in `docs/product-requirements.md`

## Key Documents

| Document | Purpose |
|----------|---------|
| `docs/product-requirements.md` | What to build |
| `docs/system-architecture.md` | How components fit |
| `docs/domain-model.md` | Entities and state machines |
| `docs/authorization-matrix.md` | RBAC |
| `docs/agent-design.md` | Agent tools and policies |
| `docs/security-threat-model.md` | Threats and mitigations |
| `docs/api-conventions.md` | REST standards |
| `docs/engineering-decisions.md` | ADRs |
| `docs/mvp-roadmap.md` | Milestones |

## Implementation Status

**P1 complete:** Runnable monorepo scaffold (Next.js + FastAPI + Docker infrastructure).

**P2 complete:** Tenant and authentication foundation — users, organizations, memberships, RBAC, refresh-token rotation, audit events, cookie-based auth UI.

Next milestone: **P3 — Lead ingestion** (`docs/mvp-roadmap.md`).

## Before Submitting Changes

- [ ] Authorization enforced in service layer
- [ ] Tenant scope on all queries
- [ ] Tests added/updated
- [ ] Audit events for mutations
- [ ] No secrets in code or logs
- [ ] Docs updated if behavior/API changed
