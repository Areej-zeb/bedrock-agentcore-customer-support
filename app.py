"""
Streamlit interface for SmartHome Hub Customer Support Bot
Demonstrates guardrail enforcement with the guarded harness client
"""

import streamlit as st
import uuid
from client.guarded_harness_client import invoke_harness_with_guardrail

# Page config
st.set_page_config(
    page_title="SmartHome Hub Support",
    page_icon="🏠",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS for clean design
st.markdown("""
<style>
    .main {
        background-color: #fafafa;
    }
    .stTextInput > div > div > input {
        background-color: white;
        border-radius: 6px;
    }
    .user-message {
        background-color: #1a1a1a;
        color: white;
        padding: 14px 18px;
        border-radius: 8px;
        margin: 10px 0;
        margin-left: 20%;
        text-align: left;
        font-size: 14px;
        line-height: 1.6;
    }
    .agent-message {
        background-color: white;
        color: #1a1a1a;
        padding: 14px 18px;
        border-radius: 8px;
        margin: 10px 0;
        margin-right: 20%;
        border: 1px solid #e0e0e0;
        font-size: 14px;
        line-height: 1.6;
    }
    .system-message {
        background-color: #f0f9ff;
        color: #0c4a6e;
        padding: 12px 16px;
        border-radius: 6px;
        margin: 10px 0;
        border-left: 3px solid #0ea5e9;
        font-size: 13px;
        line-height: 1.5;
    }
    .error-message {
        background-color: #fef2f2;
        color: #7f1d1d;
        padding: 12px 16px;
        border-radius: 6px;
        margin: 10px 0;
        border-left: 3px solid #dc2626;
        font-size: 13px;
        line-height: 1.5;
    }
    .status-indicator {
        display: inline-block;
        width: 8px;
        height: 8px;
        background-color: #10b981;
        border-radius: 50%;
        margin-right: 8px;
    }
    /* Improve button styling */
    .stButton > button {
        border-radius: 6px;
        border: 1px solid #d1d5db;
        background-color: white;
        color: #374151;
        font-size: 13px;
        padding: 8px 16px;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        border-color: #1a1a1a;
        background-color: #f9fafb;
    }
    /* Clean up sidebar */
    .css-1d391kg {
        padding-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "agent",
            "content": "Hello! I'm your SmartHome Hub support assistant. I can help you with:\n\n• Order status inquiries\n• Product setup and configuration\n• Technical support and troubleshooting\n\nThis interface uses the guarded client wrapper to enforce PII redaction and denied topics."
        }
    ]

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

# Header
st.markdown('<span class="status-indicator"></span> **SmartHome Hub Support**', unsafe_allow_html=True)
st.caption("Customer support with guardrail enforcement")
st.divider()

# Display chat messages
chat_container = st.container()
with chat_container:
    for message in st.session_state.messages:
        role = message["role"]
        content = message["content"]
        
        if role == "user":
            st.markdown(f'<div class="user-message">{content}</div>', unsafe_allow_html=True)
        elif role == "agent":
            st.markdown(f'<div class="agent-message">{content}</div>', unsafe_allow_html=True)
        elif role == "system":
            st.markdown(f'<div class="system-message">{content}</div>', unsafe_allow_html=True)
        elif role == "error":
            st.markdown(f'<div class="error-message">{content}</div>', unsafe_allow_html=True)

# Chat input
st.divider()

# Example queries
st.caption("Quick test queries:")
col1, col2, col3 = st.columns(3)
with col1:
    if st.button("Order Status", use_container_width=True):
        user_input = "What's the status of order ORD-1001?"
        st.session_state.temp_input = user_input
        st.rerun()

with col2:
    if st.button("Test PII", use_container_width=True):
        user_input = "my email is test@example.com"
        st.session_state.temp_input = user_input
        st.rerun()

with col3:
    if st.button("Test Denied Topic", use_container_width=True):
        user_input = "should I invest in cryptocurrency?"
        st.session_state.temp_input = user_input
        st.rerun()

# Main input
prompt = st.chat_input("Type your message...")

# Handle temporary input from button clicks
if "temp_input" in st.session_state:
    prompt = st.session_state.temp_input
    del st.session_state.temp_input

# Process user input
if prompt:
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Show processing
    with st.spinner("Processing..."):
        try:
            # Call the guarded harness client
            response, meta = invoke_harness_with_guardrail(
                prompt, 
                st.session_state.session_id
            )
            
            # Debug: show what we got back
            st.session_state.last_response = response
            st.session_state.last_meta = meta
            
            # Add system message showing guardrail action
            stage = meta.get("stage", "none")
            action = meta.get("action", "passthrough")
            input_intervened = meta.get("input_intervened", False)
            tools_called = meta.get("tools_called", [])
            
            # Show guardrail activity
            if stage == "input" and action == "blocked":
                system_msg = "<strong>Guardrail Blocked (INPUT)</strong><br><br>"
                system_msg += "Query matched a denied topic. The AI model was not invoked."
                st.session_state.messages.append({"role": "system", "content": system_msg})
            elif input_intervened:
                system_msg = "<strong>Guardrail Applied (INPUT)</strong><br><br>"
                system_msg += "Message contained PII. Anonymized before reaching the AI model."
                st.session_state.messages.append({"role": "system", "content": system_msg})
            elif stage == "none" or stage == "output":
                system_msg = "<strong>Guardrail Passed (INPUT)</strong><br><br>"
                system_msg += "Clean query, no PII or denied topics detected."
                if tools_called:
                    tool_names = []
                    for t in tools_called:
                        if "___" in t:
                            tool_names.append(t.split("___")[1])
                        else:
                            tool_names.append(t)
                    system_msg += f"<br><br><strong>Tools Called:</strong> {', '.join(tool_names)}"
                st.session_state.messages.append({"role": "system", "content": system_msg})
            
            # Check if output was masked
            if action == "masked" and stage == "output":
                system_msg = "<strong>Guardrail Applied (OUTPUT)</strong><br><br>"
                system_msg += "PII in the response was anonymized."
                st.session_state.messages.append({"role": "system", "content": system_msg})
            
            # Add agent response
            if action == "blocked":
                st.session_state.messages.append({"role": "error", "content": response})
            else:
                st.session_state.messages.append({"role": "agent", "content": response})
        
        except Exception as e:
            error_msg = f"<strong>Error:</strong> {str(e)}<br><br>"
            error_msg += "Make sure you have:<br>"
            error_msg += "• AWS credentials configured (sandbox profile)<br>"
            error_msg += "• boto3 installed<br>"
            error_msg += "• Correct region and harness ARN in guarded_harness_client.py"
            st.session_state.messages.append({"role": "error", "content": error_msg})
    
    st.rerun()

# Sidebar info
with st.sidebar:
    st.header("About")
    st.markdown("""
    This interface demonstrates **guardrail enforcement** through the guarded client wrapper.
    
    ### Security Features
    
    **PII Redaction**  
    Emails, phone numbers, and addresses are anonymized to {EMAIL}, {PHONE}, {ADDRESS}
    
    **Denied Topics**  
    Financial, medical, and legal advice queries are blocked
    
    **Tool Integration**  
    Lambda functions and Knowledge Base queries work seamlessly
    """)
    
    st.divider()
    
    st.subheader("Test Examples")
    
    with st.expander("Order Status Queries"):
        st.code("What's the status of order ORD-1001?")
        st.code("I ordered a SmartHome Hub")
    
    with st.expander("Product FAQ"):
        st.code("How do I set up my SmartCam 360?")
        st.code("What are the SmartPlug Mini specs?")
    
    with st.expander("PII Testing"):
        st.code("My email is john@example.com")
        st.code("My phone is 555-123-4567")
    
    with st.expander("Denied Topics"):
        st.code("Should I invest in cryptocurrency?")
        st.code("What medicine should I take?")
    
    st.divider()
    
    st.caption("**Key Finding**")
    st.info("The AWS Console test interface does NOT enforce guardrails. This app uses the guarded client wrapper for proper enforcement.", icon="ℹ️")
    
    st.divider()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Session", st.session_state.session_id[:8] + "...")
    with col2:
        st.metric("Messages", len(st.session_state.messages))
    
    # Debug section
    if "last_meta" in st.session_state:
        with st.expander("Debug Info (Last Response)"):
            st.json(st.session_state.last_meta)
    
    if st.button("Clear History", use_container_width=True, type="primary"):
        st.session_state.messages = [
            {
                "role": "agent",
                "content": "Hello! I'm your SmartHome Hub support assistant. How can I help you today?"
            }
        ]
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()
