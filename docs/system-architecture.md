# System Architecture — Revenue Agent Platform

## Overview

Revenue Agent Platform is a **modular monolith** for MVP: a Next.js dashboard and API client, a FastAPI backend with clearly bounded internal modules, PostgreSQL as the system of record, and background workers for async processing. The LLM is accessed only through a provider abstraction and an allowlisted tool layer.

## System Boundaries

| Boundary | Inside | Outside |
|----------|--------|---------|
| **Platform** | Tenant config, leads, conversations, agent orchestration, audit | Customer websites (except webhook endpoints), end-customer phones |
| **Trust zone** | Backend services with DB credentials | Browser (untrusted input), webhooks (verified but untrusted content), LLM outputs |
| **Data authority** | PostgreSQL + object storage for documents | LLM context (ephemeral, never authoritative) |

## Frontend Responsibilities (Next.js)

- Authenticated dashboard UI (organizations, leads, conversations, appointments, escalations, settings)
- Server-side rendering where beneficial; client components for interactive views
- API calls to backend with session/token from auth layer
- Form validation (UX); never authoritative for authorization or tenant scope
- Display of audit traces and agent run metadata
- No direct LLM calls from browser for agent workflows
- No storage of secrets in client bundles

## Backend Responsibilities (FastAPI)

- REST API with versioning and consistent error format
- Authentication and authorization (derive `organization_id` server-side)
- Business rules engine (deterministic qualification, booking, escalation)
- Agent orchestration (prompt assembly, tool routing, trace capture)
- Webhook ingestion with signature verification and idempotency
- SMS outbound/inbound via provider adapter
- Background job enqueue and processing
- Audit event emission for consequential actions
- Rate limiting and request validation

## Modular Monolith Modules

```
backend/
  app/
    core/           # config, logging, correlation IDs, exceptions
    auth/           # identity, sessions/tokens, membership resolution
    tenants/        # organizations, locations, roles
    leads/          # leads, contacts, qualification
    conversations/  # conversations, messages, SMS adapter
    scheduling/     # availability, appointments
    knowledge/      # documents, retrieval, grounding
    agents/         # agent runs, tool registry, orchestration
    escalations/    # escalation queue, human takeover
    approvals/      # approval requests and decisions
    integrations/   # webhooks, external connections
    audit/          # immutable audit events
    analytics/      # usage records, dashboards queries
    jobs/           # task definitions, workers, retries
    ai/             # provider interface, model routing, tracing
```

Each module exposes:

- **Domain models** (SQLAlchemy)
- **Service layer** (business logic; authorization enforced here)
- **Repository/data access** (tenant-scoped queries)
- **API routers** (thin; no business logic)
- **Schemas** (Pydantic request/response)

**Rule:** Modules communicate via service interfaces or domain events—not direct cross-module DB access except through defined repositories.

## Data Flow

### Lead-to-Appointment (Happy Path)

```mermaid
sequenceDiagram
    participant Web as Website Form
    participant WH as Webhook Handler
    participant Lead as Lead Service
    participant Job as Job Worker
    participant Agent as Agent Orchestrator
    participant AI as AI Provider
    participant Tools as Tool Layer
    participant SMS as SMS Provider
    participant DB as PostgreSQL

    Web->>WH: POST lead (signed)
    WH->>Lead: Create lead (idempotent)
    Lead->>DB: Persist lead + contact
    Lead->>Job: Enqueue start_conversation
    Job->>Agent: Run qualification turn
    Agent->>AI: Classify / draft (no DB)
    Agent->>Tools: get_qualification_questions, save_answer
    Tools->>DB: Typed updates only
    Agent->>SMS: send_message (idempotent)
    SMS-->>Lead: Inbound SMS webhook
    WH->>Agent: Process inbound message
    Agent->>Tools: check_qualification, list_availability
    Agent->>Tools: create_appointment
    Tools->>DB: Persist appointment
    Agent->>SMS: send confirmation
    Agent->>DB: Audit + agent trace
```

## Event Flow

Internal events (in-process or queue-backed in production):

| Event | Producer | Consumer(s) |
|-------|----------|-------------|
| `lead.created` | Lead module | Agent job, analytics |
| `conversation.message.received` | Integrations | Agent orchestrator |
| `conversation.message.sent` | Conversations | Audit, analytics |
| `lead.qualified` | Leads | Scheduling, agent |
| `appointment.created` | Scheduling | Follow-up job, audit |
| `escalation.created` | Escalations | Notifications, dashboard |
| `approval.requested` | Approvals | Notification, agent pause |
| `approval.decided` | Approvals | Agent resume, audit |
| `agent.run.completed` | Agents | Audit, usage metering |

MVP: use PostgreSQL-backed job queue (e.g., ARQ, Celery, or custom `jobs` table). Production: SQS + worker on ECS/Lambda.

## Background Job Design

| Job Type | Trigger | Retry | Idempotency Key |
|----------|---------|-------|-----------------|
| `start_sms_conversation` | Lead created | Exponential backoff | `lead_id` |
| `process_inbound_sms` | Webhook | 3 retries | provider message SID |
| `agent_turn` | Inbound/outbound trigger | Limited; escalate on failure | `conversation_id + message_id` |
| `send_outbound_sms` | Agent/tool | Exponential backoff | client idempotency key |
| `send_follow_up` | Scheduler | Daily cap per contact | `follow_up_id` |
| `sync_knowledge_index` | Document upload | 3 retries | `document_version_id` |
| `expire_stale_conversations` | Cron | N/A | date bucket |

Jobs store: status, attempts, last error, correlation ID, organization ID.

## External Integration Boundaries

| Integration | Direction | Verification | Adapter Interface |
|-------------|-----------|--------------|-------------------|
| Website lead webhook | Inbound | HMAC signature | `LeadIngestionAdapter` |
| SMS provider (Twilio) | In/out | Signature + idempotency | `SmsProvider` |
| AI provider (Bedrock/OpenAI/etc.) | Outbound | API key from secrets | `AiProvider` |
| Object storage (S3 local: MinIO) | Outbound | IAM / local creds | `ObjectStorage` |
| Calendar (future) | Bidirectional | OAuth + webhook | `CalendarProvider` |

All adapters are swappable; business logic depends on interfaces only.

## AI Provider Abstraction

```mermaid
flowchart LR
    Orchestrator[Agent Orchestrator]
    Router[Model Router]
    Bedrock[BedrockAdapter]
    OpenAI[OpenAIAdapter]
    Mock[MockAdapter]

    Orchestrator --> Router
    Router --> Bedrock
    Router --> OpenAI
    Router --> Mock
```

**Interface responsibilities:**

- `complete()` / `chat()` with structured request/response types
- Token usage metadata for cost controls
- Timeout and circuit-breaker hooks
- No tool execution inside provider—tools run in application layer
- Trace IDs propagated to audit

Configuration per organization: allowed models, temperature caps, max tokens, fallback model chain.

## Local Architecture (Docker Compose)

```mermaid
flowchart TB
    subgraph dev [Docker Compose]
        Web[Next.js :3000]
        API[FastAPI :8000]
        Worker[Background Worker]
        DB[(PostgreSQL)]
        Redis[(Redis - optional queue/cache)]
        MinIO[MinIO - document storage]
    end

    Web --> API
    API --> DB
    Worker --> DB
    Worker --> Redis
    API --> Redis
    API --> MinIO
    Worker --> MinIO
```

Services:

- `web` — Next.js dev server
- `api` — FastAPI with hot reload
- `worker` — same codebase, different entrypoint
- `db` — PostgreSQL 16+
- `redis` — job broker and rate-limit counters (recommended)
- `minio` — S3-compatible storage for knowledge documents

## Future AWS Architecture

```mermaid
flowchart TB
    subgraph edge [Edge]
        CF[CloudFront]
        APIGW[API Gateway]
        Cognito[Cognito]
    end

    subgraph compute [Compute]
        ECS[ECS Fargate - API + Workers]
        Lambda[Lambda - webhooks/light tasks]
    end

    subgraph data [Data]
        RDS[(RDS PostgreSQL)]
        S3[(S3 Documents)]
        ElastiCache[(ElastiCache Redis)]
    end

    subgraph messaging [Messaging]
        EB[EventBridge]
        SQS[SQS Queues]
    end

    subgraph ai [AI]
        Bedrock[Amazon Bedrock]
    end

    subgraph ops [Ops]
        CW[CloudWatch]
        SM[Secrets Manager]
    end

    CF --> APIGW
    APIGW --> ECS
    APIGW --> Lambda
    ECS --> RDS
    ECS --> SQS
    Lambda --> SQS
    Worker --> SQS
    ECS --> Bedrock
    ECS --> S3
    ECS --> SM
    EB --> SQS
```

**Migration path:** Modular monolith deploys as one ECS service initially; extract workers and webhook handlers to Lambda when needed. No business logic rewrite required—only deployment and queue wiring.

## Cross-Cutting Concerns

- **Correlation ID:** `X-Correlation-Id` on all requests and log lines
- **Tenant context:** Resolved in auth middleware → `TenantContext` dataclass → passed to services
- **Observability:** Structured JSON logs; agent traces linked to `AgentRun` records
- **Feature flags:** Organization-level toggles for pilot features (calendar sync, vector KB)

## Architecture Decisions Reference

See `docs/engineering-decisions.md` for ADR-style rationale on monolith, SMS-first, deterministic rules, and tool-gated LLM access.
