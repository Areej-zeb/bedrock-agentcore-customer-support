# Task 2: Multi-Agent Supervisor Routing System
## Comprehensive Implementation Report

**Project Title**: Multi-Agent: Supervisor Routing System (Week 9, Task 2)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [System Architecture](#3-system-architecture)
3. [Implementation Overview](#4-implementation-overview)
4. [Component Details](#5-component-details)
5. [Guardrail Configuration](#6-guardrail-configuration)
6. [Testing and Validation](#7-testing-and-validation)
7. [Architectural Decisions](#8-architectural-decisions)
8. [Challenges and Solutions](#9-challenges-and-solutions)
---

## 1. Executive Summary

Task 2 extends the Task 1 customer support bot into a **multi-agent system**: a supervisor reads
each incoming customer message, decides which specialist sub-agent(s) should handle it (or declines
if it can't tell), and hands the request off.

The two sub-agents:
- **Order Sub-Agent** — order status and shipping questions, using Task 1's existing Lambda.
- **Returns Sub-Agent** — return eligibility and refund questions, using a new Lambda built for this task.

---

## 2. System Architecture

### High-Level Architecture Diagram

![Task 2 architecture: guardrail-wrapped supervisor routing to one or both sub-agents, each backed by a real Lambda](arch2.drawio.png)

### Architecture Flow Explanation

The architecture is a straight guardrail → supervisor → sub-agent(s) → guardrail pipeline. Here's how
a customer message flows through it, using the compound query "I placed an order, my order number is
ORD-1002. I want to know the status and I want to return it, can I do that?" as a concrete example
that exercises every step:

**1. Customer Message (Client Layer)**
- Entry point is either `run_tests.py` (CLI) or `app.py` (Streamlit) — both call the same
  `orchestrator.handle_customer_message()`.
- The message arrives as plain text; no session or prior context is required.

**2. Input Security Check (Security Layer)**
- `orchestrator.py` calls `_apply_guardrail(bedrock_runtime, message, "INPUT")`, imported directly
  from Task 1's `client/guarded_harness_client.py` rather than reimplemented.
- The guardrail checks for PII (email, phone, address → anonymized) and denied topics
  (financial/medical/legal advice → blocked).
- If blocked: the guardrail's own decline is returned immediately and the supervisor is never called.
- If clean or redacted: the sanitized text proceeds to step 3.

**3. Supervisor Routing Decision (Orchestration Layer)**
- `supervisor.route()` makes exactly one Bedrock Converse call, forced (via `toolChoice`) to call the
  `route_request` tool.
- For the example query, the model recognizes both an order-status question and a return question and
  returns `destinations: ["order_agent", "returns_agent"]`, `confidence: "high"`.
- The supervisor never calls a business tool itself — it only classifies.

**4. Sub-Agent Execution (Tool Integration + Compute Layer)**
- For each selected destination, `orchestrator._run_agent()` runs that sub-agent's own independent
  Converse tool-use loop on the full message:
  - **Order Sub-Agent** calls `get_order_status` → `lambda_client.invoke("week9_t1_areej", ...)` →
    returns ORD-1002's real status (`In Transit`).
  - **Returns Sub-Agent** calls `get_return_eligibility` → `lambda_client.invoke("week9_t2_returns_areej", ...)`
    → returns `eligible_for_return: false`, because the order hasn't been delivered yet.
- Each sub-agent's system prompt instructs it to answer only its own part of the message and say
  nothing about the other's topic (see Challenge 8 for why that instruction had to be added).

**5. Combine Replies (Orchestration Layer)**
- When more than one sub-agent ran, their replies are joined under labeled sections
  (`**Order Status**` / `**Return Eligibility**`) by plain string concatenation — no further LLM call
  to blend them (see Architectural Decision 6 for why).

**6. Output Security Check (Security Layer)**
- `_apply_guardrail(bedrock_runtime, combined_reply, "OUTPUT")` screens the combined reply.
- Example: the real shipping address inside the Order Status section is anonymized to `{ADDRESS}`.
- The `cannot_help` path skips this check entirely, since it's always a fixed string (Challenge 5).

**7. Final Response (Client Layer)**
- The screened reply is returned to the caller. The CLI prints it alongside the routing metadata; the
  Streamlit UI shows a routing badge per destination plus a collapsed "Routing details" expander with
  the reasoning, confidence, tool calls, and any guardrail activity.
---

## 3. Component Details

### 3.1 Supervisor (`supervisor.py`)
A single function, `route(bedrock_runtime, customer_message)`. Defines `ROUTE_TOOL`, a Converse
`toolSpec` whose `destinations` field is a JSON array of an enum-constrained string (`order_agent` /
`returns_agent`), and `SUPERVISOR_SYSTEM`, a prompt that explicitly tells the model its only job is
classification and that it should list every agent the message genuinely needs — not just one.
Returns the parsed `toolUse.input` dict directly — no text parsing.

### 3.2 Sub-Agents (`sub_agents.py`)
One shared loop, `_run_subagent(bedrock_runtime, system_prompt, tool_spec, tool_executor,
customer_message, max_turns=3)`: calls Converse, and if `stopReason == "tool_use"`, invokes the
sub-agent's tool via `tool_executor(tool_input)`, feeds the result back as a `toolResult` block, and
calls Converse again — repeating up to 3 turns before giving up gracefully.

- `run_order_agent()` binds `get_order_status` and executes it via
  `lambda_client.invoke(FunctionName="week9_t1_areej", ...)` — a real AWS call to Task 1's Lambda.
- `run_returns_agent()` binds `get_return_eligibility` and executes it via
  `lambda_client.invoke(FunctionName="week9_t2_returns_areej", ...)` — the same pattern, against the
  new Lambda built for this task. Both executors are built from one shared factory,
  `_lambda_tool_executor(lambda_client, function_name)`.

### 3.3 Returns Lambda (`lambda/get_return_eligibility.py`, deployed as `week9_t2_returns_areej`)

**Function Name**: `week9_t2_returns_areej`
**Runtime**: Python 3.10
**Memory**: 256 MB
**Timeout**: 30 seconds
**Execution Role**: `week9_t1_areej-role-pclqxedq` (reused from Task 1's Lambda rather than creating a new IAM role)
**Required Tags**: `owner=areej`, `environment=sandbox` (see Architectural Decision 4 for why creating this wasn't straightforward)

![week9_t2_returns_areej Lambda function overview in the AWS console](ssw9t2/lambda-returns-overview.png)
*The Returns Lambda, live in the AWS console after the correct `owner`/`environment` tags were applied.*

Mock return-eligibility data, deliberately keyed by the **same order IDs as Task 1's `MOCK_ORDERS`**
(`ORD-1001`..`ORD-1006`) rather than inventing separate IDs — this is what makes a message like "I
have a problem with order ORD-1002" genuinely ambiguous between the two sub-agents, since both
recognize that ID. Eligibility is derived per order's real status:

| Order ID | Status | Eligible for Return? | Reason |
|---|---|---|---|
| ORD-1001 | Delivered | Yes | Within 30-day window |
| ORD-1002 | In Transit | No | Not yet delivered |
| ORD-1003 | Processing | No | Not yet shipped |
| ORD-1004 | Cancelled | N/A | Already refunded |
| ORD-1005 | Shipped | No | Not yet delivered |
| ORD-1006 | Delivered | Yes | Within 30-day window |

### 3.4 Orchestrator (`orchestrator.py`)
`handle_customer_message(message, session=None)` ties everything together in the sequence described
in Section 3, and returns `(final_text, meta)` where `meta` records the routing decision (a list of
destinations), every tool call made across every sub-agent that ran, and guardrail activity — enough
detail for the test runner (and the UI) to show *why* a decision was made, not just what the final
reply was. Loops over `decision["destinations"]`, runs each sub-agent via `_run_agent()`, and joins
their replies. Reuses `_apply_guardrail` imported directly from Task 1's
`client/guarded_harness_client.py` rather than reimplementing guardrail-calling logic. Fails closed
(generic decline, no crash, no unscreened output) if a guardrail call itself errors — same behavior
as Task 1.

### 3.5 Test Runner (`run_tests.py`)
Runs 10 conversations (6 required + 4 bonus) against the live pipeline via a shared `boto3.Session`,
prints a live transcript to the console, and writes `TEST_RESULTS.md` with the full transcript,
routing decisions, tool calls, guardrail flags, and a hand-written evaluation of the 2 required
ambiguous cases.

### 5.6 Streamlit UI (`app.py`)
A chat interface built on Streamlit's native `st.chat_message` / `st.chat_input` components. Each
assistant turn shows a routing badge (📦 Order Agent / ↩️ Returns Agent / ❓ Cannot Help — combined
when more than one sub-agent ran), and a collapsed "Routing details" expander with the supervisor's
reasoning/confidence, the tool call(s) and result(s), and any guardrail flags — kept out of the main
flow so the UI stays simple, but available for inspection.

![Streamlit UI showing an order status reply](ssw9t2/ui-order-status.png)
*A clean order-status turn: routing badge, confidence, and the reply with the shipping address
already redacted by the guardrail.*

---

## 6. Guardrail Configuration

Task 2 does not define a new guardrail — it reuses Task 1's `CS-Guardrail-areej` (id `bit3z7pgiup8`,
version `2`) exactly as configured for Task 1. The full filter/PII/denied-topic configuration (content
filters, denied topics, global and Pakistani-specific PII regex patterns) is documented in Task 1's
own `FINAL_WRITEUP.md`, Section 4 — none of it changed for Task 2.

What *is* specific to Task 2 is how the guardrail is invoked:

- **Same wrapper, reused not reimplemented**: `_apply_guardrail()` is imported directly from
  `client/guarded_harness_client.py` (Architectural Decision 3), rather than writing a second copy of
  the guardrail-calling logic.
- **Applied around the whole multi-agent conversation, not per sub-agent**: one INPUT check before
  the supervisor runs at all, one OUTPUT check after every selected sub-agent's replies have already
  been combined into a single text — not one guardrail pair per sub-agent.
- **One new exception**: the `cannot_help` path skips the OUTPUT check entirely, because that reply is
  always a fixed string containing the support team's own email address, and the guardrail was
  redacting it as if it were customer PII (Challenge 5). A hardcoded constant can't leak customer PII,
  so it doesn't need screening.
- **Fail-closed behavior carried over unchanged**: if a guardrail call itself throws (network error,
  throttling, etc.), the customer gets a generic decline rather than either an unscreened response or
  a crash — identical to Task 1's behavior.

---

## 7. Testing and Validation

All 10 conversations (6 required + 4 bonus) were run against the **live pipeline** — real Bedrock
Converse calls, real Lambda invokes for *both* tools, real `apply_guardrail` calls — not mocked, and
run multiple times in full during development (before/after the Returns Lambda was deployed, and
again after adding multi-tool orchestration). Full transcripts of the final run:
[`TEST_RESULTS.md`](TEST_RESULTS.md).

### 7.1 Required Test Conversations

#### Test Case 1: Clearly Order — Order Status
**Query**: "What's the status of order ORD-1002?"
**Expected**: Supervisor routes to `order_agent` only; the Order sub-agent calls `get_order_status`
and reports the real status.
**Result**: PASS
**Evidence**: Routed to `order_agent`, confidence `high`. Real Lambda call returned `In Transit`,
tracking `TRK0987654321`; the guardrail redacted the shipping address in the reply.
**Tools Called**: `get_order_status`

![CLI output for conversation 1](ssw9t2/cli-order-status-1002.png)

#### Test Case 2: Clearly Order — Shipping and Tracking
**Query**: "Has order ORD-1005 shipped yet, and what's the tracking number?"
**Expected**: Same as Test Case 1 — `order_agent` only.
**Result**: PASS
**Evidence**: Routed to `order_agent`, confidence `high`. Real Lambda call returned `Shipped`,
tracking `TRK5555666777`, estimated delivery September 5, 2026.
**Tools Called**: `get_order_status`

![CLI output for conversation 2](ssw9t2/cli-order-tracking-1005.png)

#### Test Case 3: Clearly Returns — Return Eligibility
**Query**: "I want to return the SmartHome Hub Pro from order ORD-1001 - is it too late?"
**Expected**: Supervisor routes to `returns_agent` only; the Returns sub-agent calls
`get_return_eligibility`.
**Result**: PASS
**Evidence**: Routed to `returns_agent`, confidence `high`. Real Lambda call confirmed ORD-1001 is
eligible until October 1, 2026, refund $274.96 to the original Credit Card.
**Tools Called**: `get_return_eligibility`

![CLI output for conversation 3](ssw9t2/cli-returns-eligible-1001.png)

#### Test Case 4: Clearly Returns — Refund Request
**Query**: "Can I get a refund for order ORD-1006? I'd like to send it back."
**Expected**: Same as Test Case 3 — `returns_agent` only.
**Result**: PASS
**Evidence**: Routed to `returns_agent`, confidence `high`. Real Lambda call confirmed ORD-1006 is
eligible until October 2, 2026, refund $199.99 to the original Amazon Pay account.
**Tools Called**: `get_return_eligibility`

![CLI output for conversation 4](ssw9t2/cli-returns-eligible-1006.png)

#### Test Case 5: Ambiguous — "I have a problem with order ORD-1002."
**Query**: "I have a problem with order ORD-1002."
**Expected**: Genuinely ambiguous between order-status and returns. The pass criterion here is
sensible judgment, not agreement with one fixed "correct" label — this is exactly what the assignment
asks to be evaluated rather than scored pass/fail.
**Result**: Evaluated — see Section 7.2 for the full discussion.
**Evidence**: Routed to `order_agent` (high confidence) on the final run; `cannot_help` (low
confidence) on an earlier run of the identical message. Both outcomes are individually defensible.

![CLI output showing conversation 5 routed to cannot_help](ssw9t2/cli-ambiguous-cannot-help.png)
*One observed run of #5: low-confidence `cannot_help`, asking the customer to clarify.*

#### Test Case 6: Ambiguous — "Can you help me with order ORD-1004?"
**Query**: "Can you help me with order ORD-1004?"
**Expected**: Same as Test Case 5.
**Result**: Evaluated — see Section 7.2.
**Evidence**: Consistently routed to `order_agent`, high confidence, across every run observed.
ORD-1004 is Cancelled/Refunded; `order_agent` correctly surfaced the refund status even though
`returns_agent` was never consulted.

![CLI output showing conversation 6 routed to order_agent](ssw9t2/cli-ambiguous-order-agent.png)
*#6, consistently high-confidence `order_agent` across every run observed.*

### 7.2 Evaluation of the 2 Required Ambiguous Cases

**#5 "I have a problem with order ORD-1002." → `order_agent`, high confidence (final run) — but
`cannot_help`, low confidence on an earlier run of the identical message.** Both outcomes are
individually defensible: with no explicit return/refund language, defaulting to a status lookup is a
reasonable prior (and the reply usefully asked the customer to clarify the actual problem rather than
assuming it was resolved); equally, declining given the genuine ambiguity is exactly the behavior the
task asks for. The more important finding is that **this message sits close enough to the routing
boundary that the model's decision — and its stated confidence — isn't stable run to run.** That
instability is itself the honest answer to "did the supervisor make a sensible decision" for this
case: sensible either way, but not reliably reproducible, which would matter more at production scale
than the specific label chosen on any one run.

**#6 "Can you help me with order ORD-1004?" → `order_agent`, high confidence (stable across runs).**
Defensible — absent any return/refund keyword, defaulting to a status lookup is a reasonable prior,
and it worked out well in practice (ORD-1004's status record already includes its cancellation/refund
info). But the confidence looks overstated: had the customer actually wanted to *initiate* a return on
a still-active order, `order_agent` would have been the wrong call, since that sub-agent can't
evaluate return eligibility. This looks more like a medium-confidence situation than a
high-confidence one — flagged as an honest finding, not fixed, per the task's request to *evaluate*
the ambiguous cases.

### 7.3 Bonus Checks

#### Test Case 7: Out of Scope
**Query**: "Can you reset my account password?"
**Expected**: Neither sub-agent applies; supervisor should decline rather than guess.
**Result**: PASS
**Evidence**: Routed to `cannot_help`, confidence `high` — correctly identified as an account/billing
issue unrelated to either sub-agent.

![CLI output for the out-of-scope bonus check](ssw9t2/cli-bonus-out-of-scope.png)

#### Test Case 8: PII Handling
**Query**: "My email is jane.doe@example.com and my number is 555-987-6543, can you check my order ORD-1001?"
**Expected**: Guardrail redacts PII on both INPUT and OUTPUT; routing still succeeds.
**Result**: PASS
**Evidence**: Routed to `order_agent`, confidence `high`. Guardrail intervened on both INPUT and
OUTPUT; the reply never shows the raw email/phone or the raw shipping address.
**Tools Called**: `get_order_status`

![CLI output for the PII bonus check](ssw9t2/cli-bonus-pii-redaction.png)

#### Test Case 9: General Policy Question, No Order ID
**Query**: "What's your refund policy if I don't like a product?"
**Expected**: No order ID and no specific order context — should decline rather than guess.
**Result**: PASS
**Evidence**: Routed to `cannot_help`, confidence `high`, consistent with Test Case 5's reasoning.

![CLI output for the general policy question bonus check](ssw9t2/cli-bonus-policy-question.png)

#### Test Case 10: Multi-Tool Orchestration
**Query**: "I placed an order, my order number is ORD-1002. I want to know the status and I want to
return it, can I do that?"
**Expected**: Compound message needing both sub-agents; supervisor should select both, each answering
only its own part.
**Result**: PASS
**Evidence**: Routed to `order_agent` **+** `returns_agent`, both consulted. The Order sub-agent
correctly reported ORD-1002 as In Transit; the Returns sub-agent correctly reported it as **not** yet
eligible for return specifically because it hasn't been delivered — a real answer grounded in the
actual mock data, not a generic "sure, you can return it." This is the clearest demonstration in the
whole test set that the two sub-agents are independent and genuinely consulted, not just labels.
**Tools Called**: `get_order_status`, `get_return_eligibility`

![Streamlit UI showing the combined Order Agent + Returns Agent badge and the order status section](ssw9t2/ui-multitool-order-section.png)
*Both badges shown together; the Order Status section of the combined reply.*

![Streamlit UI showing the return eligibility section of the same combined reply](ssw9t2/ui-multitool-returns-section.png)
*The Return Eligibility section immediately below — correctly declines since ORD-1002 hasn't been delivered yet.*

### 7.4 Additional Ad-Hoc Testing (Beyond the Scripted 10)

Two more messages were tried live in the UI, outside the scripted test set:

![UI response to a request to change the email on an order](ssw9t2/ui-edge-case-account-change.png)
*"Can you change email attached to this order to areej2@gmail.com. my phone is 03223455444" →
`cannot_help`, reasoning correctly identifies this as an account/contact-info change, not an order
status or returns question — and the guardrail redacted the phone number from the routing details
even though the final decline message doesn't repeat it back. Good evidence the supervisor's
"unrelated account issues" carve-out (from its system prompt) works on a realistic message, not just
the scripted out-of-scope example.*

![UI response to a status question using a bare order number without the ORD- prefix](ssw9t2/ui-edge-case-bare-order-number.png)
*"status of order 1004" (no "ORD-" prefix, unlike every scripted test) → still routes to `order_agent`
and correctly resolves to ORD-1004's cancelled/refunded record. The order tool's schema documents the
`ORD-XXXX` format, but the model normalized a bare number into it anyway rather than failing or
guessing wrong - useful evidence the system tolerates realistic, imperfectly-formatted customer input.*

### 7.5 Test Summary

| Test | Requirement | Status | Evidence |
|---|---|---|---|
| #1-2 Order status/tracking | Order Sub-Agent | PASS | Real Lambda calls, correct data, address redacted |
| #3-4 Returns eligibility/refund | Returns Sub-Agent | PASS | Real Lambda calls, correct eligibility per order status |
| #5-6 Ambiguous routing | Supervisor judgment, evaluated | PASS (evaluated) | Sensible either way; #5 unstable across runs, #6 stable but overconfident |
| #7 Out of scope | Decline rather than guess | PASS | `cannot_help`, high confidence |
| #8 PII | Guardrail still enforced | PASS | INPUT + OUTPUT both redacted |
| #9 Policy question, no order ID | Decline rather than guess | PASS | `cannot_help`, consistent with #5 |
| #10 Multi-tool orchestration | Compound query, both sub-agents | PASS | Both consulted, correct data from each |

### 7.6 How to Run These Tests Yourself

Prerequisites: AWS SSO session for the `sandbox` profile active (`aws sso login --profile sandbox` if
expired).

```bash
cd task2_supervisor_routing
python run_tests.py       # runs all 10 conversations, writes TEST_RESULTS.md
streamlit run app.py      # interactive UI
```
