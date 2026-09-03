# Engineering Decisions — Revenue Agent Platform

Architecture Decision Records (ADR) for foundational choices. Status: **Accepted** unless noted.

---

## ADR-001: Modular Monolith for MVP

**Status:** Accepted

**Context:** Team size is small; workflows span leads, SMS, agent, scheduling, and audit with strong consistency needs.

**Decision:** Build a single deployable FastAPI application with internal modules (leads, conversations, agents, etc.) rather than microservices.

**Consequences:**

- (+) Simpler deployment, debugging, and transactions
- (+) Faster iteration for MVP
- (-) Must enforce module boundaries via code review
- (-) Scale requires vertical scaling or worker split later—not premature service extraction

**Future path:** Extract webhook handlers and workers to Lambda/SQS without rewriting domain logic.

---

## ADR-002: SMS-First MVP (No Voice)

**Status:** Accepted

**Context:** Voice calling adds telephony compliance, latency, and cost complexity. Home-service leads often start via web forms and SMS follow-up.

**Decision:** MVP supports SMS only. No inbound/outbound voice, IVR, or call recording.

**Consequences:**

- (+) Reduced integration surface (Twilio SMS vs. Voice)
- (+) Simpler agent design (text-only turns)
- (-) Some customers prefer immediate phone call—document as post-MVP

---

## ADR-003: Deterministic Business Logic

**Status:** Accepted

**Context:** LLMs are non-deterministic and may hallucinate policies, prices, or eligibility.

**Decision:** Qualification outcomes, booking eligibility, escalation triggers, and availability computation are implemented in typed application code. LLM assists language understanding and response drafting only.

**Consequences:**

- (+) Testable rules with pytest
- (+) Predictable compliance with business policies
- (-) Requires explicit rule maintenance in dashboard/config

---

## ADR-004: LLM Access Restricted Through Allowlisted Tools

**Status:** Accepted

**Context:** Direct DB or HTTP access by LLM creates injection and data exfiltration risk.

**Decision:** Agent orchestrator exposes a fixed tool registry. Model output is parsed into tool calls validated against JSON Schema; tools execute in service layer with authorization and audit.

**Consequences:**

- (+) Strong security boundary
- (+) Complete audit trail of actions
- (-) New capabilities require new tools (intentional friction)

---

## ADR-005: AI Provider Abstraction

**Status:** Accepted

**Context:** Production target includes Amazon Bedrock; development may use other providers or mocks.

**Decision:** Define `AiProvider` interface in `ai/` module with adapters for Bedrock, OpenAI-compatible APIs, and Mock. No Bedrock SDK imports outside adapter.

**Consequences:**

- (+) Vendor portability and testability
- (+) Local dev without AWS credentials via Mock
- (-) Lowest-common-denominator features unless capability flags

---

## ADR-006: PostgreSQL as System of Record

**Status:** Accepted

**Decision:** All authoritative state in PostgreSQL via SQLAlchemy 2.x; Alembic migrations.

**Consequences:** ACID transactions for booking; JSONB for flexible metadata where needed.

---

## ADR-007: Tenant Isolation via organization_id

**Status:** Accepted

**Decision:** Row-level tenant scoping with mandatory `organization_id` on tenant tables; resolved from membership, never trusted from client alone.

**Consequences:** Repository base class pattern; cross-tenant tests mandatory.

---

## ADR-008: Append-Only Audit Log

**Status:** Accepted

**Decision:** `AuditEvent` records are insert-only; no application UPDATE/DELETE.

**Consequences:** Storage growth; retention policy needed (see open questions).

---

## ADR-009: Next.js Dashboard + FastAPI API

**Status:** Accepted

**Decision:** Separate frontend (Next.js 14+, App Router, TypeScript, Tailwind) and backend (FastAPI). Frontend never calls LLM directly for agent workflows.

---

## ADR-010: Twilio as Default SMS Provider (Assumption)

**Status:** Proposed (pending validation)

**Decision:** Implement `SmsProvider` interface with Twilio as first adapter.

**Alternatives:** Bandwidth, Telnyx—abstract to swap.

---

## ADR-011: Internal Availability for Portfolio MVP

**Status:** Accepted

**Decision:** Portfolio MVP uses `AvailabilityRule` engine only; external calendar sync deferred to Pilot MVP.

**Rationale:** Reduces OAuth and sync failure modes during initial build.

---

## ADR-012: Docker Compose for Local Development

**Status:** Accepted

**Decision:** Single `docker-compose.yml` for API, worker, web, PostgreSQL, Redis, MinIO.

---

## ADR-013: Job Queue via Redis + Worker Process

**Status:** Accepted (MVP)

**Decision:** Background jobs processed by dedicated worker container using Redis broker. Production migrates to SQS without changing job handler interfaces.

---

## ADR-014: Cookie-Based Local Auth for Portfolio; Cognito for Production

**Status:** Accepted (P2 implemented)

**Decision:** Portfolio MVP uses local email/password authentication behind an `AuthProvider` interface. Access and refresh tokens are issued as **HttpOnly cookies** (`rap_access`, `rap_refresh`) with a readable CSRF cookie (`rap_csrf`) and `X-CSRF-Token` header on state-changing requests. Next.js rewrites `/api/v1/*` to the FastAPI backend so cookies remain same-site. Passwords are hashed with Argon2id; refresh tokens are stored as hashes with rotation and family revocation on reuse. This implementation is **not production-ready** and will be replaced by Amazon Cognito in pilot/production.

**Alternatives considered:** Bearer tokens in `Authorization` header — rejected for browser MVP because refresh tokens would require insecure storage (localStorage) or a custom BFF; HttpOnly cookies reduce XSS exposure for session credentials.

**Risk:** CSRF on cookie-authenticated mutations — mitigated by double-submit CSRF token. Auth migration work — mitigated by isolating auth behind `AuthProvider` interface early.

---

## ADR-015: Structured + Full-Text Knowledge Retrieval for Pilot

**Status:** Proposed

**Decision:** Portfolio uses structured `BusinessPolicy` and settings; Pilot adds document storage with keyword/BM25 search. Vector search optional behind feature flag.

**Rationale:** Avoid embedding pipeline complexity in portfolio demo.

---

## Open Questions

1. Confirm Twilio vs. alternative SMS provider for first pilot customer.
2. MFA requirement at production launch?
3. Default data retention period for messages and audit?
4. Single vs. multi-org membership UX priority?
5. Stripe billing model: per-seat vs. per-message vs. hybrid?

## Related Documents

- Architecture: `docs/system-architecture.md`
- Roadmap: `docs/mvp-roadmap.md`
- Agent design: `docs/agent-design.md`
