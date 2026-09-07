"""
Order and Returns sub-agents. Each is an independent Converse tool-use loop
with its own system prompt and its own single bound tool - a genuine
sub-agent, not just a routed function call.

Both tools call real, deployed Lambdas via boto3: the Order sub-agent calls
Task 1's week9_t1_areej, the Returns sub-agent calls week9_t2_returns_areej
(lambda/get_return_eligibility.py). Creating that second Lambda required an
account-wide SCP condition - lambda:CreateFunction in this sandbox is denied
unless the request carries `owner` and `environment` resource tags - see
README.md.
"""

import json

MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
MAX_TURNS = 3

ORDER_LAMBDA_NAME = "week9_t1_areej"
RETURNS_LAMBDA_NAME = "week9_t2_returns_areej"

ORDER_TOOL = {
    "toolSpec": {
        "name": "get_order_status",
        "description": (
            "Retrieves the current status and details of a customer's order using their order ID. "
            "Returns order status, items, shipping address, tracking number (if available), and "
            "estimated/actual delivery dates."
        ),
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The unique order identifier in format ORD-XXXX (e.g., ORD-1001).",
                        "pattern": "^ORD-\\d{4}$",
                    }
                },
                "required": ["order_id"],
            }
        },
    }
}

RETURNS_TOOL = {
    "toolSpec": {
        "name": "get_return_eligibility",
        "description": (
            "Checks whether an order is eligible for return/refund using its order ID. Returns the "
            "eligibility decision, reason, return deadline (if applicable), and refund amount/method."
        ),
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The unique order identifier in format ORD-XXXX (e.g., ORD-1001).",
                        "pattern": "^ORD-\\d{4}$",
                    }
                },
                "required": ["order_id"],
            }
        },
    }
}

ORDER_SYSTEM = """You are the Order sub-agent for SmartHome Hub customer support.
You handle ONLY order status, shipping, and tracking questions - you are sometimes one of two
specialists consulted for a single customer message, the other being a Returns specialist who
handles returns/refunds separately and in parallel with you. Use the get_order_status tool to look
up the order before answering - never guess order details. Be concise and factual. Answer only the
order status/shipping part of the message. If it also asks about returns or refunds, say NOTHING
about that part at all - do not mention it, do not say a specialist will help, do not acknowledge it
in any way. The Returns specialist is already answering it in full elsewhere; any mention of it from
you would be redundant."""

RETURNS_SYSTEM = """You are the Returns sub-agent for SmartHome Hub customer support.
You handle ONLY return eligibility, refund, and exchange questions - you are sometimes one of two
specialists consulted for a single customer message, the other being an Order specialist who handles
status/shipping/tracking separately and in parallel with you. Use the get_return_eligibility tool to
look up the order before answering - never guess eligibility. If the customer's message doesn't
include an order ID, ask for one instead of guessing. Be concise and factual. Answer only the
return/refund part of the message. If it also asks about shipping/tracking status, say NOTHING about
that part at all - do not mention it, do not say a specialist will help, do not acknowledge it in any
way. The Order specialist is already answering it in full elsewhere; any mention of it from you would
be redundant."""


def _lambda_tool_executor(lambda_client, function_name):
    def _execute(tool_input):
        response = lambda_client.invoke(
            FunctionName=function_name,
            Payload=json.dumps(tool_input).encode("utf-8"),
        )
        return json.loads(response["Payload"].read())

    return _execute


def _run_subagent(bedrock_runtime, system_prompt, tool_spec, tool_executor, customer_message, max_turns=MAX_TURNS):
    """
    Runs a single sub-agent's Converse tool-use loop to completion.
    Returns (final_text, tool_calls_log).
    """
    messages = [{"role": "user", "content": [{"text": customer_message}]}]
    tool_calls_log = []

    for _ in range(max_turns):
        response = bedrock_runtime.converse(
            modelId=MODEL_ID,
            system=[{"text": system_prompt}],
            messages=messages,
            toolConfig={"tools": [tool_spec]},
        )
        output_message = response["output"]["message"]
        messages.append(output_message)

        if response["stopReason"] != "tool_use":
            text = "".join(block["text"] for block in output_message["content"] if "text" in block)
            return text, tool_calls_log

        tool_result_blocks = []
        for block in output_message["content"]:
            if "toolUse" in block:
                tool_use = block["toolUse"]
                result = tool_executor(tool_use["input"])
                tool_calls_log.append({"tool": tool_use["name"], "input": tool_use["input"], "result": result})
                tool_result_blocks.append(
                    {
                        "toolResult": {
                            "toolUseId": tool_use["toolUseId"],
                            "content": [{"json": result}],
                        }
                    }
                )
        messages.append({"role": "user", "content": tool_result_blocks})

    return "I'm sorry, I'm having trouble completing that request right now.", tool_calls_log


def run_order_agent(bedrock_runtime, lambda_client, customer_message):
    executor = _lambda_tool_executor(lambda_client, ORDER_LAMBDA_NAME)
    return _run_subagent(bedrock_runtime, ORDER_SYSTEM, ORDER_TOOL, executor, customer_message)


def run_returns_agent(bedrock_runtime, lambda_client, customer_message):
    executor = _lambda_tool_executor(lambda_client, RETURNS_LAMBDA_NAME)
    return _run_subagent(bedrock_runtime, RETURNS_SYSTEM, RETURNS_TOOL, executor, customer_message)
