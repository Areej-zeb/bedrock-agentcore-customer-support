"""
DEBUG VERSION - Lambda function to test AgentCore Gateway integration
This version logs everything and always returns success
"""

import json

def lambda_handler(event, context):
    """
    Debug handler - logs all input and returns mock success
    """
    
    # Log everything
    print("=" * 50)
    print("FULL EVENT RECEIVED:")
    print(json.dumps(event, indent=2, default=str))
    print("=" * 50)
    
    if context:
        try:
            print("CONTEXT INFO:")
            print(f"Function name: {context.function_name}")
            print(f"Request ID: {context.request_id}")
            print(f"Remaining time: {context.get_remaining_time_in_millis()}ms")
            if hasattr(context, 'client_context') and context.client_context:
                print(f"Client context: {context.client_context}")
        except Exception as ctx_error:
            print(f"Context read error: {ctx_error}")
    
    # Try to extract order_id from various possible locations
    order_id = None
    locations_checked = []
    
    if 'order_id' in event:
        order_id = event['order_id']
        locations_checked.append("event['order_id']")
    elif 'parameters' in event and isinstance(event['parameters'], dict):
        if 'order_id' in event['parameters']:
            order_id = event['parameters']['order_id']
            locations_checked.append("event['parameters']['order_id']")
    elif 'arguments' in event and isinstance(event['arguments'], dict):
        if 'order_id' in event['arguments']:
            order_id = event['arguments']['order_id']
            locations_checked.append("event['arguments']['order_id']")
    elif 'input' in event and isinstance(event['input'], dict):
        if 'order_id' in event['input']:
            order_id = event['input']['order_id']
            locations_checked.append("event['input']['order_id']")
    elif 'body' in event:
        # Might be wrapped in body as JSON string
        try:
            body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
            if 'order_id' in body:
                order_id = body['order_id']
                locations_checked.append("event['body']['order_id']")
        except:
            pass
    
    print(f"\nLocations checked: {locations_checked}")
    print(f"Extracted order_id: {order_id}")
    
    # Return mock success response
    response = {
        "statusCode": 200,
        "order_id": order_id or "ORD-1001",
        "status": "Delivered",
        "order_date": "2026-08-28",
        "items": [
            {
                "product_name": "SmartCam 360",
                "quantity": 1,
                "price": 149.99
            }
        ],
        "total_amount": "$149.99",
        "shipping_address": "123 Main St, New York, NY 10001",
        "delivery_date": "2026-09-01",
        "tracking_number": "TRK1234567890",
        "message": "Your order was delivered on 2026-09-01.",
        "debug_info": {
            "event_keys": list(event.keys()),
            "order_id_found_at": locations_checked[-1] if locations_checked else "NOT FOUND",
            "event_type": type(event).__name__
        }
    }
    
    print("\nRETURNING RESPONSE:")
    print(json.dumps(response, indent=2))
    
    return response
