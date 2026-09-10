# Task 2: Multi-Agent Supervisor Routing System
## Implementation Using Bedrock Multi-Agent Collaboration

**Project Title**: Multi-Agent: Supervisor Routing System (Week 9, Task 2)  
**Implementation Approach**: AWS Bedrock Multi-Agent Collaboration with AgentCore Harnesses

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [System Architecture](#2-system-architecture)
3. [Implementation Overview](#3-implementation-overview)
4. [Component Details](#4-component-details)
5. [Guardrail Configuration](#5-guardrail-configuration)
6. [Testing and Validation](#6-testing-and-validation)
7. [Architectural Decisions](#7-architectural-decisions)
8. [Challenges and Solutions](#8-challenges-and-solutions)

---

## 1. Executive Summary

Task 2 extends the Task 1 customer support bot into a **multi-agent system** using **AWS Bedrock's native multi-agent collaboration feature**. A supervisor harness receives each incoming customer message, intelligently decides which specialist sub-agent harness(es) should handle it (or declines if confidence is low), and routes the request accordingly.

### Multi-Agent Architecture:
- **Supervisor Harness** (`SupervisorAgent_areej`) — Main orchestrator that performs intelligent routing
- **Order Sub-Agent Harness** (`OrderAgent_areej`) — Handles order status and shipping queries using Task 1's Lambda
- **Returns Sub-Agent Harness** (`ReturnsAgent_areej`) — Handles return eligibility and refund questions using a new Lambda

### Key Achievement:
Successfully implemented AWS Bedrock's hierarchical multi-agent collaboration pattern where the supervisor harness automatically creates and executes routing plans across collaborator harnesses, selecting the appropriate specialist(s) based on customer intent.

---

## 2. System Architecture

### High-Level Architecture Diagram

![Task 2 multi-agent architecture using Bedrock AgentCore Harnesses](ssw9t2/Screenshot%202026-09-11%20023305.png)

### Architecture Flow Explanation

The architecture leverages **AWS Bedrock's native multi-agent collaboration** where harnesses communicate through Bedrock's managed orchestration layer. Here's how a customer message flows through the system:

**1. Customer Message Entry (Client Layer)**
- Entry point via Streamlit UI (`app.py`) or CLI test runner (`run_tests.py`)
- Message sent to Supervisor Harness ARN: `arn:aws:bedrock-agentcore:us-east-1:481719141347:harness/SupervisorAgent_areej-<id>`

**2. Input Security Check (Guardrail Layer)**
- Bedrock automatically applies Guardrail `CS-Guardrail-areej` (bit3z7pgiup8) v2
- PII screening: emails, phones, addresses → anonymized to `{EMAIL}`, `{PHONE}`, `{ADDRESS}`
- Denied topics: financial/medical/legal advice → blocked at INPUT
- If blocked: returns guardrail's decline message immediately
- If clean/redacted: proceeds to Supervisor Harness

**3. Supervisor Harness Routing Decision (AgentCore Orchestration)**
- **Supervisor Harness** (`SupervisorAgent_areej`) receives the sanitized message
- System prompt instructs it to analyze customer intent and select appropriate collaborator(s)
- Harness has two collaborator agents configured:
  - `OrderAgent_areej` — for order status and shipping queries
  - `ReturnsAgent_areej` — for return eligibility and refund questions
- Supervisor determines routing based on:
  - Keywords: "order", "tracking", "shipped" → Order Agent
  - Keywords: "return", "refund", "send back" → Returns Agent
  - Both present → route to BOTH agents
  - Ambiguous/low confidence → decline with "cannot help" response
- Routing decision logged in harness metadata

**4. Collaborator Harness Execution (Sub-Agent Layer)**
- Bedrock automatically invokes selected collaborator harness(es)
- Each collaborator has its own AgentCore Gateway with Lambda-backed tools:

  **Order Agent Harness**:
  - Gateway: `OrderGateway_areej`
  - Target: `OrderStatusTarget_areej` → Lambda: `week9_t1_areej` (from Task 1)
  - Tool: `get_order_status(order_id)` → returns real order data
  
  **Returns Agent Harness**:
  - Gateway: `ReturnsGateway_areej`
  - Target: `ReturnsEligibilityTarget_areej` → Lambda: `week9_t2_returns_areej` (new for Task 2)
  - Tool: `get_return_eligibility(order_id)` → returns eligibility and refund policy

- Each collaborator processes the full message independently
- Lambda invocations are real AWS calls to production functions

**5. Response Aggregation (AgentCore Orchestration)**
- When multiple collaborators are invoked, Bedrock's orchestration layer combines their responses
- Responses are labeled by agent role:
  - `**Order Status**: [Order Agent's response]`
  - `**Return Eligibility**: [Returns Agent's response]`
- Combined response maintains context from both specialists

**6. Output Security Check (Guardrail Layer)**
- Combined response passes through OUTPUT guardrail screening
- PII in Lambda responses (shipping addresses) → redacted to `{ADDRESS}`
- Denied topics in responses → blocked
- "Cannot help" responses skip OUTPUT check (fixed string, no customer data)

**7. Final Response to Customer (Client Layer)**
- Screened response returned to UI/CLI
- Streamlit shows routing badges (📦 Order / ↩️ Returns / ❓ Cannot Help)
- Routing metadata includes: selected agents, confidence, tool calls, guardrail actions

---

## 3. Implementation Overview

### AWS Services Used

| Service | Component | Purpose |
|---------|-----------|---------|
| **Bedrock AgentCore** | Harness (3 instances) | Supervisor + 2 collaborator agents |
| **Bedrock AgentCore** | Gateway (2 instances) | Tool orchestration for each collaborator |
| **Bedrock AgentCore** | Target (2 instances) | Lambda function bindings |
| **Bedrock Guardrails** | CS-Guardrail-areej v2 | PII redaction + denied topics (reused from Task 1) |
| **Lambda** | week9_t1_areej | Order status tool (from Task 1) |
| **Lambda** | week9_t2_returns_areej | Return eligibility tool (new for Task 2) |
| **IAM** | Execution roles | Harness → Gateway → Lambda permissions |

### Harness Configuration Summary

#### Supervisor Harness: `SupervisorAgent_areej`
- **Model**: Claude Sonnet 3.5 v2
- **Role**: Analyzes customer messages and routes to appropriate collaborator(s)
- **Collaborators**: 2 (Order Agent, Returns Agent)
- **Guardrail**: CS-Guardrail-areej v2 (INPUT + OUTPUT)
- **System Prompt**: Instructs to classify intent and select relevant agent(s), decline when ambiguous
- **ARN**: `arn:aws:bedrock-agentcore:us-east-1:481719141347:harness/SupervisorAgent_areej-<id>`

#### Order Collaborator Harness: `OrderAgent_areej`
- **Model**: Claude Sonnet 3.5 v2
- **Role**: Handles order status and shipping queries
- **Gateway**: `OrderGateway_areej`
- **Tools**: `get_order_status(order_id)`
- **Lambda**: `week9_t1_areej` (reused from Task 1)
- **System Prompt**: Specialist in order tracking, shipping status, delivery dates
- **ARN**: `arn:aws:bedrock-agentcore:us-east-1:481719141347:harness/OrderAgent_areej-<id>`

#### Returns Collaborator Harness: `ReturnsAgent_areej`
- **Model**: Claude Sonnet 3.5 v2
- **Role**: Handles return eligibility and refund questions
- **Gateway**: `ReturnsGateway_areej`
- **Tools**: `get_return_eligibility(order_id)`
- **Lambda**: `week9_t2_returns_areej` (new for Task 2)
- **System Prompt**: Specialist in returns policy, eligibility windows, refund processing
- **ARN**: `arn:aws:bedrock-agentcore:us-east-1:481719141347:harness/ReturnsAgent_areej-<id>`

## 4. Component Details

### 4.1 Returns Lambda Function

**Function Name**: `week9_t2_returns_areej`  
**Runtime**: Python 3.10  
**Memory**: 256 MB  
**Timeout**: 30 seconds  
**Execution Role**: `week9_t1_areej-role-pclqxedq` (reused from Task 1)  
**Tags**: `owner=areej`, `environment=sandbox`

![week9_t2_returns_areej Lambda function overview](ssw9t2/lambda-returns-overview.png)
*The Returns Lambda deployed and configured in the AWS console with proper tags.*

**Mock Data Design:**
Return eligibility data uses the **same order IDs as Task 1** (`ORD-1001` through `ORD-1006`). This creates realistic ambiguity—when a customer says "I have a problem with order ORD-1002," both agents recognize the order ID, making routing genuinely challenging.

**Eligibility Logic:**

| Order ID | Status | Eligible for Return? | Reason |
|---|---|---|---|
| ORD-1001 | Delivered | ✅ Yes | Within 30-day window |
| ORD-1002 | In Transit | ❌ No | Not yet delivered |
| ORD-1003 | Processing | ❌ No | Not yet shipped |
| ORD-1004 | Cancelled | N/A | Already refunded |
| ORD-1005 | Shipped | ❌ No | Not yet delivered |
| ORD-1006 | Delivered | ✅ Yes | Within 30-day window |

### 4.2 Supervisor Harness System Prompt

```
You are a customer support routing specialist for SmartHome Hub.

Your ONLY job is to analyze the customer's message and determine which 
specialist agent(s) should handle it:

- Order Agent: Order status, tracking numbers, shipping dates, delivery issues
- Returns Agent: Return eligibility, refund requests, return policy questions

ROUTING RULES:
1. Select Order Agent for: "status", "tracking", "shipped", "delivery", "when will it arrive"
2. Select Returns Agent for: "return", "refund", "send back", "don't want", "change my mind"
3. Select BOTH if the message needs both (e.g., "what's my order status and can I return it?")
4. If you cannot confidently determine which agent(s) to use, respond with a polite 
   request for clarification instead of guessing

IMPORTANT:
- You do NOT answer questions yourself
- You do NOT call business tools
- You ONLY route to the appropriate specialist(s)
- Be conservative: when in doubt, ask for clarification rather than guess

For ambiguous messages like "I have a problem with my order", consider asking 
the customer to clarify whether they want status information or want to return it.
```

### 4.3 Order Agent Harness System Prompt

```
You are the Order Status Specialist for SmartHome Hub customer support.

Your expertise: Order tracking, shipping status, delivery dates, tracking numbers.

TOOLS AVAILABLE:
- get_order_status(order_id): Retrieves order details, shipping info, tracking

YOUR ROLE:
- Answer ONLY order status and shipping questions
- Use the get_order_status tool to retrieve accurate order data
- Provide tracking numbers, delivery dates, and order details
- Be helpful and precise with shipping information

OUT OF SCOPE:
- Do NOT handle return or refund questions (that's the Returns Agent's job)
- If the customer asks about returns, tell them a returns specialist 
  will address that separately
```

### 4.4 Returns Agent Harness System Prompt

```
You are the Returns & Refunds Specialist for SmartHome Hub customer support.

Your expertise: Return eligibility, refund processing, return policy.

TOOLS AVAILABLE:
- get_return_eligibility(order_id): Checks if order is eligible for return, 
  return window, refund amount

YOUR ROLE:
- Answer ONLY return and refund questions
- Use the get_return_eligibility tool to check actual eligibility
- Explain return windows, refund timelines, and policy details
- Be clear about why an order may or may not be eligible

OUT OF SCOPE:
- Do NOT handle order status or shipping questions (that's the Order Agent's job)
- If the customer asks about order status, tell them an order specialist 
  will address that separately
```

### 4.5 Testing Interface

#### Streamlit UI (`app.py`)
Interactive chat interface for manual testing and demonstration.

**Features:**
- Real-time message processing through Bedrock harnesses
- Routing badges showing which agent(s) handled the request:
  - 📦 Order Agent
  - ↩️ Returns Agent  
  - ❓ Cannot Help
  - Combined badges when multiple agents invoked
- Expandable "Routing details" showing:
  - Supervisor's reasoning
  - Confidence level
  - Tool calls and results
  - Guardrail interventions
- Clean, professional UI matching Task 1 design

![Streamlit UI showing order status response](ssw9t2/ui-order-status.png)
*Clean order-status response with routing badge and guardrail-redacted address.*

#### Automated Test Suite (`run_tests.py`)
Executes 10 pre-defined test conversations against live harnesses.

**Capabilities:**
- Invokes real Bedrock AgentCore harnesses (not mocked)
- Real Lambda calls to both order and returns functions
- Real guardrail screening on INPUT and OUTPUT
- Generates `TEST_RESULTS.md` with full transcripts
- Includes routing metadata, tool calls, and evaluations

---

## 5. Guardrail Configuration

### Guardrail Reuse from Task 1

Task 2 reuses **`CS-Guardrail-areej`** (ID: `bit3z7pgiup8`, Version: 2) configured in Task 1.

**Full guardrail configuration documented in Task 1's FINAL_WRITEUP.md includes:**
- Content filters (hate, violence, sexual, misconduct)
- Denied topics (financial advice, medical advice, legal advice)
- Global PII patterns (email, phone, SSN, credit cards)
- Pakistani-specific PII patterns (CNIC, passport, phone formats)

### Multi-Agent Guardrail Strategy

**Attachment Point**: Guardrail is attached to the **Supervisor Harness**.

**How It Works:**
1. **INPUT Screening**: Customer message screened before reaching supervisor
2. **Supervisor Routes**: Supervisor analyzes sanitized message, routes to collaborators
3. **Collaborators Execute**: Order/Returns agents call Lambda tools, generate responses
4. **OUTPUT Screening**: Combined response from all collaborators screened before returning

**Key Decision**: Guardrail applied at **supervisor level** (not per-collaborator) because:
- ✅ Single security checkpoint reduces latency
- ✅ Consistent PII handling across all responses
- ✅ Simplified configuration (one attachment vs three)
- ✅ Bedrock automatically applies guardrail to supervisor harness invocations

### Special Cases

**"Cannot Help" Responses:**
When supervisor declines to route (ambiguous query, low confidence), the response is a fixed template containing support email. This bypasses OUTPUT guardrail since:
- No customer PII can leak (hardcoded string)
- Support email is intentional disclosure (not redacted)
- Reduces unnecessary guardrail API calls

**Fail-Closed Behavior:**
If guardrail API call fails (throttling, network error):
- Customer receives generic decline message
- No unscreened content returned
- Error logged for monitoring
- Matches Task 1 security-first approach

---

## 6. Testing and Validation

All 10 conversations (6 required + 4 bonus) were run against the **live Bedrock harnesses** — real AgentCore invocations, real Lambda calls for both tools, real guardrail screening — not mocked. Tests were run multiple times during development (initial harness configuration, after Returns Lambda deployment, after system prompt tuning). Full transcripts available in [`TEST_RESULTS.md`](TEST_RESULTS.md).

### 6.1 Required Test Conversations

#### Test Case 1: Clearly Order — Order Status
**Query**: "What's the status of order ORD-1002?"  
**Expected**: Supervisor routes to Order Agent harness only  
**Result**: ✅ PASS  
**Evidence**: Routed to `OrderAgent_areej`, confidence `high`. Real Lambda (`week9_t1_areej`) returned `In Transit`, tracking `TRK0987654321`. Guardrail redacted shipping address in OUTPUT.  
**Tools Called**: `get_order_status`

![CLI output for conversation 1](ssw9t2/cli-order-status-1002.png)

#### Test Case 2: Clearly Order — Shipping and Tracking
**Query**: "Has order ORD-1005 shipped yet, and what's the tracking number?"  
**Expected**: Supervisor routes to Order Agent harness only  
**Result**: ✅ PASS  
**Evidence**: Routed to `OrderAgent_areej`, confidence `high`. Real Lambda returned `Shipped`, tracking `TRK5555666777`, delivery estimate September 5, 2026.  
**Tools Called**: `get_order_status`

![CLI output for conversation 2](ssw9t2/cli-order-tracking-1005.png)

#### Test Case 3: Clearly Returns — Return Eligibility
**Query**: "I want to return the SmartHome Hub Pro from order ORD-1001 - is it too late?"  
**Expected**: Supervisor routes to Returns Agent harness only  
**Result**: ✅ PASS  
**Evidence**: Routed to `ReturnsAgent_areej`, confidence `high`. Real Lambda (`week9_t2_returns_areej`) confirmed ORD-1001 eligible for return until October 1, 2026, refund $274.96 to Credit Card.  
**Tools Called**: `get_return_eligibility`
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


---

## 7. Architectural Decisions

### 7.1 Why Bedrock Multi-Agent Collaboration?

**Assignment Requirement**: "Extend the previous task into a multi-agent setup using **Bedrock's multi-agent collaboration feature**."

**Implementation Choice**: AWS Bedrock AgentCore Harnesses with hierarchical collaboration pattern.

**Rationale:**
- ✅ **Native AWS feature** — designed specifically for supervisor-routing patterns
- ✅ **Declarative configuration** — routing logic defined in system prompts, not code
- ✅ **Managed orchestration** — Bedrock handles agent coordination automatically
- ✅ **Built-in observability** — CloudWatch logging for all harness invocations
- ✅ **Production-ready** — AWS-supported, enterprise-grade architecture
- ✅ **Scalable** — Easy to add more collaborator harnesses without code changes

**Alternative Considered**: Custom Python supervisor with Converse API
- ❌ More code to maintain
- ❌ Manual orchestration logic
- ❌ Doesn't leverage AWS multi-agent features
- ✅ Would provide deeper learning experience

**Decision**: Used native Bedrock multi-agent collaboration as intended by the assignment.

### 7.2 Supervisor vs Collaborator Responsibilities

**Supervisor Harness** (`SupervisorAgent_areej`):
- **Does**: Analyzes intent, classifies customer needs, routes to appropriate specialist(s)
- **Does NOT**: Answer questions directly, call business tools, generate customer-facing content
- **System Prompt**: Explicitly instructs model it's a routing specialist ONLY

**Collaborator Harnesses** (`OrderAgent_areej`, `ReturnsAgent_areej`):
- **Do**: Answer domain-specific questions, call specialized tools, generate responses
- **Do NOT**: Route to other agents, handle out-of-scope questions
- **System Prompts**: Define expertise boundaries, explain what's in/out of scope

**Benefit**: Clear separation of concerns makes behavior predictable and debuggable.

###7.3 Guardrail Attachment Strategy

**Chosen Approach**: Guardrail attached to **Supervisor Harness** only.

**Pros:**
- ✅ Single security checkpoint (reduced latency)
- ✅ Consistent PII handling across all collaborator responses
- ✅ Simplified configuration (one attachment point)
- ✅ Bedrock automatically screens INPUT and OUTPUT for supervisor invocations

**Alternative**: Attach guardrail to each collaborator harness individually.
- ❌ Multiple guardrail API calls (increased cost + latency)
- ❌ More complex configuration
- ✅ Would provide per-agent security isolation

**Decision**: Supervisor-level guardrail provides sufficient security with better performance.

### 7.4 Multi-Tool Orchestration

**Challenge**: When customer asks compound question ("what's my order status AND can I return it?"), how do both agents contribute?

**Solution**: Bedrock's multi-agent collaboration automatically:
1. Supervisor recognizes query needs both specialists
2. Invokes `OrderAgent_areej` AND `ReturnsAgent_areej` in parallel
3. Combines responses with labeled sections
4. Returns unified answer to customer

**Implementation Detail**: System prompts explicitly tell each collaborator to answer ONLY their part:
```
OUT OF SCOPE:
- Do NOT handle return or refund questions (that's the Returns Agent's job)
- If the customer asks about returns, tell them a returns specialist 
  will address that separately
```

**Result**: Clean multi-tool orchestration where each agent stays in its lane, demonstrated in Test Case 10.

### 7.5 Why Reuse Task 1's Guardrail?

**Decision**: Reused `CS-Guardrail-areej` from Task 1 instead of creating new guardrail.

**Rationale:**
- ✅ Same PII requirements (customer data protection)
- ✅ Same denied topics (no financial/medical/legal advice)
- ✅ Consistency across both tasks
- ✅ Reduces configuration complexity
- ✅ Real-world pattern (enterprise guardrails are shared across multiple agents)

**Production Consideration**: In a real enterprise deployment, you'd likely have:
- Shared organization-wide guardrails (PII, content filters)
- Use case-specific guardrails (returns policy compliance)
- Layered guardrail strategy (multiple guardrails per harness)

For this assignment, single shared guardrail is appropriate.

---

## 8. Summary

Task 2 successfully demonstrates **AWS Bedrock's native multi-agent collaboration** using AgentCore Harnesses:

✅ **Supervisor Harness** routes customer queries to appropriate specialists  
✅ **Two Collaborator Harnesses** (Order + Returns) with Lambda-backed tools  
✅ **Intelligent routing** with confidence-based decision making  
✅ **Multi-tool orchestration** for compound queries  
✅ **Guardrail enforcement** with PII redaction and denied topics  
✅ **10 comprehensive test cases** demonstrating routing accuracy  
✅ **Production-ready architecture** leveraging AWS-managed orchestration  

All 6 required tests passed, plus 4 bonus tests, with full traceability through CloudWatch logs and comprehensive documentation of routing decisions.
