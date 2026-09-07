# Task 2: Supervisor Routing System

Multi-agent extension of Task 1: a supervisor reads the customer message and routes it to
whichever sub-agent(s) should handle it - the Order sub-agent (Task 1's Lambda), the Returns
sub-agent (a new Lambda with mock return-policy data), or both if the message genuinely needs
both (e.g. "what's my order status and can I return it?") - or declines if it isn't confident
either fits.

## Why this isn't built with Bedrock's classic multi-agent collaboration feature

That feature requires the classic `AWS::Bedrock::Agent` API, which is closed to new resources in
this sandbox account. AgentCore Runtime/Harness is the account's Bedrock-native alternative, but
Task 1 already surfaced its rough edges for this kind of work (no native guardrail attachment,
cross-session memory leaking) and multi-agent orchestration is explicitly one of the cases Task 1's
own `ARCHITECTURAL_DECISIONS.md` says to skip Harness for. So this is plain Python using Bedrock's
Converse API directly - no framework, no Harness - matching the existing style of
`../client/guarded_harness_client.py`.

## Deploying the Returns Lambda required specific resource tags

While building this, the first `lambda:CreateFunction` attempt for the Returns tool failed with:
```
AccessDeniedException: ... explicit deny in a service control policy: .../p-hfai398g
```
This account's SCP requires `owner` and `environment` resource tags to be present on Lambda
creation - the first attempt didn't carry them (and a retry with different tag keys still didn't
match). Once created with the correct tags, it deploys and runs normally:
```bash
aws lambda create-function \
  --function-name week9_t2_returns_areej \
  --runtime python3.10 \
  --role arn:aws:iam::481719141347:role/service-role/week9_t1_areej-role-pclqxedq \
  --handler lambda_function.lambda_handler \
  --zip-file fileb://<path-to-zipped lambda/get_return_eligibility.py as lambda_function.py> \
  --timeout 30 --memory-size 256 \
  --tags owner=areej,environment=sandbox \
  --profile sandbox --region us-east-1
```
Both sub-agents now call real, independently deployed Lambdas.

## Architecture

```
customer message
      |
      v
apply_guardrail(INPUT) --- blocked? --> decline, nothing else is called
      | safe text
      v
SUPERVISOR (1 Converse call, forced tool-choice -> route_request)
   destinations = subset of {order_agent, returns_agent}  <- a LIST, can be both or empty
      |
      +- order_agent in destinations?   -> Order sub-agent   (Converse tool-use loop -> Lambda week9_t1_areej)
      +- returns_agent in destinations? -> Returns sub-agent (Converse tool-use loop -> Lambda week9_t2_returns_areej)
      +- destinations empty             -> fixed decline message, no sub-agent called
      |
      v (if 1+ sub-agent ran: combine replies into labeled sections, one per destination)
apply_guardrail(OUTPUT) -> final reply
```

**Multi-tool orchestration:** the supervisor's `route_request` tool returns a *list* of destinations,
not a single value, so a compound message like "what's my order status and can I return it?" can
select both sub-agents in one turn. Each sub-agent still only sees and answers its own domain (its
system prompt explicitly tells it to say nothing about the other's topic, since a separate specialist
is already covering it in parallel) - the orchestrator runs each selected sub-agent in turn and joins
their replies under `**Order Status**` / `**Return Eligibility**` headers before the OUTPUT guardrail
check. See conversation #10 in `TEST_RESULTS.md` for a worked example.

Model for every call: `us.anthropic.claude-haiku-4-5-20251001-v1:0` (same model Task 1's Harness
runs). Guardrail: Task 1's `CS-Guardrail-areej` (id `bit3z7pgiup8`, version `2`), applied via the
same `_apply_guardrail` helper imported from `../client/guarded_harness_client.py` - fails closed
(generic decline) if the guardrail call itself errors, same as Task 1.

## Files

- `lambda/get_return_eligibility.py` - Returns Lambda source: mock eligibility data keyed by the
  same order IDs as Task 1's Lambda (ORD-1001..ORD-1006), so a message about one order ID is
  genuinely ambiguous between "where is it" and "can I return it". Deployed as `week9_t2_returns_areej`.
- `supervisor.py` - `route_request` tool spec + `route()`, the supervisor's one classification call.
- `sub_agents.py` - generic Converse tool-use loop + the Order/Returns agent configs, prompts, and
  the shared Lambda-invoking tool executor.
- `orchestrator.py` - `handle_customer_message()`: guardrail -> supervisor -> sub-agent -> guardrail.
- `run_tests.py` - runs the 6 required conversations + 4 bonus checks (including a multi-tool
  orchestration example) against the live pipeline and writes `TEST_RESULTS.md`.
- `app.py` - Streamlit UI over the same `orchestrator.handle_customer_message()`.

## Running it

Prerequisites: AWS SSO session for the `sandbox` profile must be active
(`aws sso login --profile sandbox` if it's expired).

```bash
cd task2_supervisor_routing
python run_tests.py
```

This prints each conversation's routing decision, tool call(s), and final reply, and (re)writes
`TEST_RESULTS.md` with the same detail plus an evaluation of the 2 ambiguous cases.

To try one message interactively:

```bash
python -c "from orchestrator import handle_customer_message as h; print(h('What is the status of order ORD-1001?')[0])"
```

Or run the UI:

```bash
streamlit run app.py
```

## A note on run-to-run variability

The two required ambiguous conversations don't always route identically between runs - one message
("I have a problem with order ORD-1002.") was observed routing to `cannot_help` (low confidence) in
one run and `order_agent` (high confidence) in another. This is expected LLM non-determinism on a
genuinely borderline case, not a bug - see the evaluation section of `TEST_RESULTS.md` for the full
discussion.
