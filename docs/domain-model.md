# Domain Model — Revenue Agent Platform

## Design Principles

1. Every tenant-owned record includes `organization_id` (denormalized where needed for query enforcement).
2. Client-supplied `organization_id` is never trusted for authorization.
3. Soft-delete only where audit requires retention; hard-delete restricted for regulated data.
4. State transitions are explicit and auditable.
5. External provider IDs (SMS SID, webhook event ID) are stored for idempotency.

## Main Entities

| Entity | Description |
|--------|-------------|
| **Organization** | Tenant root; billing and policy boundary |
| **User** | Human identity (may belong to multiple orgs) |
| **Membership** | User ↔ Organization with role |
| **Role** | Named permission set (owner, admin, manager, agent, viewer) |
| **BusinessLocation** | Physical or service location under an org |
| **Service** | Offered service type (e.g., AC repair) |
| **ServiceArea** | ZIP/city/radius coverage rules |
| **BusinessPolicy** | Structured policies (cancellation, warranty, emergency handling) |
| **KnowledgeDocument** | Approved content for grounding (versioned) |
| **Lead** | Inbound opportunity |
| **Contact** | Person associated with leads/conversations |
| **Conversation** | SMS thread tied to lead/contact |
| **Message** | Individual inbound/outbound SMS |
| **QualificationQuestion** | Org-configured question template |
| **QualificationAnswer** | Structured answer for a lead |
| **Appointment** | Scheduled visit |
| **AvailabilityRule** | When appointments may be booked |
| **FollowUp** | Scheduled follow-up message |
| **Escalation** | Human handoff record |
| **AgentRun** | Single agent orchestration execution |
| **ToolInvocation** | Allowlisted tool call within a run |
| **ApprovalRequest** | Human approval for consequential action |
| **AuditEvent** | Immutable log entry |
| **IntegrationConnection** | External system credentials/metadata |
| **WebhookEvent** | Raw inbound webhook with processing status |
| **UsageRecord** | Metering (messages, agent runs, tokens) |

## Entity Relationship Diagram

```mermaid
erDiagram
    Organization ||--o{ Membership : has
    User ||--o{ Membership : has
    Organization ||--o{ BusinessLocation : owns
    Organization ||--o{ Service : defines
    Organization ||--o{ ServiceArea : defines
    Organization ||--o{ BusinessPolicy : defines
    Organization ||--o{ KnowledgeDocument : owns
    Organization ||--o{ QualificationQuestion : configures
    Organization ||--o{ AvailabilityRule : configures
    Organization ||--o{ IntegrationConnection : connects

    BusinessLocation ||--o{ Lead : receives
    Contact ||--o{ Lead : associated
    Lead ||--o| Conversation : has
    Conversation ||--o{ Message : contains
    Lead ||--o{ QualificationAnswer : has
    QualificationQuestion ||--o{ QualificationAnswer : templates

    Lead ||--o{ Appointment : may_book
    BusinessLocation ||--o{ Appointment : hosts
    Lead ||--o{ FollowUp : receives
    Lead ||--o{ Escalation : may_trigger
    Conversation ||--o{ Escalation : may_trigger

    Conversation ||--o{ AgentRun : orchestrates
    AgentRun ||--o{ ToolInvocation : executes
    AgentRun ||--o{ ApprovalRequest : may_require
    Organization ||--o{ AuditEvent : scopes
    Organization ||--o{ WebhookEvent : receives
    Organization ||--o{ UsageRecord : meters
```

## Tenant Boundaries

- **Organization-scoped:** All business entities, leads, conversations, agent artifacts, audit events, integrations.
- **User-scoped:** Authentication identity; not tenant data.
- **Membership-scoped:** Role applies within one organization only.
- **System-scoped:** Platform configuration, feature flags (internal admin only).

**Enforcement:** Repository base class requires `organization_id` filter on all tenant queries. Integration tests must verify cross-tenant reads/writes fail.

## Ownership Rules

| Entity | Owner | Notes |
|--------|-------|-------|
| Organization | Platform + owner user | Created at onboarding |
| Lead | Organization | Immutable source metadata after creation |
| Conversation | Organization | Linked to single primary lead |
| Message | Organization | Retention policy per org tier |
| Appointment | Organization | Location must belong to same org |
| KnowledgeDocument | Organization | Versioned; published flag required for agent use |
| AuditEvent | Organization | Append-only; no updates/deletes |
| AgentRun | Organization | Retained for compliance period |

## State Machines

### Lead

```mermaid
stateDiagram-v2
    [*] --> new
    new --> contacting : start_sms
    contacting --> qualifying : first_reply_or_outreach_sent
    qualifying --> qualified : rules_pass
    qualifying --> disqualified : rules_fail
    qualifying --> escalated : escalation_trigger
    qualified --> booking : offer_slots
    booking --> booked : appointment_created
    booking --> escalated : human_needed
    booked --> closed_won : job_complete_or_manual
    disqualified --> closed_lost
    escalated --> qualified : human_resolves
    escalated --> closed_lost : human_disqualifies
    contacting --> closed_lost : no_response_timeout
    closed_won --> [*]
    closed_lost --> [*]
```

### Conversation

```mermaid
stateDiagram-v2
    [*] --> active
    active --> waiting_on_customer : outbound_sent
    waiting_on_customer --> active : inbound_received
    active --> paused : approval_pending
    paused --> active : approved_or_rejected
    active --> human_owned : escalation_taken
    human_owned --> active : released_to_ai
    active --> closed : lead_closed_or_timeout
    closed --> [*]
```

### Appointment

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> confirmed : confirmation_sent
    confirmed --> completed : marked_complete
    confirmed --> cancelled : cancel_policy
    pending --> cancelled : timeout_or_user_cancel
    completed --> [*]
    cancelled --> [*]
```

### Escalation

```mermaid
stateDiagram-v2
    [*] --> open
    open --> assigned : staff_claims
    assigned --> resolved : issue_handled
    assigned --> open : unassigned
    resolved --> [*]
```

**Priority levels:** `low`, `normal`, `high`, `emergency` (emergency always human-only; AI must not continue autonomous booking).

### Approval Request

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> approved : approver_accepts
    pending --> rejected : approver_denies
    pending --> expired : timeout
    approved --> [*]
    rejected --> [*]
    expired --> [*]
```

**Typical approval triggers:** custom quote, after-hours emergency dispatch, policy exception, high estimated job value.

### Agent Run

```mermaid
stateDiagram-v2
    [*] --> running
    running --> completed : success
    running --> failed : error
    running --> escalated : policy_trigger
    running --> awaiting_approval : tool_requires_approval
    awaiting_approval --> running : approved
    awaiting_approval --> failed : rejected_or_timeout
    completed --> [*]
    failed --> [*]
    escalated --> [*]
```

## Key Field Conventions

- All IDs: UUID v4 (or ULID if ordered IDs needed later).
- Timestamps: UTC, `created_at`, `updated_at`; audit uses `occurred_at`.
- Phone numbers: E.164 normalized.
- Money (future): integer cents + currency code; **not in MVP agent responses unless explicitly configured**.

## Indexes (Planning)

- `(organization_id, created_at)` on leads, messages, audit_events
- Unique `(organization_id, provider_message_id)` on messages
- Unique `(organization_id, idempotency_key)` on webhook_events
- `(organization_id, status)` on escalations, approval_requests

## Related Documents

- Authorization: `docs/authorization-matrix.md`
- Agent tools: `docs/agent-design.md`
- API shapes: `docs/api-conventions.md`
