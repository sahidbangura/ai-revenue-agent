# Security Threat Model — Revenue Agent Platform

## Scope

This document covers the MVP modular monolith: Next.js dashboard, FastAPI API, PostgreSQL, SMS webhooks, AI provider calls, and background workers. Production AWS controls are noted where they extend MVP mitigations.

## Assets

| Asset | Sensitivity | Impact if Compromised |
|-------|-------------|------------------------|
| Customer PII (names, phones, addresses) | High | Privacy breach, regulatory exposure |
| Conversation content | High | Reputation damage, legal discovery |
| Organization business settings & policies | Medium | Misleading customers, fraud |
| Integration credentials (SMS, calendar, AI keys) | Critical | Account takeover, cost abuse |
| Audit logs | High | Compliance failure, undetected tampering |
| Agent prompts and tool configurations | Medium | Policy bypass, prompt injection amplification |
| Authentication tokens / sessions | Critical | Account and tenant access |
| Webhook signing secrets | High | Forged leads, spam, cost attacks |

## Trust Boundaries

```mermaid
flowchart TB
    subgraph untrusted [Untrusted]
        Browser[Browser Client]
        CustomerSMS[Customer Phone/SMS]
        Website[Customer Website Forms]
        LLM[External LLM Provider]
    end

    subgraph semitrusted [Verified External]
        SMSProvider[SMS Provider Webhooks]
    end

    subgraph trusted [Trusted Platform]
        API[FastAPI Backend]
        Worker[Workers]
        DB[(PostgreSQL)]
    end

    Browser -->|HTTPS + Auth| API
    Website -->|Signed Webhook| API
    CustomerSMS --> SMSProvider -->|Signed Webhook| API
    API -->|Allowlisted Tools Only| DB
    API -->|Prompt + Context| LLM
    LLM -.->|No Direct Access| DB
```

## Threat Actors

| Actor | Motivation | Capability |
|-------|------------|------------|
| Anonymous internet attacker | Disruption, scraping | Low–medium |
| Malicious customer (SMS) | Free service, prompt injection | Medium |
| Compromised tenant user | Data exfiltration, sabotage | Medium |
| Compromised tenant admin | Cross-resource abuse within org | Medium |
| External integrator | Webhook abuse | Medium |
| Insider (platform staff) | Support abuse | High (controlled by policy) |
| LLM adversarial input | Indirect via user messages | Medium |

## STRIDE Analysis

### Spoofing

| Threat | Mitigation |
|--------|------------|
| Forged webhooks | HMAC signature verification, timestamp tolerance, replay idempotency store |
| Session hijacking | HttpOnly secure cookies or short-lived JWT + refresh rotation; Cognito in production |
| SMS sender spoofing | Accept inbound only from provider-verified webhooks; validate `To`/`From` mapping |

### Tampering

| Threat | Mitigation |
|--------|------------|
| Audit log modification | Append-only audit table; no UPDATE/DELETE permissions for app role |
| Lead/appointment unauthorized edits | RBAC + service-layer authorization; optimistic locking on critical records |
| Prompt/tool config tampering | Role-gated settings; audit on configuration changes |

### Repudiation

| Threat | Mitigation |
|--------|------------|
| Denial of agent action | Immutable `AuditEvent`, `AgentRun`, `ToolInvocation` records with correlation IDs |
| Denial of human approval | Store approver identity, timestamp, decision reason |

### Information Disclosure

| Threat | Mitigation |
|--------|------------|
| Cross-tenant data leak | Mandatory `organization_id` filters; integration tests; no client-supplied tenant trust |
| Sensitive data in logs | Redaction middleware; structured logging allowlist |
| LLM training leakage | Enterprise AI agreements; no PII in prompts beyond necessary minimum |
| Error message leakage | Generic external errors; detailed internal correlation IDs only |

### Denial of Service

| Threat | Mitigation |
|--------|------------|
| Webhook flood | Rate limits per org/IP; queue backpressure; WAF at edge (production) |
| SMS cost attack | Per-org daily caps; anomaly alerts; provider spend limits |
| Expensive agent loops | Max turns per conversation; token budgets; circuit breakers |
| DB connection exhaustion | Pool limits; query timeouts; pagination required |

### Elevation of Privilege

| Threat | Mitigation |
|--------|------------|
| Viewer → admin via API bug | Authorization matrix enforced in service layer; forbidden integration tests |
| Agent tool privilege escalation | Tools run as service account with least privilege; no generic SQL/HTTP tools |
| IDOR on leads/conversations | Resource IDs scoped by org in every query |

## Cross-Tenant Access

**Primary risk:** Missing `organization_id` filter or trusting client header.

**Controls:**

1. Resolve tenant from authenticated membership only.
2. Repository pattern rejects queries without org scope.
3. Automated tests: user A cannot access org B resources by UUID guessing.
4. Admin cross-tenant access requires break-glass role with separate audit.

## Prompt Injection

**Attack:** Customer SMS instructs model to ignore policies, exfiltrate data, or call unauthorized tools.

**Mitigations:**

1. System prompts separate from user content with delimiter boundaries.
2. Tool allowlist only; no free-form tool names from model output.
3. Tool arguments validated against JSON Schema; reject unknown fields.
4. Business facts only from structured retrieval tools—not model memory.
5. Escalate on jailbreak patterns, policy conflicts, or low confidence.
6. Never include secrets, other tenants' data, or raw webhook payloads in prompts.
7. Output filtering for disallowed content (pricing invention, medical/legal advice beyond scope).

## Tool Abuse

| Risk | Mitigation |
|------|------------|
| Model selects destructive tool | Read-only tools default; write tools require permission + often approval |
| Argument injection | Strict Pydantic schemas; enum constraints; numeric bounds |
| Tool chaining loops | Max invocations per agent run; timeout per run |
| Booking unavailable slots | Availability computed in deterministic service; tool cannot invent slots |

## Webhook Forgery

- Verify provider signature (Twilio `X-Twilio-Signature`, custom HMAC for lead forms).
- Reject requests outside clock skew window (±5 minutes).
- Store `WebhookEvent` with unique `(organization_id, provider_event_id)`.
- Return 200 on duplicate idempotent replay to stop retries.

## OAuth Token Theft (Future Calendar Integrations)

- Encrypt tokens at rest (KMS in production).
- Refresh token rotation; scope minimization.
- Per-connection audit on token use.
- Revoke on suspicious activity.

## Refresh Token Reuse (P2 Local Auth)

- Refresh tokens stored as **hashes only** in `refresh_sessions`; plaintext never persisted or logged.
- Rotation on every refresh; previous token revoked and linked via `replaced_by_id`.
- Confirmed reuse of a revoked token revokes the entire token **family** and emits `auth.refresh_reuse_detected`.
- Access tokens are short-lived (default 15 minutes).
- Disabled users and inactive memberships cannot authenticate or refresh.

## CSRF (Cookie-Based Auth)

- State-changing API requests require matching `rap_csrf` cookie and `X-CSRF-Token` header (double-submit pattern).
- Cookies use `SameSite=Lax` locally; production should enable `Secure` and tighten CORS origins.
- Next.js same-origin `/api/v1` rewrite keeps cookies off JavaScript-accessible storage.

## Sensitive Logging

**Never log:** API keys, webhook secrets, full SMS bodies in production debug, OAuth tokens, password hashes, access tokens, refresh tokens, authorization headers.

**Redact:** Phone numbers (last 4), addresses (city/state only in info logs), full message content at INFO level (DEBUG local only).

## Replay Attacks

- Idempotency keys on inbound webhooks and outbound SMS.
- Nonce or timestamp in signed lead form payloads.
- Approval decisions single-use tokens.

## Denial of Service (Operational)

See rate-limiting in `docs/api-conventions.md` and job backpressure in `docs/failure-recovery.md`.

## Security Testing Requirements

- Cross-tenant authorization test suite (mandatory on every PR touching data access).
- Prompt-injection regression set (see `docs/evaluation-strategy.md`).
- Webhook signature verification unit tests.
- Secret scanning in CI (gitleaks or equivalent).

## Open Security Decisions

1. MFA requirement for owner/admin roles at launch?
2. Data retention period for messages and audit (default 7 years vs. configurable)?
3. Break-glass platform admin access model and customer notification policy?
