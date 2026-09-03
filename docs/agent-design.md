# Agent Design — Revenue Agent Platform

## Purpose

The Revenue Agent orchestrates SMS conversations to qualify leads, answer approved business questions, propose bookable appointments, and escalate to humans—without direct access to databases, external HTTP, or unconstrained actions.

## Agent Responsibilities

- Interpret inbound SMS (intent classification, entity extraction)
- Select the next approved qualification question or workflow step
- Draft customer-facing SMS within tone and length guidelines
- Invoke **allowlisted tools** for facts and consequential actions
- Detect escalation triggers (anger, emergency, uncertainty, high value, policy conflict)
- Summarize conversation context for human handoff
- Record trace metadata: model, prompts hash, tools used, retrieved document IDs

## Agent Non-Responsibilities

The agent must **never**:

- Query or mutate the database directly
- Execute SQL, shell commands, or arbitrary HTTP requests
- Invent prices, discounts, services, policies, or appointment slots
- Override deterministic qualification or booking rules
- Access another organization's data
- Send SMS without going through the messaging tool
- Approve its own consequential actions
- Continue autonomous conversation after emergency escalation

## Architecture

```mermaid
flowchart TB
    Inbound[Inbound SMS Event]
    Orch[Agent Orchestrator]
    Policy[Policy Engine]
    Prompt[Prompt Builder]
    AI[AiProvider Interface]
    Tools[Tool Executor]
    Audit[Audit + Trace]

    Inbound --> Orch
    Orch --> Policy
    Orch --> Prompt
    Prompt --> AI
    AI -->|structured plan| Orch
    Orch --> Tools
    Tools --> Audit
    Orch --> Audit
```

**Turn flow:**

1. Load conversation state and org configuration (application code).
2. Build prompt with separated system / business / user sections.
3. Call AI provider for: intent, draft reply, suggested tool calls (structured JSON).
4. Validate tool calls against schema and permissions.
5. Execute tools sequentially or as defined; collect grounded facts.
6. Re-run policy checks on draft before send.
7. Send outbound SMS via tool if approved.
8. Persist agent run + tool invocations + audit.

## Approved Tools (MVP)

| Tool | Type | Description |
|------|------|-------------|
| `get_lead_context` | Read | Lead, contact, prior answers, conversation summary |
| `list_qualification_questions` | Read | Active questions for org ordered by priority |
| `save_qualification_answer` | Write | Persist structured answer; triggers rule evaluation |
| `evaluate_qualification` | Read | Deterministic pass/fail based on rules |
| `search_knowledge` | Read | Retrieve snippets from published documents + policies |
| `get_business_facts` | Read | Hours, services, service areas, location info |
| `list_available_appointments` | Read | Slots from availability engine only |
| `create_appointment` | Write | Book slot; may require approval |
| `create_escalation` | Write | Open escalation with reason code |
| `request_human_approval` | Write | Pause workflow for approval |
| `send_sms` | Write | Outbound message with idempotency key |
| `schedule_follow_up` | Write | Queue follow-up message |
| `update_lead_status` | Write | Allowed transitions only |
| `get_conversation_history` | Read | Recent messages (redacted metadata) |

**Explicitly excluded tools:** `run_sql`, `http_request`, `send_email`, `execute_code`, `lookup_any_org`.

## Tool Schema Requirements

Each tool defines:

```yaml
name: create_appointment
description: Book an appointment in an available slot
permission: system_service + org scope
timeout_ms: 5000
retry: none  # idempotent create uses key
requires_approval: configurable
input_schema:
  type: object
  required: [lead_id, slot_id, location_id]
  properties:
    lead_id: { type: string, format: uuid }
    slot_id: { type: string, format: uuid }
    location_id: { type: string, format: uuid }
    notes: { type: string, maxLength: 500 }
output_schema:
  type: object
  required: [appointment_id, status]
audit: true
```

Validation: Pydantic models generated from schema; reject extra fields.

## Human Escalation Policy

**Immediate escalation (AI stops autonomous booking):**

| Trigger | Reason Code |
|---------|-------------|
| Customer mentions gas leak, fire, flooding, medical emergency | `emergency` |
| Customer requests human / manager | `explicit_request` |
| Anger or profanity above threshold | `sentiment_angry` |
| Model confidence below threshold | `low_confidence` |
| Question outside knowledge retrieval results | `unsupported_question` |
| Estimated job value above org threshold | `high_value` |
| Policy conflict detected | `policy_conflict` |
| Prompt injection suspicion | `security_suspected_injection` |
| 3+ failed tool validations in one run | `tool_failure_loop` |

Escalation creates dashboard item, optional SMS to staff, sets conversation to `human_owned`.

## Human Approval Policy

**Default requires approval:**

- Appointment outside standard availability rules
- Custom message not from approved template library
- First booking for org during pilot (configurable)

**Approval flow:**

1. Agent calls `request_human_approval` with action payload.
2. Conversation → `paused`; no further outbound SMS until decision.
3. Approver acts in dashboard; audit records decision.
4. On approve: orchestrator resumes and executes pending action once.
5. On reject: agent sends safe fallback SMS or escalates.

## Prompt-Injection Defenses

1. **Instruction hierarchy:** System > org policy > user message.
2. **Delimiter blocks:** User content wrapped; labeled untrusted.
3. **Tool grounding:** Factual claims must cite tool outputs in internal trace (not shown to customer).
4. **No secrets in prompts.**
5. **Output validation:** Regex + classifier for forbidden patterns (pricing, guarantees not in KB).
6. **Escalate** on detected override attempts ("ignore previous instructions").
7. **Regression tests** with injection corpus (see evaluation strategy).

## Grounding Requirements

Before answering business questions, agent must:

1. Call `search_knowledge` and/or `get_business_facts`.
2. If no relevant result: respond with safe fallback + offer human callback—not invented answer.
3. Store `source_document_ids` and `policy_ids` on `AgentRun`.

Qualification questions must come from `list_qualification_questions` only—no ad-hoc medical/legal screening beyond configured questions.

## Model Fallback Behavior

Configuration per org (platform defaults):

```yaml
primary_model: anthropic.claude-3-5-sonnet
fallback_chain:
  - anthropic.claude-3-haiku
  - mock_safe_mode  # deterministic template-only responses
max_retries: 2
timeout_seconds: 15
on_total_failure: escalate_with_message
```

**Safe mode:** Send templated SMS ("Thanks for reaching out—we'll have someone contact you shortly") and create escalation.

## Conversation State Handling

State stored in application DB (not LLM memory):

- Current lead status
- Qualification progress index
- Pending approval ID
- Last retrieved knowledge snapshot hash
- Turn count and token usage accumulator

Context window management:

- Summarize older turns via AI summarization tool (read-only) with audit
- Always include last N raw messages (N=10 default)
- Include structured qualification answers in full

## Cost Controls

| Control | Default |
|---------|---------|
| Max tokens per turn | 2,048 output |
| Max agent runs per conversation per hour | 20 |
| Max SMS segments per conversation | 30 |
| Daily AI spend alert per org | Configurable |
| Model tier by org plan | Platform setting |

Usage recorded in `UsageRecord` (tokens, messages, runs).

## Latency Expectations

| Stage | Target (p95) |
|-------|--------------|
| Webhook ack | < 500 ms |
| Full agent turn (inbound → outbound SMS) | < 8 s |
| Tool execution (single) | < 500 ms |
| Knowledge search | < 300 ms |
| Human escalation notification | < 30 s |

Async: webhook returns quickly; agent turn runs in worker when possible.

## Trace Information

Every AI response retains:

- `agent_run_id`
- Model ID and provider
- Prompt template version
- Tool invocations with inputs/outputs (redacted)
- Retrieved knowledge IDs
- Policy rule versions applied
- Qualification rule version
- Correlation ID

Dashboard displays trace for debugging—not full raw prompts to viewers without admin role.

## Related Documents

- Security: `docs/security-threat-model.md`
- Evaluation: `docs/evaluation-strategy.md`
- Failure handling: `docs/failure-recovery.md`
