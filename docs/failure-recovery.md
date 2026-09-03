# Failure Recovery — Revenue Agent Platform

## Design Principles

1. **Fail safe:** Prefer escalation or delayed retry over wrong customer-facing action.
2. **Idempotent by default:** All inbound events and outbound messages accept deduplication keys.
3. **Observable failures:** Every failure state is queryable in DB and logs with correlation ID.
4. **Manual recovery:** Runbooks for operators when automation cannot self-heal.

## Failure State Model

Jobs and webhooks use statuses:

`pending` → `processing` → `completed` | `failed` | `dead_letter`

Conversations and agent runs track `last_error_code` and `retry_count`.

## Provider Outage (AI)

| Scenario | Detection | Automated Response | Manual Recovery |
|----------|-----------|-------------------|-----------------|
| Primary model timeout | Provider timeout / 5xx | Retry with fallback model | — |
| All models unavailable | Circuit breaker open | Safe mode SMS + escalation | Disable agent; notify org; queue turns |
| Rate limited | 429 from provider | Backoff + retry | Increase quota or reduce concurrency |

**Customer impact:** Brief delay or templated "we'll contact you shortly" message—never silent failure.

**Recovery:** Reset circuit breaker after health check; reprocess dead-letter agent jobs with cap.

## Database Outage

| Scenario | Detection | Response |
|----------|-----------|----------|
| Connection failure | Pool timeout | Return 503 on API; webhook 503 to trigger provider retry |
| Read replica lag (future) | Replication delay metric | Route critical reads to primary |

**Webhook handling:** SMS provider retries; idempotency prevents duplicates on recovery.

**Manual recovery:** Restore RDS from snapshot; verify migration version; replay dead-letter queue.

## SMS Provider Outage

| Scenario | Detection | Response |
|----------|-----------|----------|
| Outbound send failure | Adapter error | Retry with exponential backoff (max 5) |
| Persistent failure | Dead letter after max retries | Mark message failed; alert org; escalation if critical |
| Inbound webhook delay | Provider incident | No action; events arrive when restored |

**Manual recovery:** Resend failed outbound from dashboard with new idempotency key; verify phone number status.

## Calendar Integration Failure (Pilot+)

| Scenario | Response |
|----------|----------|
| OAuth token expired | Mark connection degraded; use internal availability only |
| Sync failure | Alert admin; disable external slot source |
| Double booking | Deterministic lock on slot; reconciliation job |

MVP uses internal `AvailabilityRule` only—calendar failure N/A until pilot milestone.

## Duplicate Webhook

**Prevention:**

- Unique constraint on `(organization_id, provider_event_id)`
- Idempotency-Key header for lead forms

**Handling:**

1. Lookup existing `WebhookEvent`
2. If `completed`: return 200 with original result
3. If `processing` > 5 min: allow safe re-entry with same outcome
4. Audit duplicate attempt

## Duplicate Outbound Message

**Prevention:**

- Client-generated idempotency key per intended SMS (`conversation_id + intent + hash`)
- Unique constraint on outbound idempotency key

**Handling:**

- Second send with same key returns prior message record without second provider call

## Model Timeout

```
Agent turn timeout: 15s per model call
Total turn budget: 45s
```

On timeout:

1. Retry once with smaller context
2. Fallback model
3. If still failing: safe SMS + escalation (`agent_failure`)

## Invalid Tool Arguments

1. Schema validation fails before execution
2. Log `ToolInvocation` with `status=failed` and error detail (internal)
3. Agent may retry once with corrected args (model-dependent)
4. After 3 failures in one run: escalate (`tool_failure_loop`)
5. Never send customer SMS claiming action succeeded

## Partial Workflow Failure

Example: appointment created in DB but confirmation SMS failed.

**Pattern:** Saga with compensating actions or explicit `pending_confirmation` state.

| Step Failed | State | Recovery |
|-------------|-------|----------|
| DB write OK, SMS fail | `appointment.pending_confirmation` | Retry SMS job |
| SMS OK, audit fail | Critical alert | Reconcile audit from message log |
| Qualification saved, evaluate fail | Retry evaluate job | Manual review queue |

Reconciliation cron: find inconsistent states hourly.

## Retry Policies Summary

| Operation | Max Retries | Backoff | Dead Letter |
|-----------|-------------|---------|-------------|
| Inbound webhook processing | 3 | 1s, 4s, 16s | Yes |
| Agent turn | 2 | Immediate fallback | Escalate |
| Outbound SMS | 5 | Exponential to 5 min | Yes + alert |
| Knowledge index | 3 | Linear 30s | Yes |
| Follow-up send | 3 | 1 hour spacing | Skip + log |

## Rate Limiting Under Failure

When overloaded:

1. Shed low-priority jobs (analytics)
2. Per-org fair queue scheduling
3. Return 429 with `Retry-After` on API
4. Never drop inbound webhook—always persist event first

## Manual Recovery Procedures

### Stuck conversation

1. Locate conversation by lead ID or phone in dashboard
2. Review agent runs and tool invocations
3. Options: assign human, reset to `active`, close with reason
4. All manual actions audit-logged

### Reprocess dead-letter webhook

1. Verify idempotency record
2. Fix root cause (config, code deploy)
3. Admin action: `reprocess_webhook_event(id)` with audit

### Resend failed SMS

1. Confirm message not already delivered via provider dashboard
2. Use dashboard "resend" with new idempotency key
3. Record link to original failed message

### Org-wide agent pause

1. Set org feature flag `agent_enabled=false`
2. Inbound SMS receive auto-reply: business hours callback template
3. Queue agent turns until re-enabled

## Disaster Recovery Targets (Production SaaS)

| Metric | Pilot | Production |
|--------|-------|------------|
| RPO | 24h | 1h |
| RTO | 8h | 4h |
| Backup frequency | Daily | Continuous + daily snapshot |

## Monitoring & Alerts

- Dead-letter queue depth > threshold
- Agent failure rate spike
- SMS error rate
- Webhook processing lag > 5 min
- DB connection pool saturation

## Related Documents

- System architecture: `docs/system-architecture.md`
- Agent design: `docs/agent-design.md`
- API idempotency: `docs/api-conventions.md`
