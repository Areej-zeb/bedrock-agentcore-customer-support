"""
Lambda function to retrieve order status information.
Simplified version for AgentCore Gateway - no context checking.
"""

import json

# Mock order database
MOCK_ORDERS = {
    "ORD-1001": {
        "order_id": "ORD-1001",
        "customer_name": "John Smith",
        "order_date": "2026-08-28",
        "status": "Delivered",
        "items": [
            {
                "product_name": "SmartHome Hub Pro",
                "quantity": 1,
                "price": 199.99
            },
            {
                "product_name": "SmartPlug Mini",
                "quantity": 3,
                "price": 24.99
            }
        ],
        "total_amount": 274.96,
        "shipping_address": "123 Main St, New York, NY 10001",
        "tracking_number": "TRK1234567890",
        "estimated_delivery": "2026-09-02",
        "actual_delivery": "2026-09-01",
        "payment_method": "Credit Card ending in 4242"
    },
    "ORD-1002": {
        "order_id": "ORD-1002",
        "customer_name": "Sarah Johnson",
        "order_date": "2026-09-01",
        "status": "In Transit",
        "items": [
            {
                "product_name": "SmartCam 360",
                "quantity": 2,
                "price": 89.99
            },
            {
                "product_name": "SmartSensor Door/Window",
                "quantity": 4,
                "price": 19.99
            }
        ],
        "total_amount": 259.94,
        "shipping_address": "456 Oak Avenue, Los Angeles, CA 90001",
        "tracking_number": "TRK0987654321",
        "estimated_delivery": "2026-09-06",
        "actual_delivery": None,
        "payment_method": "PayPal"
    },
    "ORD-1003": {
        "order_id": "ORD-1003",
        "customer_name": "Michael Chen",
        "order_date": "2026-09-03",
        "status": "Processing",
        "items": [
            {
                "product_name": "SmartHome Hub Pro",
                "quantity": 1,
                "price": 199.99
            }
        ],
        "total_amount": 199.99,
        "shipping_address": "789 Pine Street, Chicago, IL 60601",
        "tracking_number": None,
        "estimated_delivery": "2026-09-08",
        "actual_delivery": None,
        "payment_method": "Credit Card ending in 1234"
    }
}


def lambda_handler(event, context):
    """
    Lambda handler for get_order_status action.
    
    Args:
        event: Dictionary containing order_id parameter
        context: Lambda context object
        
    Returns:
        Dictionary with order status information or error message
    """
    
    try:
        # Log the incoming event for debugging
        print(f"Received event: {json.dumps(event, default=str)}")
        
        # Extract order_id from event - handle multiple formats
        order_id = None
        
        if 'order_id' in event:
            order_id = event['order_id']
        elif 'parameters' in event and isinstance(event['parameters'], dict):
            order_id = event['parameters'].get('order_id')
        elif 'arguments' in event and isinstance(event['arguments'], dict):
            order_id = event['arguments'].get('order_id')
        elif 'input' in event and isinstance(event['input'], dict):
            order_id = event['input'].get('order_id')
        elif 'body' in event:
            try:
                body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
                order_id = body.get('order_id')
            except:
                pass
        
        if not order_id:
            return {
                "statusCode": 400,
                "error": "Missing required parameter: order_id",
                "message": "Please provide a valid order ID (e.g., ORD-1001)"
            }
        
        # Normalize order_id
        order_id = str(order_id).strip().upper()
        print(f"Looking up order: {order_id}")
        
        # Look up order in mock database
        order = MOCK_ORDERS.get(order_id)
        
        if not order:
            return {
                "statusCode": 404,
                "error": "Order not found",
                "message": f"No order found with ID: {order_id}",
                "suggestion": "Please verify your order ID and try again. Order IDs follow the format ORD-XXXX."
            }
        
        # Build response based on order status
        response = {
            "statusCode": 200,
            "order_id": order["order_id"],
            "status": order["status"],
            "order_date": order["order_date"],
            "items": order["items"],
            "total_amount": f"${order['total_amount']:.2f}",
            "shipping_address": order["shipping_address"],
            "payment_method": order["payment_method"]
        }
        
        # Add status-specific information
        if order["status"] == "Delivered":
            response["delivery_date"] = order["actual_delivery"]
            response["tracking_number"] = order["tracking_number"]
            response["message"] = f"Your order was delivered on {order['actual_delivery']}."
            
        elif order["status"] == "In Transit":
            response["tracking_number"] = order["tracking_number"]
            response["estimated_delivery"] = order["estimated_delivery"]
            response["message"] = f"Your order is on the way! Estimated delivery: {order['estimated_delivery']}."
            
        elif order["status"] == "Shipped":
            response["tracking_number"] = order["tracking_number"]
            response["estimated_delivery"] = order["estimated_delivery"]
            response["message"] = f"Your order has been shipped. Estimated delivery: {order['estimated_delivery']}."
            
        elif order["status"] == "Processing":
            response["estimated_delivery"] = order["estimated_delivery"]
            response["message"] = "Your order is being processed and will ship soon."
        
        print(f"Returning response: {json.dumps(response, default=str)}")
        return response
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "statusCode": 500,
            "error": "Internal server error",
            "message": "An error occurred while retrieving order status. Please try again later.",
            "debug": str(e)
        }
