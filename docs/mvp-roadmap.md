# MVP Roadmap — Revenue Agent Platform

## Roadmap Tiers

| Tier | Goal | Duration (estimate) |
|------|------|---------------------|
| **Portfolio MVP** | Demonstrable end-to-end flow for demos and architecture validation | 6–8 weeks |
| **Pilot MVP** | 1–3 real businesses in production-like environment | 8–12 weeks after portfolio |
| **Production SaaS** | Multi-tenant hardened platform ready for paid customers | 12–16 weeks after pilot |

Estimates assume 1–2 engineers; adjust for team size.

---

## Portfolio MVP

**Objective:** Prove lead → SMS → qualification → booking → audit flow with dashboard visibility. Single org, minimal polish.

### Milestones

| # | Milestone | Deliverables | Complexity |
|---|-----------|--------------|------------|
| P1 | Project scaffold | Docker Compose, FastAPI modules skeleton, Next.js shell, CI lint | M | **Done** |
| P2 | Tenant & auth foundation | Organization, User, Membership, RBAC service layer | M | **Done** |
| P3 | Lead ingestion | Signed webhook, Lead/Contact models, idempotency | M |
| P4 | SMS integration | Twilio adapter, inbound/outbound, Message model | L |
| P5 | Conversation engine | Conversation state machine, message threading | M |
| P6 | Business config | Services, areas, hours, qualification questions | M |
| P7 | Agent v1 | Mock + real AI provider, tool registry, 5 core tools | L |
| P8 | Qualification | Deterministic rules, save answers tool | M |
| P9 | Scheduling v1 | Availability rules, list/create appointment tools | L |
| P10 | Escalation v1 | Trigger detection, dashboard queue | M |
| P11 | Audit & traces | AuditEvent, AgentRun, ToolInvocation | M |
| P12 | Dashboard v1 | Leads, conversations, appointments, escalations list/detail | L |
| P13 | Eval harness | Mock provider tests, 20 fixture dialogues | M |

### Dependencies

```
P1 → P2 → P3 → P4 → P5
P2 → P6 → P8
P5 + P6 + P8 → P7 → P9
P7 → P10 → P11
P11 → P12
P7 → P13
```

### Acceptance Criteria

- [ ] Lead form webhook creates lead and triggers SMS within 2 minutes (local/staging)
- [ ] Agent asks only configured qualification questions
- [ ] Qualification outcome determined by rules, not LLM alone
- [ ] Qualified lead can book from generated slots
- [ ] Escalation stops autonomous agent
- [ ] All tool calls appear in audit trail
- [ ] Cross-tenant test proves isolation
- [ ] No voice features present

### Explicitly Out of Scope (Portfolio)

- Multi-location per org
- External calendar sync
- Billing / Stripe
- Production AWS deployment
- Approval workflow UI (may stub backend)
- Vector knowledge search

---

## Pilot MVP

**Objective:** Run 1–3 paying or design-partner businesses with operational reliability and human workflows.

### Milestones

| # | Milestone | Deliverables | Complexity |
|---|-----------|--------------|------------|
| A1 | Multi-location | BusinessLocation scoping on leads and appointments | M |
| A2 | Knowledge base | Document upload (S3/MinIO), search tool, versioning | L |
| A3 | Approval workflow | ApprovalRequest UI + agent pause/resume | L |
| A4 | Human takeover | Agent role conversation control, release to AI | M |
| A5 | Follow-ups | Scheduled follow-up jobs and templates | M |
| A6 | Analytics v1 | Conversion funnel, response times, escalation rate | M |
| A7 | Calendar integration | Google Calendar OAuth (one provider) | L |
| A8 | Hardening | Rate limits, dead-letter admin, runbooks | M |
| A9 | Live eval gate | Expanded injection + hallucination corpus in CI | M |
| A10 | Staging environment | AWS staging (ECS or simplified), Secrets Manager | L |

### Acceptance Criteria

- [ ] Pilot org completes onboarding without engineer intervention (assisted docs OK)
- [ ] 99%+ webhook success over 7 days
- [ ] Zero cross-tenant incidents
- [ ] Human can take over and resolve escalation in dashboard
- [ ] Approval required actions block until decided
- [ ] Knowledge answers grounded in uploaded documents
- [ ] Pilot customer sign-off on SMS tone and qualification flow

### Dependencies

Portfolio MVP complete → A1–A10 (A7 optional per customer if internal scheduling sufficient).

---

## Production SaaS

**Objective:** Secure, scalable, billable multi-tenant product.

### Milestones

| # | Milestone | Deliverables | Complexity |
|---|-----------|--------------|------------|
| S1 | AWS production | ECS Fargate, RDS, SQS, EventBridge, CloudWatch | XL |
| S2 | Cognito auth | User pools, MFA option, org invitation flow | L |
| S3 | Bedrock integration | Production AI provider adapter with fallback | M |
| S4 | Billing | Stripe subscriptions, usage metering | L |
| S5 | Self-serve onboarding | Org signup, Twilio subaccount or number provisioning | XL |
| S6 | SLA & monitoring | Dashboards, paging, SLO definitions | M |
| S7 | Data retention | Configurable retention, export, deletion requests | L |
| S8 | Compliance pack | SOC2 prep checklist, pen test remediation | XL |
| S9 | Multi-provider SMS | Adapter abstraction beyond Twilio | M |
| S10 | API public docs | OpenAPI, webhook docs, API keys for integrators | M |

### Acceptance Criteria

- [ ] 99.9% API availability (monthly)
- [ ] Automated backups and tested restore
- [ ] Secrets in Secrets Manager only
- [ ] Paid customer can onboard end-to-end
- [ ] Usage limits enforced per plan
- [ ] Incident response runbooks documented and tested

---

## Complexity Legend

| Size | Meaning |
|------|---------|
| S | 1–3 days |
| M | 3–7 days |
| L | 1–2 weeks |
| XL | 2–4 weeks |

## Risk Register (Planning)

| Risk | Mitigation |
|------|------------|
| SMS deliverability | Register 10DLC early in pilot |
| AI cost overrun | Token caps, mock-first CI |
| Scope creep (voice) | Enforce non-goals in PR review |
| Calendar complexity | Defer to pilot; internal rules for portfolio |

## Related Documents

- Product requirements: `docs/product-requirements.md`
- Engineering decisions: `docs/engineering-decisions.md`
- Evaluation: `docs/evaluation-strategy.md`
