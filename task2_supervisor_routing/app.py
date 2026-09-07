"""
Streamlit interface for the Task 2 Supervisor Routing System.
Shows, per reply: which sub-agent(s) the supervisor routed to (and why), any
tool call(s) made, and guardrail activity - built on
orchestrator.handle_customer_message(). Uses Streamlit's native chat
components (simple, and renders markdown correctly).
"""

import uuid

import streamlit as st

from orchestrator import handle_customer_message, new_session

st.set_page_config(page_title="SmartHome Hub Support", page_icon="🧭", layout="centered")

ROUTE_DISPLAY = {
    "order_agent": ("📦", "Order Agent"),
    "returns_agent": ("↩️", "Returns Agent"),
}


def render_routing_info(meta):
    """Renders the routing badge line + a 'Routing details' expander for one reply's meta dict."""
    routing = meta.get("routing") or {}
    destinations = routing.get("destinations") or []

    if destinations:
        badge = " + ".join(f"{ROUTE_DISPLAY.get(d, ('❓', d))[0]} **{ROUTE_DISPLAY.get(d, ('❓', d))[1]}**" for d in destinations)
    else:
        badge = f"❓ **Cannot Help**" if meta.get("action") == "cannot_help" else f"**{meta.get('action', 'n/a')}**"
    confidence = f" · confidence: {routing.get('confidence')}" if routing else ""
    st.caption(f"{badge}{confidence}")

    details = []
    if routing.get("reasoning"):
        details.append(f"**Reasoning:** {routing['reasoning']}")
    for call in meta.get("tool_calls") or []:
        details.append(f"**Tool call:** `{call['tool']}({call['input']})` → `{call['result']}`")
    flags = []
    if meta.get("input_intervened"):
        flags.append("INPUT redacted")
    if meta.get("output_intervened"):
        flags.append("OUTPUT redacted")
    if flags:
        details.append(f"**Guardrail:** {', '.join(flags)}")
    if details:
        with st.expander("Routing details"):
            st.markdown("\n\n".join(details))


if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hello! I'm SmartHome Hub support. Ask me about an **order's status/shipping**, "
                "or about a **return/refund** - or both in one message - and a supervisor will route "
                "your message to the right specialist(s). Try including an order ID like ORD-1001 "
                "through ORD-1006."
            ),
        }
    ]
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "boto_session" not in st.session_state:
    st.session_state.boto_session = new_session()

st.title("🧭 SmartHome Hub Support")
st.caption("Task 2 - supervisor routing to the Order and/or Returns sub-agent, guardrail-wrapped")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        meta = msg.get("meta")
        if meta:
            render_routing_info(meta)
        if meta and meta.get("action") == "blocked":
            st.error(msg["content"])
        else:
            st.markdown(msg["content"])

st.caption("Quick test queries:")
col1, col2, col3, col4 = st.columns(4)
pending_prompt = None
with col1:
    if st.button("Order status", use_container_width=True):
        pending_prompt = "What's the status of order ORD-1002?"
with col2:
    if st.button("Return eligibility", use_container_width=True):
        pending_prompt = "Can I return order ORD-1001?"
with col3:
    if st.button("Ambiguous", use_container_width=True):
        pending_prompt = "I have a problem with order ORD-1002."
with col4:
    if st.button("Order + Return", use_container_width=True):
        pending_prompt = (
            "I placed an order, my order number is ORD-1002. I want to know the status and "
            "I want to return it, can I do that?"
        )

prompt = st.chat_input("Type your message...") or pending_prompt

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Routing and processing..."):
            try:
                reply, meta = handle_customer_message(prompt, session=st.session_state.boto_session)
            except Exception as e:
                reply = f"**Error:** {e}\n\nCheck that your AWS SSO session is active (`aws sso login --profile sandbox`)."
                meta = {"action": "error"}

        render_routing_info(meta)

        if meta.get("action") == "blocked":
            st.error(reply)
        else:
            st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply, "meta": meta})

with st.sidebar:
    st.header("About")
    st.markdown(
        """
This interface exercises the **Task 2 supervisor routing pipeline**:
guardrail(INPUT) → supervisor → Order and/or Returns sub-agent → guardrail(OUTPUT).

The supervisor can select **both** sub-agents for one message (e.g. "what's my order status and can
I return it") - each answers only its own part, and their replies are combined.

**Order sub-agent** calls Task 1's Lambda (`week9_t1_areej`).
**Returns sub-agent** calls a new Lambda (`week9_t2_returns_areej`) - creating it required
`owner`/`environment` resource tags, an account-wide SCP condition; see README.md.
"""
    )
    st.divider()
    st.subheader("Test order IDs")
    st.code(
        "ORD-1001  Delivered, return-eligible\n"
        "ORD-1002  In Transit\n"
        "ORD-1003  Processing\n"
        "ORD-1004  Cancelled, already refunded\n"
        "ORD-1005  Shipped\n"
        "ORD-1006  Delivered, return-eligible"
    )
    st.divider()
    col1, col2 = st.columns(2)
    col1.metric("Session", st.session_state.session_id[:8] + "...")
    col2.metric("Messages", len(st.session_state.messages))
    if st.button("Clear history", use_container_width=True, type="primary"):
        st.session_state.messages = st.session_state.messages[:1]
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()
