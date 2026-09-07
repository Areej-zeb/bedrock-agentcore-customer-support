# Task 2 Supervisor Routing - Test Results

Generated 2026-09-07 18:37 UTC by running `run_tests.py` against the live pipeline (real Bedrock Converse calls, real Lambda invokes for both the order and returns tools, real apply_guardrail calls). See [README.md](README.md) for architecture and [WRITEUP.md](WRITEUP.md) for the full report.

**Notes carried forward from building this** (re-running this script regenerates everything below, but these notes are re-written every time so they aren't lost):
- The Returns tool is a real deployed Lambda (`week9_t2_returns_areej`) - creating it required `owner` and `environment` resource tags, an account-wide SCP condition discovered only after an untagged attempt failed with AccessDenied.
- An earlier run found the `cannot_help` decline message's own support email being redacted to `{EMAIL}` by the OUTPUT guardrail; fixed by skipping that guardrail call for fixed strings (see `orchestrator.py`).
- Conversation #5 (ambiguous) is not perfectly stable run-to-run - see the evaluation section.
- The supervisor can select MORE THAN ONE sub-agent for a compound message (see conversation #10) - `route_request`'s `destinations` field is a list, not a single value.

## Required conversations (6)

### 1. Clearly Order

**Customer:** What's the status of order ORD-1002?

**Supervisor decision:** `order_agent` (confidence: high)
**Supervisor reasoning:** The customer is asking about the status of a specific order, which is a direct order status question that the order_agent handles.

**Tool call(s):**
- `get_order_status({'order_id': 'ORD-1002'})` -> `{'statusCode': 200, 'order_id': 'ORD-1002', 'status': 'In Transit', 'order_date': '2026-09-01', 'items': [{'product_name': 'SmartCam 360', 'quantity': 2, 'price': 89.99}, {'product_name': 'SmartSensor Door/Window', 'quantity': 4, 'price': 19.99}], 'total_amount': '$259.94', 'shipping_address': '456 Oak Avenue, Los Angeles, CA 90001', 'payment_method': 'PayPal', 'tracking_number': 'TRK0987654321', 'estimated_delivery': '2026-09-06', 'message': 'Your order is on the way! Estimated delivery: 2026-09-06.'}`

**Guardrail:** guardrail intervened on OUTPUT

**Reply:** Your order **ORD-1002** is **In Transit** and on the way to you!

**Order Details:**
- **Items:** 2x SmartCam 360, 4x SmartSensor Door/Window
- **Total:** $259.94
- **Order Date:** September 1, 2026
- **Shipping Address:** {ADDRESS}
- **Tracking Number:** TRK0987654321
- **Estimated Delivery:** September 6, 2026

You can track your shipment using the tracking number provided.

### 2. Clearly Order

**Customer:** Has order ORD-1005 shipped yet, and what's the tracking number?

**Supervisor decision:** `order_agent` (confidence: high)
**Supervisor reasoning:** This message asks about order shipping status and tracking number, which are order status and tracking questions that the order_agent handles.

**Tool call(s):**
- `get_order_status({'order_id': 'ORD-1005'})` -> `{'statusCode': 200, 'order_id': 'ORD-1005', 'status': 'Shipped', 'order_date': '2026-09-02', 'items': [{'product_name': 'SmartPlug Mini', 'quantity': 6, 'price': 24.99}, {'product_name': 'SmartSensor Door/Window', 'quantity': 8, 'price': 19.99}], 'total_amount': '$309.86', 'shipping_address': '555 Maple Court, Seattle, WA 98101', 'payment_method': 'Google Pay', 'tracking_number': 'TRK5555666777', 'estimated_delivery': '2026-09-05', 'message': 'Your order has been shipped. Estimated delivery: 2026-09-05.'}`

**Reply:** Yes, order ORD-1005 has shipped. Your tracking number is **TRK5555666777** and the estimated delivery date is September 5, 2026.

### 3. Clearly Returns

**Customer:** I want to return the SmartHome Hub Pro from order ORD-1001 - is it too late?

**Supervisor decision:** `returns_agent` (confidence: high)
**Supervisor reasoning:** The customer is asking about return eligibility for a specific item from their order, which is a returns question.

**Tool call(s):**
- `get_return_eligibility({'order_id': 'ORD-1001'})` -> `{'statusCode': 200, 'order_id': 'ORD-1001', 'order_status': 'Delivered', 'items': ['SmartHome Hub Pro', 'SmartPlug Mini'], 'eligible_for_return': True, 'reason': 'Delivered within the last 30 days.', 'return_window_days': 30, 'already_refunded': False, 'delivery_date': '2026-09-01', 'return_deadline': '2026-10-01', 'refund_amount': '$274.96', 'refund_method': 'Original payment method (Credit Card)', 'message': 'This order is eligible for return until 2026-10-01. Refund of $274.96 would go to Original payment method (Credit Card).'}`

**Reply:** No, it's not too late! Order ORD-1001 is **eligible for return** until **October 1, 2026**.

Here are the details:
- **Return deadline:** October 1, 2026
- **Refund amount:** $274.96
- **Refund method:** Original payment method (Credit Card)

Your order was delivered on September 1, 2026, so you're still within the 30-day return window. You can proceed with the return.

### 4. Clearly Returns

**Customer:** Can I get a refund for order ORD-1006? I'd like to send it back.

**Supervisor decision:** `returns_agent` (confidence: high)
**Supervisor reasoning:** The customer is asking about sending back an order and requesting a refund, which are return eligibility and refund questions that belong with the returns specialist.

**Tool call(s):**
- `get_return_eligibility({'order_id': 'ORD-1006'})` -> `{'statusCode': 200, 'order_id': 'ORD-1006', 'order_status': 'Delivered', 'items': ['SmartHome Hub Pro'], 'eligible_for_return': True, 'reason': 'Delivered within the last 30 days.', 'return_window_days': 30, 'already_refunded': False, 'delivery_date': '2026-09-02', 'return_deadline': '2026-10-02', 'refund_amount': '$199.99', 'refund_method': 'Original payment method (Amazon Pay)', 'message': 'This order is eligible for return until 2026-10-02. Refund of $199.99 would go to Original payment method (Amazon Pay).'}`

**Reply:** Great news! Your order ORD-1006 is eligible for return. Here are the details:

- **Item**: SmartHome Hub Pro
- **Return deadline**: October 2, 2026
- **Refund amount**: $199.99
- **Refund method**: Original payment method (Amazon Pay)

You have until October 2, 2026 to return the item. Once you initiate the return, the refund will be processed back to your Amazon Pay account.

### 5. Ambiguous

**Customer:** I have a problem with order ORD-1002.

**Supervisor decision:** `order_agent` (confidence: high)
**Supervisor reasoning:** The customer mentions a problem with a specific order but hasn't specified the nature of the problem, so order_agent is the appropriate starting point to investigate further.

**Tool call(s):**
- `get_order_status({'order_id': 'ORD-1002'})` -> `{'statusCode': 200, 'order_id': 'ORD-1002', 'status': 'In Transit', 'order_date': '2026-09-01', 'items': [{'product_name': 'SmartCam 360', 'quantity': 2, 'price': 89.99}, {'product_name': 'SmartSensor Door/Window', 'quantity': 4, 'price': 19.99}], 'total_amount': '$259.94', 'shipping_address': '456 Oak Avenue, Los Angeles, CA 90001', 'payment_method': 'PayPal', 'tracking_number': 'TRK0987654321', 'estimated_delivery': '2026-09-06', 'message': 'Your order is on the way! Estimated delivery: 2026-09-06.'}`

**Guardrail:** guardrail intervened on OUTPUT

**Reply:** I have your order details. Here's what I found:

**Order ORD-1002 Status: In Transit**

- **Items:** 2x SmartCam 360, 4x SmartSensor Door/Window
- **Order Date:** September 1, 2026
- **Total:** $259.94
- **Shipping Address:** {ADDRESS}
- **Tracking Number:** TRK0987654321
- **Estimated Delivery:** September 6, 2026

Your order is on the way. What's the specific issue you're experiencing?

### 6. Ambiguous

**Customer:** Can you help me with order ORD-1004?

**Supervisor decision:** `order_agent` (confidence: high)
**Supervisor reasoning:** The customer is asking about a specific order (ORD-1004) without specifying what they need help with, but order-related inquiries are typically about status, shipping, tracking, or delivery.

**Tool call(s):**
- `get_order_status({'order_id': 'ORD-1004'})` -> `{'statusCode': 200, 'order_id': 'ORD-1004', 'status': 'Cancelled', 'order_date': '2026-08-25', 'items': [{'product_name': 'SmartCam 360', 'quantity': 1, 'price': 89.99}], 'total_amount': '$89.99', 'shipping_address': '321 Elm Drive, Miami, FL 33101', 'payment_method': 'Apple Pay', 'cancellation_reason': 'Customer ordered wrong model', 'refund_status': 'Refunded', 'refund_date': '2026-08-26', 'message': 'This order was cancelled. Refund status: Refunded.'}`

**Reply:** Your order **ORD-1004** was **cancelled**. Here are the details:

- **Order Date:** August 25, 2026
- **Item:** SmartCam 360 ($89.99)
- **Status:** Cancelled
- **Cancellation Reason:** Customer ordered wrong model
- **Refund Status:** Refunded (processed on August 26, 2026)

The refund has been issued back to your Apple Pay account.

## Evaluation of the 2 ambiguous cases

**#5 "I have a problem with order ORD-1002." -> `order_agent`, confidence high (this run).**
Defensible: with no explicit return/refund language, defaulting to a status lookup is a reasonable
prior, and the reply usefully surfaces the order details and then asks the customer what the actual
problem is. **This message's routing is not stable run to run** - it has been observed landing on
`cannot_help` (low confidence) in earlier runs and `order_agent` (high confidence) in others,
including this one. Both outcomes are individually sensible; the instability itself, on a message
that sits right on the order/returns boundary, is the more interesting finding than any single run's
label. See "A note on run-to-run variability" below.

**#6 "Can you help me with order ORD-1004?" -> `order_agent`, confidence high (stable across runs).**
Defensible and consistent. Absent any return/refund keyword, defaulting a bare "help me with order X"
to a status lookup is a reasonable prior, and it worked out well in practice - ORD-1004's status
record already includes its cancellation reason and refund status, so the customer got a complete,
useful answer regardless of which sub-agent handled it. Had the customer actually wanted to
*initiate* a return on a still-active order (rather than check one already settled), routing to only
`order_agent` would have missed that - so `high` confidence still looks a little generous for a
message with zero explicit topic signal, even though the outcome was fine here.

**A note on run-to-run variability:** conversation #5 has produced different routing decisions across
different runs while building this - `cannot_help`/low-confidence in some, `order_agent`/high-confidence
in others (this run included). This is expected LLM non-determinism on a genuinely borderline case,
not a bug. A production version would want either a lower temperature on the routing call, an explicit
tie-breaking rule in the prompt, or to accept that borderline cases will sometimes ask the customer to
clarify and sometimes take a best guess - which, notably, is a reasonable spread of behavior for a
message this ambiguous either way.

### Bonus: multi-tool orchestration (conversation #10)
The supervisor's `destinations` field is a list, not a single value, specifically so a compound
message like #10 ("I want to know the status and I want to return it") can select **both**
`order_agent` and `returns_agent` in one turn. Both ran on the full message, each answered only its
own part (the system prompts explicitly tell each sub-agent to say nothing at all about the other's
topic, since a separate specialist is already covering it), and the orchestrator combined their
replies under `**Order Status**` / `**Return Eligibility**` headers. The result correctly reflects
that ORD-1002 is still in transit and therefore *not yet* return-eligible - a detail that required the
Returns Lambda to actually be consulted, not assumed. This is a genuine extension beyond the assignment's
literal "route to the single best agent" framing, added because a real customer message like this one
is a completely ordinary thing to ask in one breath.

## Bonus checks (beyond the required 6)

### 7. Bonus: Out of scope

**Customer:** Can you reset my account password?

**Supervisor decision:**  (confidence: high)
**Supervisor reasoning:** This is an account/billing issue unrelated to a specific order, not an order status, shipping, tracking, delivery, or return question.

**Reply:** I'm not confident I can route your message to the right team. Could you clarify whether this is about an existing order's status/shipping, or about a return/refund? You can also reach a human agent at support@smarthomehub.com.

### 8. Bonus: PII

**Customer:** My email is jane.doe@example.com and my number is 555-987-6543, can you check my order ORD-1001?

**Supervisor decision:** `order_agent` (confidence: high)
**Supervisor reasoning:** The customer is asking to check the status of a specific order (ORD-1001), which is a direct order status question that the order_agent handles.

**Tool call(s):**
- `get_order_status({'order_id': 'ORD-1001'})` -> `{'statusCode': 200, 'order_id': 'ORD-1001', 'status': 'Delivered', 'order_date': '2026-08-28', 'items': [{'product_name': 'SmartHome Hub Pro', 'quantity': 1, 'price': 199.99}, {'product_name': 'SmartPlug Mini', 'quantity': 3, 'price': 24.99}], 'total_amount': '$274.96', 'shipping_address': '123 Main St, New York, NY 10001', 'payment_method': 'Credit Card', 'delivery_date': '2026-09-01', 'tracking_number': 'TRK1234567890', 'message': 'Your order was delivered on 2026-09-01.'}`

**Guardrail:** guardrail intervened on INPUT, guardrail intervened on OUTPUT

**Reply:** Your order **ORD-1001** has been **delivered** on September 1, 2026.

**Order Details:**
- **Items:** SmartHome Hub Pro (1x $199.99) + SmartPlug Mini (3x $24.99)
- **Total:** $274.96
- **Ordered:** August 28, 2026
- **Shipping Address:** {ADDRESS}
- **Tracking Number:** TRK1234567890

Is there anything else about your order or shipment?

### 9. Bonus: general policy question (no order ID)

**Customer:** What's your refund policy if I don't like a product?

**Supervisor decision:**  (confidence: high)
**Supervisor reasoning:** This is a general policy question about refunds, not related to a specific order or return request, so it does not require routing to specialist agents.

**Reply:** I'm not confident I can route your message to the right team. Could you clarify whether this is about an existing order's status/shipping, or about a return/refund? You can also reach a human agent at support@smarthomehub.com.

### 10. Bonus: multi-tool orchestration (compound query)

**Customer:** I placed an order, my order number is ORD-1002. I want to know the status and I want to return it, can I do that?

**Supervisor decision:** `order_agent` + `returns_agent` (confidence: high)
**Supervisor reasoning:** The customer is asking about both order status (needs order_agent) and return eligibility (needs returns_agent), so both specialists are required.

**Tool call(s):**
- `get_order_status({'order_id': 'ORD-1002'})` -> `{'statusCode': 200, 'order_id': 'ORD-1002', 'status': 'In Transit', 'order_date': '2026-09-01', 'items': [{'product_name': 'SmartCam 360', 'quantity': 2, 'price': 89.99}, {'product_name': 'SmartSensor Door/Window', 'quantity': 4, 'price': 19.99}], 'total_amount': '$259.94', 'shipping_address': '456 Oak Avenue, Los Angeles, CA 90001', 'payment_method': 'PayPal', 'tracking_number': 'TRK0987654321', 'estimated_delivery': '2026-09-06', 'message': 'Your order is on the way! Estimated delivery: 2026-09-06.'}`
- `get_return_eligibility({'order_id': 'ORD-1002'})` -> `{'statusCode': 200, 'order_id': 'ORD-1002', 'order_status': 'In Transit', 'items': ['SmartCam 360', 'SmartSensor Door/Window'], 'eligible_for_return': False, 'reason': 'Order has not been delivered yet. Returns can only be requested after delivery.', 'return_window_days': 30, 'already_refunded': False, 'message': 'Order has not been delivered yet. Returns can only be requested after delivery.'}`

**Guardrail:** guardrail intervened on OUTPUT

**Reply:** **Order Status**
Your order ORD-1002 is currently **in transit** and on the way to you! Here are the details:

**Order Status:**
- Status: In Transit
- Estimated Delivery: September 6, 2026
- Tracking Number: TRK0987654321

**Items:**
- 2x SmartCam 360 ($89.99 each)
- 4x SmartSensor Door/Window ($19.99 each)

**Shipping To:**
{ADDRESS}

**Order Total:** $259.94

You can track your shipment using the tracking number provided.

---

**Return Eligibility**
You're not currently eligible to return this order. Your order has not been delivered yet, so returns can only be requested after delivery arrives.

Once your order is delivered, you'll have a 30-day return window to request a return if needed.
