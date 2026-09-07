# Screenshot Guide for Task 2 Writeup

## Purpose
Document both the working system and the one genuinely interesting debugging story from building
it: the Returns Lambda's `CreateFunction` call looked account-wide blocked at first, and turned out
to need specific resource tags. Capture the before/after, then the working system end to end.

**Status**: captured screenshots live in `ssw9t2/` and are embedded directly in `WRITEUP.md`. Items
marked ✅ DONE below are finished; ⬜ NEEDED items are the remaining gaps (all require either a live
AWS console session or a code editor, which weren't available to capture these programmatically).

---

## Section 1: The Lambda Tagging Discovery (the key finding to document)

### ⬜ NEEDED — Screenshot 1: CreateFunction AccessDenied (before the required tags were known)
**Location**: Terminal - this exact command was run and failed:
```bash
aws lambda create-function --function-name week9_t2_returns_areej --runtime python3.10 \
  --role arn:aws:iam::481719141347:role/service-role/week9_t1_areej-role-pclqxedq \
  --handler lambda_function.lambda_handler --zip-file fileb://<path>.zip \
  --profile sandbox --region us-east-1
```
**What to show**: The full `AccessDenied ... explicit deny in a service control policy: ...p-hfai398g` error text.
**Caption**: "First CreateFunction attempt - looked like an account-wide SCP block"

### ⬜ NEEDED — Screenshot 2: CreateFunction succeeding with the correct tags
**Location**: Terminal - the same command, with `--tags owner=areej,environment=sandbox` added.
**What to show**: The successful `FunctionArn`/`State: Pending` JSON response.
**Caption**: "Same command, correct owner/environment tags - the SCP was a tagging condition, not a blanket deny"

### Screenshot 3 (optional): Classmates' Lambdas created the same day
**Location**: Terminal - `aws lambda list-functions --profile sandbox --region us-east-1 --query 'Functions[].{Name:FunctionName,LastModified:LastModified}' --output table`
**What to show**: Rows for `amman-week9-returns-policy`, `ReturnsPolicyFunction-ia`, etc.
**Caption**: "Other students hit and solved the same tagging requirement independently"

---

## Section 2: The Two Lambdas + Shared Guardrail

### ⬜ NEEDED — Screenshot 4: Lambda `week9_t1_areej` Overview
**Location**: AWS Lambda -> Functions -> `week9_t1_areej`
**What to show**: Function overview - this is the exact same Lambda from Task 1, now also called by the Order sub-agent.
**Caption**: "Order sub-agent reuses Task 1's Lambda directly via boto3 lambda.invoke()"

### ✅ DONE — Screenshot 5: Lambda `week9_t2_returns_areej` Overview
`ssw9t2/lambda-returns-overview.png` - embedded in WRITEUP.md Section 3.3.
Nice-to-have follow-up: a second shot of Configuration -> Tags showing `owner=areej`,
`environment=sandbox` would make the tagging story even more concrete.

### ⬜ NEEDED — Screenshot 6: Guardrail `CS-Guardrail-areej` Overview
**Location**: AWS Bedrock -> Guardrails -> `CS-Guardrail-areej`
**What to show**: Guardrail overview page (id `bit3z7pgiup8`).
**Caption**: "Same guardrail from Task 1, reused around the supervisor pipeline via the same wrapper pattern"

---

## Section 3: Task 2 Code

### ⬜ NEEDED — Screenshot 7: Project File Structure
**Location**: VS Code / file explorer - `CustomerSupportBot/task2_supervisor_routing/`
**What to show**: The full file tree (`supervisor.py`, `sub_agents.py`, `orchestrator.py`, `lambda/get_return_eligibility.py`, `run_tests.py`, `app.py`).
**Caption**: "Task 2 implementation - a separate, self-contained folder from Task 1"

### ⬜ NEEDED — Screenshot 8: Supervisor Routing Tool
**Location**: `supervisor.py` - the `ROUTE_TOOL` dict and `SUPERVISOR_SYSTEM` prompt
**What to show**: The forced tool-choice `route_request` schema (`destinations` array) and the system prompt telling the model to list every agent needed, not just one.
**Caption**: "Supervisor uses forced tool-choice so every routing decision is structured, not free text"

### ⬜ NEEDED — Screenshot 9: Sub-Agent Tool-Use Loop
**Location**: `sub_agents.py` - the `_run_subagent()` and `_lambda_tool_executor()` functions
**What to show**: The Converse call -> tool_use check -> Lambda invoke -> toolResult loop, and how both sub-agents share the same executor factory.
**Caption**: "Each sub-agent is an independent Converse tool-use loop calling a real Lambda, not just a routed function call"

### ⬜ NEEDED — Screenshot 10: Orchestrator Guardrail Wiring
**Location**: `orchestrator.py` - `handle_customer_message()`
**What to show**: The guardrail(INPUT) -> supervisor -> sub-agent(s) -> combine replies -> guardrail(OUTPUT) flow.
**Caption**: "Full pipeline: guardrail wraps the conversation on both sides, reusing Task 1's wrapper"

---

## Section 4: CLI Test Run (the actual verification)

### ✅ DONE — Screenshot 11: `run_tests.py` Terminal Output - Clearly-Routed Cases
Captured as 4 separate images (one per conversation, more detail than originally asked for) -
embedded in WRITEUP.md Section 6:
- `ssw9t2/cli-order-status-1002.png` (#1)
- `ssw9t2/cli-order-tracking-1005.png` (#2)
- `ssw9t2/cli-returns-eligible-1001.png` (#3)
- `ssw9t2/cli-returns-eligible-1006.png` (#4)

### ✅ DONE — Screenshot 12: `run_tests.py` Terminal Output - Ambiguous Cases
Captured as 2 separate images, embedded in WRITEUP.md next to their evaluation paragraphs:
- `ssw9t2/cli-ambiguous-cannot-help.png` (#5, one observed run)
- `ssw9t2/cli-ambiguous-order-agent.png` (#6)

**Bonus (not originally listed as separate items, captured anyway):**
- `ssw9t2/cli-bonus-out-of-scope.png` (#7)
- `ssw9t2/cli-bonus-pii-redaction.png` (#8)
- `ssw9t2/cli-bonus-policy-question.png` (#9)

### ⬜ NEEDED — Screenshot 13: `TEST_RESULTS.md` Rendered
**Location**: `task2_supervisor_routing/TEST_RESULTS.md` opened in a Markdown preview
**What to show**: The full generated transcript table, plus the "Evaluation of the 2 ambiguous cases" section (including the run-to-run variability note).
**Caption**: "Generated test report with real transcripts and routing-decision evaluation"

---

## Section 5: Streamlit UI

### ⬜ NEEDED — Screenshot 14: UI Welcome Screen
**Location**: `streamlit run app.py` (from inside `task2_supervisor_routing/`), fresh load
**What to show**: The welcome message, sidebar "About" section, and the four quick-test buttons.
**Caption**: "Simple chat UI for exercising the supervisor pipeline interactively"

### ✅ DONE — Screenshot 15: UI - Order Status Query
`ssw9t2/ui-order-status.png` - embedded in WRITEUP.md Section 3.6.

### ⬜ NEEDED — Screenshot 16: UI - Returns Query (Routing Details Expanded)
**Location**: Click "Return eligibility", then expand "Routing details"
**What to show**: The ↩️ Returns Agent badge, reasoning, and the expanded tool call showing `get_return_eligibility(...)` and its full result from the real Lambda.
**Caption**: "Returns sub-agent routing - tool call detail visible in the expander"

### ⬜ NEEDED — Screenshot 17: UI - Ambiguous Query
**Location**: Click "Ambiguous" (or type "I have a problem with order ORD-1002.")
**What to show**: Whichever badge appears (❓ Cannot Help or 📦 Order Agent - this message's routing
isn't fully stable run-to-run, see `WRITEUP.md` Section 6) along with its reasoning/confidence.
**Caption**: "Supervisor's judgment call on a genuinely ambiguous message"
*(the CLI equivalents are already embedded as a stand-in - this would be the UI-styled version)*

### ⬜ NEEDED — Screenshot 18: UI - PII Message
**Location**: Type a message containing an email/phone plus an order ID
**What to show**: The "Guardrail: INPUT redacted" flag in the routing details.
**Caption**: "Guardrail still screens customer PII in the new supervisor pipeline"
*(the CLI equivalent, `cli-bonus-pii-redaction.png`, is already embedded as a stand-in)*

### ✅ DONE — Screenshot 19: UI - Multi-Tool Orchestration (Order + Return in one message)
Captured as 2 images (top/bottom of the same reply), embedded in WRITEUP.md Section 6:
- `ssw9t2/ui-multitool-order-section.png`
- `ssw9t2/ui-multitool-returns-section.png`

---

## Section 6: Ad-hoc edge-case testing (not in the original list - captured anyway, good finds)

### ✅ DONE — UI response to an account/contact-info change request
`ssw9t2/ui-edge-case-account-change.png` - "can you change email attached to this order to
areej2@gmail.com. my phone is 03223455444" -> `cannot_help`, and the guardrail redacted the phone
number in the routing details. Embedded in WRITEUP.md Section 6 ("Additional ad-hoc testing").

### ✅ DONE — UI response to a bare order number (no "ORD-" prefix)
`ssw9t2/ui-edge-case-bare-order-number.png` - "status of order 1004" -> still correctly resolves to
ORD-1004. Embedded in WRITEUP.md Section 6 ("Additional ad-hoc testing").

---

## Screenshot Organization Tips
Same as Task 1's guide: number each screenshot to match the section above, use the suggested caption
verbatim or close to it, and keep the AWS-console ones cropped tight to the relevant panel rather than
full-browser-chrome screenshots.
