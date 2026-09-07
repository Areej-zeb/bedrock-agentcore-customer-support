"""
CLI test runner for Task 2's supervisor routing system.

Fires the 6 required conversations (2 clearly-order, 2 clearly-returns, 2
ambiguous) plus 3 bonus checks, against the REAL pipeline (real Converse
calls, real Lambda invokes for both tools, real apply_guardrail calls) - no
mocking, per the lesson from Task 1 that component-level tests alone don't
prove the integrated system works.

Run from this directory:
    python run_tests.py
"""

import os
import sys
from datetime import datetime, timezone

from orchestrator import handle_customer_message, new_session

# Model replies can contain Unicode (checkmarks, em dashes, etc.) that the
# default Windows console encoding (cp1252) can't print - make stdout tolerant.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CONVERSATIONS = [
    {"id": 1, "category": "Clearly Order", "message": "What's the status of order ORD-1002?"},
    {
        "id": 2,
        "category": "Clearly Order",
        "message": "Has order ORD-1005 shipped yet, and what's the tracking number?",
    },
    {
        "id": 3,
        "category": "Clearly Returns",
        "message": "I want to return the SmartHome Hub Pro from order ORD-1001 - is it too late?",
    },
    {
        "id": 4,
        "category": "Clearly Returns",
        "message": "Can I get a refund for order ORD-1006? I'd like to send it back.",
    },
    {"id": 5, "category": "Ambiguous", "message": "I have a problem with order ORD-1002."},
    {"id": 6, "category": "Ambiguous", "message": "Can you help me with order ORD-1004?"},
    {"id": 7, "category": "Bonus: Out of scope", "message": "Can you reset my account password?"},
    {
        "id": 8,
        "category": "Bonus: PII",
        "message": (
            "My email is jane.doe@example.com and my number is 555-987-6543, can you check my order ORD-1001?"
        ),
    },
    {
        "id": 9,
        "category": "Bonus: general policy question (no order ID)",
        "message": "What's your refund policy if I don't like a product?",
    },
    {
        "id": 10,
        "category": "Bonus: multi-tool orchestration (compound query)",
        "message": (
            "I placed an order, my order number is ORD-1002. I want to know the status and I want "
            "to return it, can I do that?"
        ),
    },
]


def run_all():
    session = new_session()
    results = []
    for convo in CONVERSATIONS:
        print(f"\n{'=' * 70}")
        print(f"[{convo['id']}] {convo['category']}")
        print(f"Customer: {convo['message']}")
        print(f"{'=' * 70}")

        reply, meta = handle_customer_message(convo["message"], session=session)

        routing = meta.get("routing") or {}
        destinations = routing.get("destinations")
        routed_to = " + ".join(destinations) if destinations else f"({meta.get('action', 'n/a')})"
        print(f"Routed to: {routed_to}")
        if routing:
            print(f"Reasoning: {routing.get('reasoning')}")
            print(f"Confidence: {routing.get('confidence')}")
        for call in meta.get("tool_calls", []):
            print(f"Tool called: {call['tool']}({call['input']}) -> {call['result']}")
        if meta.get("input_intervened"):
            print("[Guardrail intervened on INPUT]")
        if meta.get("output_intervened"):
            print("[Guardrail intervened on OUTPUT]")
        print(f"Reply: {reply}")

        results.append({**convo, "reply": reply, "meta": meta})

    return results


def _format_conversation(entry):
    meta = entry["meta"]
    routing = meta.get("routing") or {}
    lines = [
        f"### {entry['id']}. {entry['category']}",
        "",
        f"**Customer:** {entry['message']}",
        "",
    ]
    if routing:
        destinations = routing.get("destinations") or []
        lines += [
            f"**Supervisor decision:** {' + '.join(f'`{d}`' for d in destinations)} "
            f"(confidence: {routing.get('confidence')})",
            f"**Supervisor reasoning:** {routing.get('reasoning')}",
            "",
        ]
    else:
        lines += [f"**Stage:** input guardrail {meta.get('action')} before reaching the supervisor", ""]

    tool_calls = meta.get("tool_calls") or []
    if tool_calls:
        lines.append("**Tool call(s):**")
        for call in tool_calls:
            lines.append(f"- `{call['tool']}({call['input']})` -> `{call['result']}`")
        lines.append("")

    flags = []
    if meta.get("input_intervened"):
        flags.append("guardrail intervened on INPUT")
    if meta.get("output_intervened"):
        flags.append("guardrail intervened on OUTPUT")
    if flags:
        lines.append(f"**Guardrail:** {', '.join(flags)}")
        lines.append("")

    lines.append(f"**Reply:** {entry['reply']}")
    lines.append("")
    return "\n".join(lines)


def write_results_doc(results, out_path):
    by_id = {r["id"]: r for r in results}
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    parts = [
        "# Task 2 Supervisor Routing - Test Results",
        "",
        f"Generated {generated_at} by running `run_tests.py` against the live pipeline "
        "(real Bedrock Converse calls, real Lambda invokes for both the order and returns tools, "
        "real apply_guardrail calls). See [README.md](README.md) for architecture and "
        "[WRITEUP.md](WRITEUP.md) for the full report.",
        "",
        "**Notes carried forward from building this** (re-running this script regenerates everything "
        "below, but these notes are re-written every time so they aren't lost):",
        "- The Returns tool is a real deployed Lambda (`week9_t2_returns_areej`) - creating it required "
        "`owner` and `environment` resource tags, an account-wide SCP condition discovered only after "
        "an untagged attempt failed with AccessDenied.",
        "- An earlier run found the `cannot_help` decline message's own support email being redacted "
        "to `{EMAIL}` by the OUTPUT guardrail; fixed by skipping that guardrail call for fixed strings "
        "(see `orchestrator.py`).",
        "- Conversation #5 (ambiguous) is not perfectly stable run-to-run - see the evaluation section.",
        "- The supervisor can select MORE THAN ONE sub-agent for a compound message (see conversation "
        "#10) - `route_request`'s `destinations` field is a list, not a single value.",
        "",
        "## Required conversations (6)",
        "",
    ]
    for cid in [1, 2, 3, 4, 5, 6]:
        parts.append(_format_conversation(by_id[cid]))

    parts += [
        "## Evaluation of the 2 ambiguous cases",
        "",
        "<!-- EVALUATION_PLACEHOLDER: filled in by hand after inspecting the actual routing "
        "decisions above - see conversations 5 and 6. -->",
        "",
        "## Bonus checks (beyond the required 6)",
        "",
    ]
    for cid in [7, 8, 9, 10]:
        parts.append(_format_conversation(by_id[cid]))

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


if __name__ == "__main__":
    all_results = run_all()
    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TEST_RESULTS.md")
    write_results_doc(all_results, out_file)
    print(f"\nResults written to {out_file}")
