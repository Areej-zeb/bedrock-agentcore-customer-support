"""
Ties together the supervisor and sub-agents behind one entry point,
handle_customer_message(): guardrail(INPUT) -> supervisor routing -> every
sub-agent the supervisor selected, run in order and combined into one reply
(or a cannot-help decline if it selected none) -> guardrail(OUTPUT).

Reuses Task 1's proven guardrail wrapper (client/guarded_harness_client.py)
rather than reimplementing PII/denied-topic screening from scratch.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from client.guarded_harness_client import _apply_guardrail  # noqa: E402  (cross-module reuse, see above)

import boto3  # noqa: E402

from sub_agents import run_order_agent, run_returns_agent  # noqa: E402
from supervisor import route  # noqa: E402

REGION = "us-east-1"
PROFILE = "sandbox"

SAFETY_CHECK_UNAVAILABLE_MESSAGE = (
    "I'm sorry, I'm having trouble processing your request safely right now. "
    "Please try again in a moment, or contact support@smarthomehub.com for immediate assistance."
)

CANNOT_HELP_MESSAGE = (
    "I'm not confident I can route your message to the right team. Could you clarify whether this is "
    "about an existing order's status/shipping, or about a return/refund? You can also reach a human "
    "agent at support@smarthomehub.com."
)

AGENT_LABELS = {"order_agent": "Order Status", "returns_agent": "Return Eligibility"}


def new_session():
    return boto3.Session(profile_name=PROFILE, region_name=REGION)


def _run_agent(destination, bedrock_runtime, lambda_client, message):
    if destination == "order_agent":
        return run_order_agent(bedrock_runtime, lambda_client, message)
    if destination == "returns_agent":
        return run_returns_agent(bedrock_runtime, lambda_client, message)
    raise ValueError(f"Unknown destination: {destination}")


def handle_customer_message(message, session=None):
    """
    Returns (final_text, meta). meta records the routing decision, any tool
    calls made, and guardrail activity - enough detail to judge whether the
    supervisor's routing was sensible.

    If the supervisor selects more than one sub-agent (a compound message
    like "what's the status of my order and can I return it"), each is run
    in turn on the full message and their replies are combined under clearly
    labeled sections - each sub-agent still only answers its own part (see
    sub_agents.py's system prompts).
    """
    session = session or new_session()
    bedrock_runtime = session.client("bedrock-runtime")
    lambda_client = session.client("lambda")

    try:
        safe_input, input_intervened, input_blocked = _apply_guardrail(bedrock_runtime, message, "INPUT")
    except Exception:
        return SAFETY_CHECK_UNAVAILABLE_MESSAGE, {"stage": "input", "action": "guardrail_error"}

    if input_blocked:
        return safe_input, {"stage": "input", "action": "blocked", "input_intervened": input_intervened}

    decision = route(bedrock_runtime, safe_input)
    destinations = [d for d in decision.get("destinations") or [] if d in AGENT_LABELS]

    if not destinations:
        # Fixed string, not model/tool output - skip the OUTPUT guardrail call so it
        # doesn't redact our own support email as if it were customer PII.
        return CANNOT_HELP_MESSAGE, {
            "routing": decision,
            "tool_calls": [],
            "input_intervened": input_intervened,
            "action": "cannot_help",
        }

    tool_calls = []
    sections = []
    for destination in destinations:
        reply, calls = _run_agent(destination, bedrock_runtime, lambda_client, safe_input)
        tool_calls.extend(calls)
        sections.append(f"**{AGENT_LABELS[destination]}**\n{reply}" if len(destinations) > 1 else reply)

    raw_reply = "\n\n---\n\n".join(sections)

    try:
        safe_output, output_intervened, output_blocked = _apply_guardrail(bedrock_runtime, raw_reply, "OUTPUT")
    except Exception:
        return SAFETY_CHECK_UNAVAILABLE_MESSAGE, {
            "stage": "output",
            "action": "guardrail_error",
            "routing": decision,
            "input_intervened": input_intervened,
            "tool_calls": tool_calls,
        }

    final_text = safe_output if output_intervened else raw_reply

    meta = {
        "routing": decision,
        "tool_calls": tool_calls,
        "input_intervened": input_intervened,
        "output_intervened": output_intervened,
        "action": "blocked" if output_blocked else ("masked" if output_intervened else "passthrough"),
    }
    return final_text, meta
