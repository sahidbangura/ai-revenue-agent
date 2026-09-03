# Product Requirements — Revenue Agent Platform

## Problem Statement

Home-service businesses lose revenue when inbound leads are not answered quickly, qualified consistently, or converted into booked appointments. Owners and small office teams cannot monitor every website form submission, respond within minutes, ask the right qualification questions, or follow up reliably—especially after hours and on weekends.

Revenue Agent Platform provides a multi-tenant SaaS system that automates lead capture, SMS qualification, grounded business Q&A, appointment booking, follow-ups, and human escalation—while preserving auditability, tenant isolation, and business control over what the AI may say or do.

## Target Customer

**Primary:** Owner-operated and small-to-mid-sized home-service businesses (5–50 employees) in:

- HVAC
- Plumbing
- Electrical
- Roofing
- Remodeling
- Cleaning
- Landscaping

**Secondary (future):** Franchisors, multi-location operators, and white-label resellers.

**Initial geography:** United States (English, SMS-capable phone numbers).

## User Personas

| Persona | Description | Primary Goals |
|---------|-------------|---------------|
| **Owner** | Business owner; final authority on policies and spend | Increase booked jobs, reduce missed leads, control AI behavior |
| **Office Manager** | Runs scheduling and lead flow | Review escalations, approve edge cases, monitor performance |
| **Dispatcher / Receptionist** | Handles live customer communication | Take over conversations, confirm appointments, resolve complaints |
| **Read-only Viewer** | Accountant, partner, or analyst | View reports without changing settings |
| **Platform Admin (internal)** | Revenue Agent operator | Support tenants, monitor system health (not tenant data without policy) |
| **System Service Account** | Automated jobs and integrations | Process webhooks, send SMS, run agent workflows |

## Core Workflows (MVP)

1. **Lead intake:** A potential customer submits a website lead form; the platform creates a lead for the correct organization and location.
2. **SMS outreach:** The system begins an SMS qualification conversation using an approved script.
3. **Qualification:** The AI asks only approved qualification questions and records structured answers.
4. **Grounded Q&A:** The AI answers business questions using approved settings and knowledge documents—not invented facts.
5. **Qualification decision:** Deterministic rules (with optional LLM-assisted classification) determine whether the lead is qualified.
6. **Booking:** Qualified leads may select from available appointment slots derived from availability rules and existing appointments.
7. **Confirmation:** The system creates the appointment and sends confirmation and follow-up SMS messages.
8. **Escalation:** Unsupported, uncertain, sensitive, angry, emergency, or high-value cases route to a human with context preserved.
9. **Audit:** Every system and agent action is recorded in an immutable audit trail.
10. **Dashboard review:** Business users review conversations, leads, appointments, escalations, and basic analytics.

## MVP Features

### In Scope

- Multi-tenant organizations with role-based access
- Website lead form ingestion (signed webhook or platform-hosted endpoint)
- Lead, contact, and conversation management
- SMS send/receive via a single provider abstraction (Twilio assumed for MVP)
- Configurable qualification questions and deterministic qualification rules
- Structured business settings (hours, service areas, services, policies)
- Knowledge document upload and retrieval (structured + searchable content; vector search optional in pilot)
- Availability rules and appointment booking (internal calendar model; external calendar sync optional in pilot)
- Agent workflow with allowlisted tools only
- Human escalation queue
- Approval workflow for selected consequential actions (configurable per org)
- Immutable audit events for agent runs, tool invocations, and state changes
- Dashboard: leads, conversations, appointments, escalations, audit viewer
- Idempotent webhook and outbound message handling
- Docker Compose local development environment
- Evaluation harness for agent behavior (offline tests)

### Explicit Non-Goals (MVP)

- **Voice calling** (inbound or outbound)
- **Autonomous pricing or discounting**
- **Inventing services, policies, or availability**
- **Direct LLM database access or arbitrary tool execution**
- **Microservices architecture**
- **Multi-region production deployment**
- **White-label reseller portal**
- **Mobile native apps**
- **Payment processing or invoicing**
- **CRM replacement** (integrations may export/sync later)
- **Fully autonomous appointment rescheduling without rules**
- **Marketing campaign automation beyond defined follow-ups**
- **Real-time co-editing of prompts by non-technical users without guardrails**

## Success Metrics

| Category | Metric | MVP Target |
|----------|--------|------------|
| Speed | Median time from lead creation to first SMS | < 2 minutes |
| Engagement | Lead response rate (any inbound reply) | Baseline + improvement vs. manual |
| Conversion | Qualified lead → booked appointment rate | Measurable baseline in pilot |
| Quality | Escalation rate | Stable; not driven by AI errors |
| Quality | Hallucination / policy violation rate (eval + sampled review) | < 1% critical violations |
| Reliability | Webhook processing success rate | ≥ 99.5% |
| Reliability | Duplicate message rate | ~0% (idempotency) |
| Security | Cross-tenant access incidents | 0 |
| Ops | Mean time to recover from provider outage | Documented runbooks; RTO < 4h pilot |

## Business Assumptions Requiring Validation

1. **SMS-first is sufficient** for initial home-service lead conversion without voice.
2. **Businesses will trust AI** for first-touch qualification if escalation and approval controls are visible.
3. **Structured qualification questions** cover 80%+ of use cases without free-form agent improvisation.
4. **Availability rules** (without deep calendar integration) are enough for portfolio MVP; external calendar sync is required for pilot/production SaaS.
5. **Owners will configure** services, areas, hours, and policies during onboarding (assisted onboarding acceptable).
6. **Twilio (or equivalent)** SMS costs are acceptable at expected message volume.
7. **Website form webhook** is the primary lead source for MVP; ad platform integrations come later.
8. **Single primary location per org** is acceptable for portfolio MVP; multi-location is required before pilot.
9. **English-only** messaging is sufficient for first customers.
10. **Human takeover within business hours** is available for escalations in pilot customers.

## Assumptions Documented for Planning

See `docs/engineering-decisions.md` for technical assumptions including auth provider, SMS provider, calendar strategy, and AI provider abstraction.
