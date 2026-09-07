"""
Lambda function to retrieve order status information.
This function returns mock order data for demonstration purposes.
"""

import json
from datetime import datetime, timedelta

# Mock order database - in production, this would query DynamoDB or RDS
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
        "payment_method": "Credit Card"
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
            },
            {
                "product_name": "SmartCam 360",
                "quantity": 1,
                "price": 89.99
            },
            {
                "product_name": "SmartPlug Mini",
                "quantity": 5,
                "price": 24.99
            },
            {
                "product_name": "SmartSensor Door/Window",
                "quantity": 6,
                "price": 19.99
            }
        ],
        "total_amount": 534.91,
        "shipping_address": "789 Pine Street, Chicago, IL 60601",
        "tracking_number": None,
        "estimated_delivery": "2026-09-08",
        "actual_delivery": None,
        "payment_method": "Credit Card"
    },
    "ORD-1004": {
        "order_id": "ORD-1004",
        "customer_name": "Emily Rodriguez",
        "order_date": "2026-08-25",
        "status": "Cancelled",
        "items": [
            {
                "product_name": "SmartCam 360",
                "quantity": 1,
                "price": 89.99
            }
        ],
        "total_amount": 89.99,
        "shipping_address": "321 Elm Drive, Miami, FL 33101",
        "tracking_number": None,
        "estimated_delivery": None,
        "actual_delivery": None,
        "payment_method": "Apple Pay",
        "cancellation_reason": "Customer ordered wrong model",
        "refund_status": "Refunded",
        "refund_date": "2026-08-26"
    },
    "ORD-1005": {
        "order_id": "ORD-1005",
        "customer_name": "David Park",
        "order_date": "2026-09-02",
        "status": "Shipped",
        "items": [
            {
                "product_name": "SmartPlug Mini",
                "quantity": 6,
                "price": 24.99
            },
            {
                "product_name": "SmartSensor Door/Window",
                "quantity": 8,
                "price": 19.99
            }
        ],
        "total_amount": 309.86,
        "shipping_address": "555 Maple Court, Seattle, WA 98101",
        "tracking_number": "TRK5555666777",
        "estimated_delivery": "2026-09-05",
        "actual_delivery": None,
        "payment_method": "Google Pay"
    },
    "ORD-1006": {
        "order_id": "ORD-1006",
        "customer_name": "Lisa Martinez",
        "order_date": "2026-08-30",
        "status": "Delivered",
        "items": [
            {
                "product_name": "SmartHome Hub Pro",
                "quantity": 1,
                "price": 199.99
            }
        ],
        "total_amount": 199.99,
        "shipping_address": "222 Sunset Blvd, Austin, TX 78701",
        "tracking_number": "TRK9999888777",
        "estimated_delivery": "2026-09-03",
        "actual_delivery": "2026-09-02",
        "payment_method": "Amazon Pay"
    }
}


def lambda_handler(event, context):
    """
    Lambda handler for get_order_status action.
    
    Args:
        event: Dictionary containing order_id parameter
        context: Lambda context object with BedrockAgentCore metadata
        
    Returns:
        Dictionary with order status information or error message
    """
    
    try:
        # Log the incoming event for debugging
        print(f"Received event: {json.dumps(event)}")
        
        # Extract order_id from event - handle multiple formats
        # AgentCore Gateway might wrap parameters differently
        if 'order_id' in event:
            order_id = event['order_id']
        elif 'parameters' in event and 'order_id' in event['parameters']:
            order_id = event['parameters']['order_id']
        elif 'arguments' in event and 'order_id' in event['arguments']:
            order_id = event['arguments']['order_id']
        elif 'input' in event and 'order_id' in event['input']:
            order_id = event['input']['order_id']
        else:
            order_id = ''
        
        order_id = str(order_id).strip().upper()
        
        if not order_id:
            return {
                "statusCode": 400,
                "error": "Missing required parameter: order_id",
                "message": "Please provide a valid order ID (e.g., ORD-1001)"
            }
        
        # Log context information for debugging (optional)
        try:
            if context and hasattr(context, 'client_context') and context.client_context:
                custom_context = context.client_context.get('custom', {})
                gateway_id = custom_context.get('bedrockAgentCoreGatewayId', 'N/A')
                tool_name = custom_context.get('bedrockAgentCoreToolName', 'N/A')
                print(f"Request from Gateway: {gateway_id}, Tool: {tool_name}")
        except Exception as ctx_error:
            print(f"Could not read context: {ctx_error}")
        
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
            
        elif order["status"] == "Cancelled":
            response["cancellation_reason"] = order.get("cancellation_reason", "N/A")
            response["refund_status"] = order.get("refund_status", "N/A")
            response["refund_date"] = order.get("refund_date", "N/A")
            response["message"] = f"This order was cancelled. Refund status: {order.get('refund_status', 'Pending')}."
        
        return response
        
    except Exception as e:
        print(f"Error processing order status request: {str(e)}")
        return {
            "statusCode": 500,
            "error": "Internal server error",
            "message": "An error occurred while retrieving order status. Please try again later."
        }


# Tool schema for AgentCore Gateway
TOOL_SCHEMA = {
    "name": "get_order_status",
    "description": "Retrieves the current status and details of a customer's order using their order ID. Returns information including order status, items ordered, shipping address, tracking number (if available), and estimated/actual delivery dates.",
    "inputSchema": {
        "type": "object",
        "description": "Input parameters for retrieving order status",
        "properties": {
            "order_id": {
                "type": "string",
                "description": "The unique order identifier in format ORD-XXXX (e.g., ORD-1001). This is provided to customers in their order confirmation email.",
                "pattern": "^ORD-\\d{4}$"
            }
        },
        "required": ["order_id"]
    },
    "outputSchema": {
        "type": "object",
        "description": "Order status information",
        "properties": {
            "statusCode": {
                "type": "integer",
                "description": "HTTP status code (200 for success, 404 for not found, 400 for bad request, 500 for error)"
            },
            "order_id": {
                "type": "string",
                "description": "The order ID"
            },
            "status": {
                "type": "string",
                "description": "Current order status",
                "enum": ["Processing", "Shipped", "In Transit", "Delivered", "Cancelled"]
            },
            "order_date": {
                "type": "string",
                "description": "Date when order was placed (YYYY-MM-DD format)"
            },
            "items": {
                "type": "array",
                "description": "List of items in the order",
                "items": {
                    "type": "object",
                    "properties": {
                        "product_name": {"type": "string"},
                        "quantity": {"type": "integer"},
                        "price": {"type": "number"}
                    }
                }
            },
            "total_amount": {
                "type": "string",
                "description": "Total order amount in USD"
            },
            "tracking_number": {
                "type": "string",
                "description": "Shipping tracking number (if order has shipped)"
            },
            "estimated_delivery": {
                "type": "string",
                "description": "Estimated delivery date (YYYY-MM-DD format)"
            },
            "message": {
                "type": "string",
                "description": "Human-readable status message"
            },
            "error": {
                "type": "string",
                "description": "Error message if request failed"
            }
        },
        "required": ["statusCode"]
    }
}
