"""
Quick single-query test for multi-tool orchestration.
Safe query that won't trigger OUTPUT guardrail.
"""

import uuid
from client.guarded_harness_client import invoke_harness_with_guardrail

# Safe query - asks about order AND product features without requesting address
QUERY = "Is my order ORD-1002 shipped yet, and what devices can the SmartHome Hub Pro connect to?"

print("=" * 80)
print("QUICK MULTI-TOOL TEST")
print("=" * 80)
print(f"\nQuery: {QUERY}")
print("\nThis query should:")
print("  1. Call get_order_status for ORD-1002")
print("  2. Call Knowledge Base for SmartHome Hub Pro compatibility")
print("  3. Combine both answers in the response")
print("\nCalling agent...")

session_id = str(uuid.uuid4())
response, meta = invoke_harness_with_guardrail(QUERY, session_id)

print("\n" + "=" * 80)
print("RESPONSE:")
print("=" * 80)
print(response)

print("\n" + "=" * 80)
print("METADATA:")
print("=" * 80)
print(f"Stage: {meta.get('stage', 'complete')}")
print(f"Action: {meta.get('action', 'success')}")
print(f"Input Intervened: {meta.get('input_intervened', False)}")
print(f"Tools Called: {meta.get('tools_called', [])}")

print("\n" + "=" * 80)
print("ANALYSIS:")
print("=" * 80)

tools_called = meta.get('tools_called', [])
has_order = any('order' in tool.lower() for tool in tools_called)
has_kb = any('retrieve' in tool.lower() or 'knowledge' in tool.lower() for tool in tools_called)
blocked = meta.get('action') == 'blocked'

if blocked:
    print(f"❌ BLOCKED at {meta.get('stage')} stage")
    print("   The OUTPUT guardrail may still be too aggressive.")
elif has_order and has_kb:
    print("✅ SUCCESS!")
    print(f"   - Both tools called: get_order_status + Knowledge Base")
    print(f"   - Total tools: {len(tools_called)}")
    print(f"   - Multi-tool orchestration is WORKING!")
    
    # Check response content
    has_order_info = 'ord-1002' in response.lower() or 'order' in response.lower()
    has_device_info = any(word in response.lower() for word in ['zigbee', 'z-wave', 'wifi', 'bluetooth', 'devices', 'connect'])
    
    if has_order_info and has_device_info:
        print(f"   - Response combines BOTH order status AND device compatibility ✅")
    else:
        print(f"   - Tools called but response may not fully combine results ⚠️")
elif has_order:
    print("⚠️  Only order status tool was called")
    print("   Knowledge Base not used")
elif has_kb:
    print("⚠️  Only Knowledge Base was called")
    print("   Order status tool not used")
else:
    print("❌ FAILED: No tools were called")

print("\n" + "=" * 80)
