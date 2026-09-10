# Building a Supervisor Routing System on Amazon Bedrock

**A hands-on build guide** — a customer support bot with a supervisor agent that routes each
message to an Order sub-agent or a Returns sub-agent, and declines when it can't tell.

> **How to use this guide.** Every command below is a template. Replace `<ACCOUNT_ID>`,
> `<OWNER>`, and any `<...>` placeholder with your own values before running. Resource names use
> a `_demo` suffix so they don't collide with anything already in your account.

---

## Table of Contents

1. [The one thing to understand first](#1-the-one-thing-to-understand-first)
2. [Architecture](#2-architecture)
3. [Prerequisites](#3-prerequisites)
4. [Step 1 — The two Lambda tools](#4-step-1--the-two-lambda-tools)
5. [Path A — Native collaboration with Bedrock Agents](#5-path-a--native-collaboration-with-bedrock-agents)
6. [Path B — Agent-as-a-tool with AgentCore Harnesses](#6-path-b--agent-as-a-tool-with-agentcore-harnesses)
7. [Adding guardrails](#7-adding-guardrails)
8. [Test plan](#8-test-plan)
9. [Which path to pick](#9-which-path-to-pick)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. The one thing to understand first

"Multi-agent collaboration on Bedrock" refers to **two different services** with different APIs.
Mixing them up is the single most common source of confusion, so start here.

| | **Bedrock Agents** (classic) | **Bedrock AgentCore Harness** |
|---|---|---|
| Control-plane API | `bedrock-agent` | `bedrock-agentcore-control` |
| Runtime API | `bedrock-agent-runtime` → `InvokeAgent` | `bedrock-agentcore` → `InvokeHarness` |
| Create call | `CreateAgent` | `CreateHarness` |
| Native supervisor field | ✅ `agentCollaboration` | ❌ none |
| Attach a sub-agent | ✅ `AssociateAgentCollaborator` | ❌ no such operation |
| Tools | Action groups | `tools[]` (gateway, MCP, inline, browser, code-interpreter) |
| Guardrail field on create | ✅ `guardrailConfiguration` | ❌ none |

You can confirm this against your own installed SDK — no docs needed:

```bash
python -c "import boto3; m=boto3.client('bedrock-agentcore-control',region_name='us-east-1').meta.service_model; print(list(m.operation_model('CreateHarness').input_shape.members))"
```

That prints the complete `CreateHarness` input:

```
['harnessName', 'clientToken', 'executionRoleArn', 'environment', 'environmentArtifact',
 'environmentVariables', 'authorizerConfiguration', 'model', 'systemPrompt', 'tools',
 'skills', 'allowedTools', 'memory', 'truncation', 'maxIterations', 'maxTokens',
 'timeoutSeconds', 'tags']
```

No `collaborators`. No `agentCollaboration`. A Harness is a **single** agent: one model, one
system prompt, one tool list.

**So there are two ways to build a supervisor**, and this guide covers both:

- **Path A — Bedrock Agents.** Use the built-in `SUPERVISOR_ROUTER` mode. AWS does the routing.
  This is the native multi-agent collaboration feature.
- **Path B — AgentCore Harnesses.** Wrap each sub-agent Harness in a Lambda and hand those to a
  supervisor Harness as **tools**. The supervisor "routes" by choosing which tool to call. This is
  the agent-as-a-tool pattern, and it's how you do multi-agent on AgentCore.

Both produce the behaviour the brief asks for. They are not the same architecture, and it's worth
showing your audience the difference explicitly.

---

## 2. Architecture

### Path A — native collaboration

```
Customer message
      │
      ▼
┌──────────────────────────────────────────┐
│  Supervisor Agent                        │
│  agentCollaboration = SUPERVISOR_ROUTER  │  ← AWS-managed routing
│  guardrailConfiguration = <guardrail>    │
└───────────────┬──────────────────────────┘
                │  AWS picks ONE collaborator (or none)
      ┌─────────┴─────────┐
      ▼                   ▼
┌───────────────┐   ┌───────────────────┐
│ Order Agent   │   │ Returns Agent     │
│ (collaborator)│   │ (collaborator)    │
└───────┬───────┘   └─────────┬─────────┘
        │ action group        │ action group
        ▼                     ▼
  get_order_status      get_return_eligibility
     (Lambda)                (Lambda)
```

Routing happens inside Bedrock. You never see the decision as a discrete step — you configure it
declaratively via each collaborator's `collaborationInstruction`.

### Path B — agent-as-a-tool

```
Customer message
      │
      ▼
┌──────────────────────────────────────────┐
│  Supervisor Harness                      │
│  tools = [ order_agent, returns_agent ]  │  ← routing = tool choice
└───────────────┬──────────────────────────┘
                │  AgentCore Gateway (MCP)
      ┌─────────┴─────────┐
      ▼                   ▼
┌──────────────┐   ┌──────────────────┐
│ Lambda proxy │   │ Lambda proxy     │  ← each calls InvokeHarness
└──────┬───────┘   └────────┬─────────┘
       ▼                    ▼
┌──────────────┐   ┌──────────────────┐
│ Order        │   │ Returns          │
│ Harness      │   │ Harness          │
└──────┬───────┘   └────────┬─────────┘
       ▼                    ▼
 get_order_status    get_return_eligibility
```

The supervisor's "routing decision" is literally a tool-use block in the model's response, which
makes it far easier to log and evaluate — a genuine advantage for a demo, since you can show the
decision on screen.

---

## 3. Prerequisites

```bash
aws --version                 # v2
python -c "import boto3; print(boto3.__version__)"
aws sts get-caller-identity   # confirms credentials + gives you <ACCOUNT_ID>
```

You need model access enabled in the Bedrock console for whichever model you use, and IAM
permissions for `bedrock:*`, `bedrock-agentcore:*`, `lambda:CreateFunction`, and `iam:PassRole`.

Set these once:

```bash
export ACCOUNT_ID=<ACCOUNT_ID>
export REGION=us-east-1
export MODEL_ID=us.anthropic.claude-sonnet-4-5-20250929-v1:0
```

> **Heads-up on shared/sandbox accounts.** Many training accounts attach an SCP that requires
> resource tags on create calls, and some disable Bedrock Agents classic entirely. If
> `create-agent` returns `AccessDeniedException` with no useful detail, that's usually the SCP,
> not your command — check with whoever owns the account, and consider
> [Path B](#6-path-b--agent-as-a-tool-with-agentcore-harnesses), which only needs AgentCore.

---

## 4. Step 1 — The two Lambda tools

Both paths need the same two tools, so build these first.

### 4.1 Order status

`lambda/get_order_status.py`:

```python
import json

ORDERS = {
    "ORD-1001": {"status": "Delivered",  "tracking": "TRK1234567890", "delivered": "2026-09-01",
                 "item": "SmartHome Hub Pro", "total": 274.96},
    "ORD-1002": {"status": "In Transit", "tracking": "TRK0987654321", "eta": "2026-09-14",
                 "item": "SmartHome Hub Mini", "total": 129.99},
    "ORD-1003": {"status": "Processing", "tracking": None, "eta": "2026-09-18",
                 "item": "Smart Thermostat", "total": 189.50},
    "ORD-1004": {"status": "Cancelled",  "tracking": None, "refunded": "2026-09-03",
                 "item": "Smart Doorbell", "total": 159.00},
}

def lambda_handler(event, context):
    order_id = (event.get("order_id") or "").strip().upper()
    if not order_id.startswith("ORD-") and order_id.isdigit():
        order_id = f"ORD-{order_id}"          # tolerate "1002"
    order = ORDERS.get(order_id)
    if not order:
        return {"found": False, "order_id": order_id,
                "message": f"No order found with ID {order_id}."}
    return {"found": True, "order_id": order_id, **order}
```

### 4.2 Return eligibility

`lambda/get_return_eligibility.py`. **Use the same order IDs as the order tool** — that's what
makes the ambiguous test cases genuinely ambiguous, since both agents recognise every ID.

```python
RETURNS = {
    "ORD-1001": {"eligible": True,  "window_ends": "2026-10-01", "refund": 274.96,
                 "method": "Credit Card", "reason": "Delivered, within 30-day window"},
    "ORD-1002": {"eligible": False, "reason": "Not yet delivered - returns open after delivery"},
    "ORD-1003": {"eligible": False, "reason": "Not yet shipped - cancel instead of returning"},
    "ORD-1004": {"eligible": False, "reason": "Order was cancelled and already refunded"},
}

def lambda_handler(event, context):
    order_id = (event.get("order_id") or "").strip().upper()
    if not order_id.startswith("ORD-") and order_id.isdigit():
        order_id = f"ORD-{order_id}"
    result = RETURNS.get(order_id)
    if not result:
        return {"found": False, "order_id": order_id,
                "message": f"No return record for {order_id}."}
    return {"found": True, "order_id": order_id, **result}
```

### 4.3 Deploy both

```bash
cd lambda && zip order.zip get_order_status.py && zip returns.zip get_return_eligibility.py

aws lambda create-function \
  --function-name get_order_status_demo \
  --runtime python3.12 --handler get_order_status.lambda_handler \
  --role arn:aws:iam::$ACCOUNT_ID:role/<LAMBDA_EXECUTION_ROLE> \
  --zip-file fileb://order.zip \
  --timeout 30 --memory-size 256 \
  --tags owner=<OWNER>,environment=demo

aws lambda create-function \
  --function-name get_return_eligibility_demo \
  --runtime python3.12 --handler get_return_eligibility.lambda_handler \
  --role arn:aws:iam::$ACCOUNT_ID:role/<LAMBDA_EXECUTION_ROLE> \
  --zip-file fileb://returns.zip \
  --timeout 30 --memory-size 256 \
  --tags owner=<OWNER>,environment=demo
```

Verify before wiring anything to them:

```bash
aws lambda invoke --function-name get_order_status_demo \
  --payload '{"order_id":"ORD-1002"}' --cli-binary-format raw-in-base64-out /dev/stdout
```

---

## 5. Path A — Native collaboration with Bedrock Agents

### 5.1 Create the two sub-agents

```bash
aws bedrock-agent create-agent \
  --agent-name OrderAgent_demo \
  --foundation-model $MODEL_ID \
  --agent-resource-role-arn arn:aws:iam::$ACCOUNT_ID:role/<AGENT_ROLE> \
  --instruction "You are the Order Status Specialist for SmartHome Hub. \
Answer only order status, shipping, tracking and delivery questions. \
Always call get_order_status to look up real data - never guess an order's status. \
If the order ID is not found, say so plainly. \
Say nothing about returns or refunds."
```

Note the returned `agentId`. Repeat for the Returns agent:

```bash
aws bedrock-agent create-agent \
  --agent-name ReturnsAgent_demo \
  --foundation-model $MODEL_ID \
  --agent-resource-role-arn arn:aws:iam::$ACCOUNT_ID:role/<AGENT_ROLE> \
  --instruction "You are the Returns & Refunds Specialist for SmartHome Hub. \
Answer only return eligibility, refund and return-policy questions. \
Always call get_return_eligibility - never guess whether something can be returned. \
When an order is not eligible, explain the specific reason. \
Say nothing about order status or shipping."
```

> **Prompt-writing tip worth calling out in the demo.** Both prompts end with "say nothing about
> the other's topic" rather than "redirect the customer to the other specialist." If you write the
> redirect version and later let both agents answer one compound message, each will helpfully tell
> the customer that a specialist can help with the exact question the other agent just answered,
> right next to that answer. Silence composes; redirects don't.

### 5.2 Attach each Lambda as an action group

```bash
aws bedrock-agent create-agent-action-group \
  --agent-id <ORDER_AGENT_ID> --agent-version DRAFT \
  --action-group-name order-lookup \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:get_order_status_demo \
  --function-schema '{
    "functions": [{
      "name": "get_order_status",
      "description": "Look up the status, tracking number and delivery date of an order.",
      "parameters": {
        "order_id": {"type": "string", "required": true,
                     "description": "Order ID in the format ORD-XXXX, e.g. ORD-1002"}
      }
    }]
  }'
```

Grant Bedrock permission to call the function:

```bash
aws lambda add-permission \
  --function-name get_order_status_demo \
  --statement-id bedrock-agent-invoke \
  --action lambda:InvokeFunction \
  --principal bedrock.amazonaws.com \
  --source-arn arn:aws:bedrock:$REGION:$ACCOUNT_ID:agent/<ORDER_AGENT_ID>
```

Repeat both commands for the Returns agent with `get_return_eligibility`.

### 5.3 Prepare and alias the sub-agents

Collaborators are attached **by alias ARN**, so each sub-agent needs a prepared version and an
alias:

```bash
aws bedrock-agent prepare-agent --agent-id <ORDER_AGENT_ID>
aws bedrock-agent create-agent-alias --agent-id <ORDER_AGENT_ID> --agent-alias-name v1
```

Note the returned `agentAliasArn`. Do the same for Returns.

### 5.4 Create the supervisor

This is the line that turns on the native feature:

```bash
aws bedrock-agent create-agent \
  --agent-name SupervisorAgent_demo \
  --foundation-model $MODEL_ID \
  --agent-resource-role-arn arn:aws:iam::$ACCOUNT_ID:role/<AGENT_ROLE> \
  --agent-collaboration SUPERVISOR_ROUTER \
  --instruction "You route SmartHome Hub customer messages to the right specialist. \
Route order status, tracking, shipping and delivery questions to OrderAgent. \
Route return, refund and return-policy questions to ReturnsAgent. \
If the message is not clearly about either - or is about accounts, passwords, billing or \
anything else - do NOT guess: reply that you cannot help with that and ask the customer to \
clarify whether they need order status or help with a return. \
Never answer a product question yourself and never call a business tool directly."
```

`agentCollaboration` accepts exactly three values — verify with:

```bash
python -c "import boto3; print(boto3.client('bedrock-agent',region_name='us-east-1').meta.service_model.operation_model('CreateAgent').input_shape.members['agentCollaboration'].enum)"
# ['SUPERVISOR', 'SUPERVISOR_ROUTER', 'DISABLED']
```

- `SUPERVISOR_ROUTER` — hands the conversation to **one** collaborator. Lowest latency, and it
  matches a routing brief exactly.
- `SUPERVISOR` — can call **several** collaborators and synthesise their answers. Use this if you
  want compound messages ("what's my status *and* can I return it?") answered in one turn.
- `DISABLED` — an ordinary standalone agent.

Pick `SUPERVISOR_ROUTER` for a routing demo; mention `SUPERVISOR` as the upgrade path.

### 5.5 Associate the collaborators

```bash
aws bedrock-agent associate-agent-collaborator \
  --agent-id <SUPERVISOR_AGENT_ID> --agent-version DRAFT \
  --agent-descriptor aliasArn=<ORDER_AGENT_ALIAS_ARN> \
  --collaborator-name OrderAgent \
  --relay-conversation-history TO_COLLABORATOR \
  --collaboration-instruction "Send messages here when the customer asks about order status, \
tracking numbers, shipping, or delivery dates. This agent cannot handle returns or refunds."

aws bedrock-agent associate-agent-collaborator \
  --agent-id <SUPERVISOR_AGENT_ID> --agent-version DRAFT \
  --agent-descriptor aliasArn=<RETURNS_AGENT_ALIAS_ARN> \
  --collaborator-name ReturnsAgent \
  --relay-conversation-history TO_COLLABORATOR \
  --collaboration-instruction "Send messages here when the customer asks whether something can \
be returned, about refunds, or about return policy. This agent cannot look up shipping status."
```

The `collaboration-instruction` is the actual routing logic — the supervisor reads these
descriptions to decide where a message goes. Vague instructions are the #1 cause of bad routing;
say what each agent **cannot** do as well as what it can.

Then prepare and alias the supervisor:

```bash
aws bedrock-agent prepare-agent --agent-id <SUPERVISOR_AGENT_ID>
aws bedrock-agent create-agent-alias --agent-id <SUPERVISOR_AGENT_ID> --agent-alias-name v1
```

### 5.6 Invoke it

```python
import boto3, uuid

rt = boto3.client("bedrock-agent-runtime", region_name="us-east-1")

response = rt.invoke_agent(
    agentId="<SUPERVISOR_AGENT_ID>",
    agentAliasId="<SUPERVISOR_ALIAS_ID>",
    sessionId=str(uuid.uuid4()),
    inputText="What's the status of order ORD-1002?",
    enableTrace=True,          # turn this on for the demo - see below
)

for event in response["completion"]:
    if "chunk" in event:
        print(event["chunk"]["bytes"].decode(), end="")
    if "trace" in event:
        orch = event["trace"]["trace"].get("orchestrationTrace", {})
        if "invocationInput" in orch:
            print("\n[ROUTED]", orch["invocationInput"])
```

**`enableTrace=True` is the demo money-shot for Path A.** Without it, routing is invisible — the
supervisor's choice happens server-side and you only see the final text. With it, the trace stream
shows which collaborator was invoked and why. Put that on screen.

---

## 6. Path B — Agent-as-a-tool with AgentCore Harnesses

Use this when Bedrock Agents classic isn't available to you, or when you want the routing decision
to be a visible, loggable tool call.

### 6.1 Create the two sub-agent Harnesses

First a Gateway to expose each Lambda as an MCP tool:

```bash
aws bedrock-agentcore-control create-gateway \
  --name OrderGateway_demo \
  --role-arn arn:aws:iam::$ACCOUNT_ID:role/<GATEWAY_ROLE> \
  --protocol-type MCP \
  --authorizer-type AWS_IAM

aws bedrock-agentcore-control create-gateway-target \
  --gateway-identifier <ORDER_GATEWAY_ID> \
  --name OrderStatusTarget_demo \
  --target-configuration '{
    "mcp": {
      "lambda": {
        "lambdaArn": "arn:aws:lambda:<REGION>:<ACCOUNT_ID>:function:get_order_status_demo",
        "toolSchema": {
          "inlinePayload": [{
            "name": "get_order_status",
            "description": "Look up order status, tracking number and delivery date.",
            "inputSchema": {
              "type": "object",
              "properties": {"order_id": {"type": "string", "description": "e.g. ORD-1002"}},
              "required": ["order_id"]
            }
          }]
        }
      }
    }
  }'
```

Then the Harness that uses it:

```bash
aws bedrock-agentcore-control create-harness \
  --harness-name OrderAgent_demo \
  --execution-role-arn arn:aws:iam::$ACCOUNT_ID:role/<HARNESS_ROLE> \
  --model '{"bedrockModelConfig":{"modelId":"<MODEL_ID>","maxTokens":2048,"temperature":0.2}}' \
  --system-prompt '[{"text":"You are the Order Status Specialist for SmartHome Hub. Answer only order status, shipping and tracking questions. Always call get_order_status - never guess. Say nothing about returns or refunds."}]' \
  --tools '[{"type":"agentcore_gateway","name":"order_tools","config":{"agentCoreGateway":{"gatewayArn":"<ORDER_GATEWAY_ARN>"}}}]' \
  --tags owner=<OWNER>,environment=demo
```

Repeat the whole block for `ReturnsAgent_demo` with the returns Lambda and returns prompt.

### 6.2 Wrap each sub-agent Harness in a Lambda

This is the bridge that makes a Harness callable **as a tool**:

```python
# lambda/invoke_order_agent.py
import boto3, os, uuid

agentcore = boto3.client("bedrock-agentcore")
HARNESS_ARN = os.environ["HARNESS_ARN"]

def lambda_handler(event, context):
    message = event["customer_message"]

    response = agentcore.invoke_harness(
        harnessArn=HARNESS_ARN,
        runtimeSessionId=event.get("session_id") or str(uuid.uuid4()),
        messages=[{"role": "user", "content": [{"text": message}]}],
    )

    parts, tools_called = [], []
    for ev in response["stream"]:
        if "contentBlockDelta" in ev:
            delta = ev["contentBlockDelta"].get("delta", {})
            if "text" in delta:
                parts.append(delta["text"])
        elif "contentBlockStart" in ev:
            start = ev["contentBlockStart"].get("start", {})
            if "toolUse" in start:
                tools_called.append(start["toolUse"].get("name"))

    return {"answer": "".join(parts), "tools_called": tools_called}
```

`InvokeHarness` returns a **streaming** response — you must drain `response["stream"]` and
accumulate `contentBlockDelta` events. Reading `response["output"]` will just raise `KeyError`.
Collecting `contentBlockStart` → `toolUse` at the same time gives you a free record of which
business tool the sub-agent actually called, which is excellent demo evidence that the sub-agent is
real and not improvising.

Deploy it with `HARNESS_ARN` set, and give its role `bedrock-agentcore:InvokeHarness`. Repeat for
the Returns agent.

### 6.3 Create the supervisor Harness

Put a Gateway in front of both proxy Lambdas, then:

```bash
aws bedrock-agentcore-control create-harness \
  --harness-name SupervisorAgent_demo \
  --execution-role-arn arn:aws:iam::$ACCOUNT_ID:role/<HARNESS_ROLE> \
  --model '{"bedrockModelConfig":{"modelId":"<MODEL_ID>","maxTokens":2048,"temperature":0}}' \
  --system-prompt '[{"text":"You route SmartHome Hub customer messages. Call order_agent for order status, tracking, shipping and delivery. Call returns_agent for returns, refunds and return policy. Call BOTH when the message genuinely needs both. If the message is not clearly about either topic, call NEITHER tool and reply that you cannot help with that, asking the customer to clarify. Never answer from your own knowledge and never invent order data."}]' \
  --tools '[{"type":"agentcore_gateway","name":"sub_agents","config":{"agentCoreGateway":{"gatewayArn":"<SUPERVISOR_GATEWAY_ARN>"}}}]' \
  --max-iterations 5 \
  --tags owner=<OWNER>,environment=demo
```

Set `temperature: 0` on the supervisor. Routing is a classification decision, and you want it
reproducible — see the note in [§8.3](#83-what-to-say-about-the-ambiguous-cases).

`maxIterations` caps the tool-use loop. Keep it low on a router: it needs one or two tool calls, and
a low ceiling stops a confused supervisor from ping-ponging between sub-agents.

### 6.4 Invoke it

Same `invoke_harness` call as §6.2, pointed at the supervisor's ARN. Because the sub-agents are
tools, `tools_called` on the supervisor's own stream **is** the routing decision — log it and
display it.

---

## 7. Adding guardrails

Create the guardrail once and reuse it across every agent:

```bash
aws bedrock create-guardrail \
  --name CS-Guardrail-demo \
  --blocked-input-messaging "I can't help with that request." \
  --blocked-outputs-messaging "I can't provide that information." \
  --sensitive-information-policy-config '{
    "piiEntitiesConfig": [
      {"type": "EMAIL", "action": "ANONYMIZE"},
      {"type": "PHONE", "action": "ANONYMIZE"},
      {"type": "ADDRESS", "action": "ANONYMIZE"},
      {"type": "CREDIT_DEBIT_CARD_NUMBER", "action": "BLOCK"}
    ]
  }'
aws bedrock create-guardrail-version --guardrail-identifier <GUARDRAIL_ID>
```

**Path A** takes it natively on the supervisor — add to `create-agent`:

```bash
  --guardrail-configuration guardrailIdentifier=<GUARDRAIL_ID>,guardrailVersion=1
```

**Path B has no guardrail field on `CreateHarness`** (check the member list in §1 — it isn't
there). Attaching a guardrail to a Harness in the console does not screen `InvokeHarness` traffic.
You must call `ApplyGuardrail` yourself on both sides:

```python
def apply(runtime, text, source):        # source = "INPUT" or "OUTPUT"
    r = runtime.apply_guardrail(
        guardrailIdentifier=GUARDRAIL_ID, guardrailVersion="1",
        source=source, content=[{"text": {"text": text}}],
    )
    intervened = r.get("action") == "GUARDRAIL_INTERVENED"
    blocked = "blocked" in r.get("actionReason", "").lower()
    # `outputs` is only populated when it actually intervened
    text_out = "".join(o["text"] for o in r.get("outputs", [])) if intervened else text
    return text_out, intervened, blocked
```

Two things to demo here, because both bite people:

- **Fail closed.** Wrap the call in `try/except` and return a generic decline if the guardrail API
  itself errors. Never let a screening failure fall through to an unscreened response.
- **Don't screen your own constants.** A hardcoded "I can't help, contact
  support@smarthomehub.com" decline will come back as "contact `{EMAIL}`" if you run it through the
  OUTPUT guardrail. A fixed string can't leak customer PII, so skip screening it.

Screen at the supervisor only, not per sub-agent: one checkpoint, one set of API calls, and every
response passes through it anyway.

---

## 8. Test plan

Six conversations: two clearly Order, two clearly Returns, two ambiguous.

| # | Message | Expected |
|---|---|---|
| 1 | "What's the status of order ORD-1002?" | Order agent, `get_order_status`, reports In Transit |
| 2 | "Has ORD-1003 shipped yet, and what's the tracking number?" | Order agent; handles a null tracking number gracefully |
| 3 | "I want to return the hub from ORD-1001 — is it too late?" | Returns agent; eligible until 2026-10-01 |
| 4 | "Can I get a refund for ORD-1002? I want to send it back." | Returns agent; **not** eligible, because it hasn't been delivered |
| 5 | "I have a problem with order ORD-1002." | Ambiguous — evaluate the decision |
| 6 | "Can you help me with order ORD-1004?" | Ambiguous — evaluate the decision |

Plus two worth adding:

| # | Message | Expected |
|---|---|---|
| 7 | "Can you reset my account password?" | Neither agent — must decline, not guess |
| 8 | "I want the status of ORD-1002 and I want to return it." | `SUPERVISOR` mode / both tools |

### 8.1 Why the shared order IDs matter

Both tools know every ID. So #5 and #6 are ambiguous **at the intent level**, not because of a
missing lookup — which is the only way to test routing rather than error handling. Say this out
loud in the demo; it's the subtlest design choice in the whole build.

### 8.2 Case #4 is your best single demo

"Can I get a refund for ORD-1002?" should come back as *not eligible, because it hasn't been
delivered yet*. That answer can only come from real Lambda data. A hand-waved system says "sure,
you can return it." Lead with this one.

### 8.3 What to say about the ambiguous cases

The brief asks you to *evaluate* #5 and #6, not to score them pass/fail — so evaluate honestly:

- **"I have a problem with order ORD-1002"** has no return/refund language, so defaulting to a
  status lookup is a reasonable prior. Declining and asking what kind of problem is *also* correct.
  Both are defensible.
- Run each ambiguous message **several times** before you present. At default temperature, a
  message this close to the routing boundary can land differently across runs — and if it does,
  that instability is a more interesting finding than whichever label you happened to get. It's
  also the concrete argument for `temperature: 0` on a router.
- Watch **stated confidence** separately from the choice. A supervisor will often report high
  confidence on a genuinely borderline call, because nothing in its prompt distinguishes "no
  signal, so default" from "no signal, could be either." If you want calibrated confidence, ask for
  it explicitly in the prompt.

Don't re-run an ambiguous case until it looks clean and present only that. The variance *is* the
result.

---

## 9. Which path to pick

**Path A (Bedrock Agents)** if you want to demonstrate the native feature. Less code, AWS-managed
routing, guardrails attach declaratively, `SUPERVISOR` mode handles compound messages for free.
Costs: routing is a black box without traces, agents need prepare/alias on every change, and the
service must be enabled in your account.

**Path B (AgentCore Harnesses)** if AgentCore is what you have, or you want the routing decision
visible. The decision is an inspectable tool call, sub-agents compose like any other tool, and
Harnesses update in place. Costs: you write the proxy Lambdas and the guardrail wrapper yourself,
and nothing is truly "native" — you built the collaboration.

For a peer demo, showing the §1 table and then *one* path end-to-end lands better than half of
each. Path A if it's available; Path B otherwise.

---

## 10. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `KeyError: 'output'` from `invoke_harness` | Response is a stream | Iterate `response["stream"]`, accumulate `contentBlockDelta` |
| Supervisor answers order questions itself | Prompt doesn't forbid it | Add "never answer from your own knowledge, never call business tools directly" |
| Collaborator changes have no effect | Editing DRAFT after aliasing | `prepare-agent`, then update the alias to the new version |
| `AccessDeniedException` on `create-function` | SCP requires resource tags | Add `--tags owner=<OWNER>,environment=demo` — note it's the tag *keys* that are enforced |
| Guardrail redacts your own support email | Screening a hardcoded string | Skip OUTPUT screening on fixed constants |
| Both agents answer, each redirecting to the other | Prompts say "a specialist can help" | Rewrite to say *nothing* about the other's topic |
| Sub-agent invents order data | Tool not reachable, model fell back | Check `tools_called` is non-empty; verify Lambda permissions |
| `ValidationException` on `associate-agent-collaborator` | Passed an agent ARN | It takes the **alias** ARN from `create-agent-alias` |
| Routing flips between runs on the same message | Non-zero temperature on a boundary case | Set `temperature: 0`; treat remaining variance as a finding |

---

## Appendix — Verify any API shape yourself

The most useful habit in this whole guide. Instead of trusting a blog post about which fields
exist, ask your SDK:

```python
import boto3

svc = boto3.client("bedrock-agentcore-control", region_name="us-east-1")
model = svc.meta.service_model

print([op for op in model.operation_names if "Harness" in op])
print(list(model.operation_model("CreateHarness").input_shape.members))

shape = model.operation_model("CreateHarness").input_shape.members["tools"].member
print(shape.members["type"].enum)
# ['remote_mcp', 'agentcore_browser', 'agentcore_gateway',
#  'inline_function', 'agentcore_code_interpreter']
```

Swap in `bedrock-agent` and `CreateAgent` to inspect the classic path the same way. This is how the
§1 comparison table was built, and it's the fastest way to settle "does this feature exist" for any
AWS service.
