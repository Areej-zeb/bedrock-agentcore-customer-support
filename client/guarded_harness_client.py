"""
Client wrapper for invoking the SmartHomeCSAgent_areej Harness with Guardrail
enforcement on both sides of the call.

Why this exists: the AgentCore Harness/UpdateHarness API has no guardrail
field (verified against the live API on 2026-09-06 - see IMPLEMENTATION_COMPLETE.md),
so a guardrail attached only in the console does not actually screen live
conversations. Real integrations should call the Harness through this wrapper
(or an equivalent) rather than invoking it directly, so PII redaction and
denied-topic blocking are actually enforced.
"""

import logging

import boto3

logger = logging.getLogger(__name__)

GUARDRAIL_ID = "bit3z7pgiup8"
GUARDRAIL_VERSION = "2"
HARNESS_ARN = "arn:aws:bedrock-agentcore:us-east-1:481719141347:harness/SmartHomeCSAgent_areej-XCoFWakpfC"
REGION = "us-east-1"
PROFILE = "sandbox"

SAFETY_CHECK_UNAVAILABLE_MESSAGE = (
    "I'm sorry, I'm having trouble processing your request safely right now. "
    "Please try again in a moment, or contact support@smarthomehub.com for immediate assistance."
)


def _apply_guardrail(bedrock_runtime, text, source):
    response = bedrock_runtime.apply_guardrail(
        guardrailIdentifier=GUARDRAIL_ID,
        guardrailVersion=GUARDRAIL_VERSION,
        source=source,
        content=[{"text": {"text": text}}],
    )
    intervened = response.get("action") == "GUARDRAIL_INTERVENED"
    blocked = "blocked" in response.get("actionReason", "").lower()
    # apply_guardrail only populates `outputs` when it actually intervened;
    # for clean text it comes back empty, so fall back to the original.
    processed_text = "".join(o["text"] for o in response.get("outputs", [])) if intervened else text
    return processed_text, intervened, blocked


def invoke_harness_with_guardrail(prompt, session_id, region=REGION, profile=PROFILE):
    """
    Send `prompt` to the SmartHome Hub support Harness, with the Guardrail
    screening both the outgoing user message and the incoming agent response.

    Returns the text the customer should see. If the guardrail blocks the
    input, the Harness is never called.

    Fails closed: if the guardrail check itself cannot be performed (e.g. a
    transient AWS error), the customer gets a generic decline rather than
    either an unscreened response or a crash.
    """
    session = boto3.Session(profile_name=profile, region_name=region)
    bedrock_runtime = session.client("bedrock-runtime")
    agentcore = session.client("bedrock-agentcore")

    try:
        safe_input, intervened, blocked = _apply_guardrail(bedrock_runtime, prompt, "INPUT")
    except Exception:
        logger.exception("Guardrail INPUT check failed; failing closed without calling the Harness")
        return SAFETY_CHECK_UNAVAILABLE_MESSAGE, {"stage": "input", "action": "guardrail_error"}

    if blocked:
        return safe_input, {"stage": "input", "action": "blocked"}

    response = agentcore.invoke_harness(
        harnessArn=HARNESS_ARN,
        runtimeSessionId=session_id,
        messages=[{"role": "user", "content": [{"text": safe_input}]}],
    )

    text_parts = []
    tools_called = []
    for event in response["stream"]:
        if "contentBlockDelta" in event:
            delta = event["contentBlockDelta"].get("delta", {})
            if "text" in delta:
                text_parts.append(delta["text"])
        elif "contentBlockStart" in event:
            start = event["contentBlockStart"].get("start", {})
            if "toolUse" in start:
                tools_called.append(start["toolUse"].get("name"))
    raw_output = "".join(text_parts)

    try:
        safe_output, out_intervened, out_blocked = _apply_guardrail(bedrock_runtime, raw_output, "OUTPUT")
    except Exception:
        logger.exception("Guardrail OUTPUT check failed; failing closed without showing the unscreened response")
        return SAFETY_CHECK_UNAVAILABLE_MESSAGE, {
            "stage": "output",
            "action": "guardrail_error",
            "input_intervened": intervened,
            "tools_called": tools_called,
        }

    final_text = safe_output if out_intervened else raw_output

    meta = {
        "stage": "output" if out_intervened else "none",
        "action": "blocked" if out_blocked else ("masked" if out_intervened else "passthrough"),
        "input_intervened": intervened,
        "tools_called": tools_called,
    }
    return final_text, meta
