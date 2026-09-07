"""
Supervisor: reads a customer message and decides which sub-agent(s) should
handle it. It never answers the customer itself - it only classifies, using
a forced tool-choice Converse call so the decision is always structured and
parseable (no free-text parsing).

Returns a LIST of destinations, not a single one: a compound message like
"what's the status of my order and can I return it" genuinely needs both the
order_agent and the returns_agent, so the supervisor is allowed to select
either, both, or neither (cannot_help) rather than being forced to pick one.
"""

import json

MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"

ROUTE_TOOL = {
    "toolSpec": {
        "name": "route_request",
        "description": "Classify the customer's message and route it to every specialist sub-agent needed to fully answer it.",
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "destinations": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": ["order_agent", "returns_agent"],
                        },
                        "description": (
                            "Every specialist agent genuinely needed to answer this message, in the order "
                            "they should be consulted. order_agent: order status, shipping, tracking, "
                            "delivery date questions. returns_agent: return eligibility, refunds, exchanges, "
                            "'can I send this back' questions. Include BOTH if the message asks about both "
                            "(e.g. 'what's the status of my order and can I return it' needs order_agent AND "
                            "returns_agent). Leave this EMPTY if the message does not clearly belong to "
                            "either agent, is unrelated (product setup/FAQ, account/billing issues unrelated "
                            "to a specific order, general chit-chat), or you are not confident which agent(s) "
                            "should handle it - do not guess when genuinely unsure."
                        ),
                    },
                    "reasoning": {
                        "type": "string",
                        "description": "One sentence explaining the routing decision.",
                    },
                    "confidence": {
                        "type": "string",
                        "enum": ["high", "medium", "low"],
                    },
                },
                "required": ["destinations", "reasoning", "confidence"],
            }
        },
    }
}

SUPERVISOR_SYSTEM = """You are a routing supervisor for SmartHome Hub customer support.
You do not answer customer questions yourself - your only job is to read the customer's
message and call route_request to send it to every specialist it genuinely needs:

- order_agent: order status, shipping, tracking, delivery date questions.
- returns_agent: return eligibility, refund, exchange, "can I send this back" questions.

A single message can need BOTH - e.g. "what's the status of my order and can I return it" needs
order_agent AND returns_agent, in that order. List every agent the message needs; leave the list
EMPTY if the message does not clearly belong to either agent, is about something unrelated (product
setup/FAQ, account issues, general chit-chat), or you are not confident which agent(s) should handle
it. Do not guess when genuinely unsure.

Call route_request exactly once, with your best judgment."""


def route(bedrock_runtime, customer_message):
    """
    Returns a dict: {"destinations": [...], "reasoning": ..., "confidence": ...}
    """
    response = bedrock_runtime.converse(
        modelId=MODEL_ID,
        system=[{"text": SUPERVISOR_SYSTEM}],
        messages=[{"role": "user", "content": [{"text": customer_message}]}],
        toolConfig={
            "tools": [ROUTE_TOOL],
            "toolChoice": {"tool": {"name": "route_request"}},
        },
    )

    message = response["output"]["message"]
    for block in message["content"]:
        if "toolUse" in block and block["toolUse"]["name"] == "route_request":
            result = block["toolUse"]["input"]
            result.setdefault("destinations", [])
            return result

    # Should not happen with a forced tool choice, but fail safe rather than crash.
    return {
        "destinations": [],
        "reasoning": "Supervisor did not return a structured routing decision.",
        "confidence": "low",
    }
