# Authorization Matrix — Revenue Agent Platform

## Principles

1. Authorization is enforced in the **service layer**, not in routers or frontend alone.
2. `organization_id` is derived from authenticated membership, never from request body/query alone.
3. System service accounts have explicit scoped permissions—not superuser DB access.
4. Delete permissions are limited; audit-critical records use soft-delete or prohibit delete.

## Roles

| Role | Description |
|------|-------------|
| **owner** | Full org control including billing, destructive settings, member management |
| **administrator** | Full operational control except billing ownership transfer |
| **manager** | Leads, conversations, scheduling, escalations, limited settings |
| **agent** | Handle conversations and escalations; limited settings read |
| **viewer** | Read-only dashboard |
| **system_service** | Internal automation (webhooks, workers, agent tools)—no UI login |

Platform **internal admin** (support) is out of tenant matrix; requires separate break-glass policy (not in MVP UI).

## Permission Legend

- **R** Read
- **C** Create
- **U** Update
- **D** Delete
- **A** Approve
- **—** Not allowed

## Resource Permissions

### Organization & Membership

| Resource | owner | administrator | manager | agent | viewer | system_service |
|----------|-------|---------------|---------|-------|--------|----------------|
| Organization settings | RU | RU | R | R | R | R (read config only) |
| Members | RCUD | RCUD | R | R | R | — |
| Roles assignment | RU | RU | — | — | R | — |
| Integration connections | RCUD | RCUD | R | — | — | R (assigned integrations) |

### Business Configuration

| Resource | owner | administrator | manager | agent | viewer | system_service |
|----------|-------|---------------|---------|-------|--------|----------------|
| Business locations | RCUD | RCUD | RU | R | R | R |
| Services | RCUD | RCUD | RU | R | R | R |
| Service areas | RCUD | RCUD | RU | R | R | R |
| Business policies | RCUD | RCUD | R | R | R | R |
| Knowledge documents | RCUD | RCUD | RU | R | R | R (published only) |
| Qualification questions | RCUD | RCUD | RU | R | R | R |
| Availability rules | RCUD | RCUD | RU | R | R | R |

### Operational Data

| Resource | owner | administrator | manager | agent | viewer | system_service |
|----------|-------|---------------|---------|-------|--------|----------------|
| Leads | RU | RU | RU | RU | R | RCU |
| Contacts | RU | RU | RU | RU | R | RCU |
| Conversations | RU | RU | RU | RU | R | RU |
| Messages | R | R | R | R | R | RC (outbound via jobs) |
| Qualification answers | RU | RU | RU | RU | R | RU |
| Appointments | RCUD | RCUD | RCUD | RCU | R | RCU |
| Follow-ups | RCUD | RCUD | RCUD | R | R | RCU |
| Escalations | RU | RU | RU | RU | R | RCU |

### Agent & Compliance

| Resource | owner | administrator | manager | agent | viewer | system_service |
|----------|-------|---------------|---------|-------|--------|----------------|
| Agent runs | R | R | R | R | R | RC |
| Tool invocations | R | R | R | R | R | RC |
| Approval requests | R | R | RA | RA | R | RC |
| Audit events | R | R | R | R | R | C |
| Webhook events | R | R | R | — | — | RCU |
| Usage records | R | R | R | — | R | RC |

**Notes:**

- Agents may **update** conversations when taking human ownership (`human_owned` state).
- Messages are append-only; no update/delete for tenant users.
- Audit events: **create only** for system; no update/delete for anyone.

## Approval Permissions

| Action Requiring Approval | Who Can Approve | Default Approver Roles |
|---------------------------|-----------------|------------------------|
| Book appointment outside availability rules | Configurable | owner, administrator, manager |
| Dispatch emergency after hours | Always human | owner, administrator, manager, agent |
| Send non-template custom quote text | Configurable | owner, administrator |
| Resume AI after escalation | Optional policy | manager, agent |
| Policy exception flag on lead | Configurable | owner, administrator |

Approvers must belong to the **same organization** as the approval request.

System service accounts **cannot** approve—only create pending requests.

## Organization Boundary Rules

1. Every API handler resolves `TenantContext(organization_id, user_id, role)` from session.
2. Path parameters like `/leads/{id}` load resource **and** verify `resource.organization_id == context.organization_id`.
3. List endpoints always filter by `organization_id`.
4. Webhooks map to organization via integration connection ID or signed org token—not user session.
5. Agent tools receive org scope injected by orchestrator; tools must not accept org ID from model arguments.

## System Service Permissions

The `system_service` role (machine identity) may:

- Process verified webhooks
- Create/update leads, messages, agent runs, tool invocations, audit events
- Send SMS through adapter
- Read published knowledge and configuration needed for agent turns

The `system_service` role may **not**:

- Change membership or roles
- Delete audit events
- Approve approval requests
- Access another organization's data without explicit connection routing

## Implementation Checklist (Per Endpoint)

- [ ] Authentication required (except public webhook with signature)
- [ ] Tenant context resolved
- [ ] Role checked against matrix
- [ ] Resource ownership verified
- [ ] Audit event for mutating operations
- [ ] Integration test for forbidden role

## P2 Implemented Permissions (Organization Scope)

Centralized permission constants in `apps/api/app/modules/auth/permissions.py`:

| Permission | owner | administrator | manager | agent | viewer |
|------------|-------|---------------|---------|-------|--------|
| `organization.read` | yes | yes | yes | yes | yes |
| `organization.update` | yes | yes | — | — | — |
| `membership.read` | yes | yes | yes | — | — |
| `membership.invite` | yes | yes | — | — | — |
| `membership.update_role` | yes | yes* | — | — | — |
| `membership.deactivate` | yes | yes* | — | — | — |
| `audit.read` | yes | yes | — | — | — |

\*Administrator cannot assign or modify `owner`, and cannot deactivate the last active owner.

## Related Documents

- Threat model: `docs/security-threat-model.md`
- Agent tools: `docs/agent-design.md`
- API auth: `docs/api-conventions.md`
