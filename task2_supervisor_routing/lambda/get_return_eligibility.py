"""
Lambda function for the Returns sub-agent. Returns mock return-policy data for
demonstration purposes. Deployed as AWS Lambda `week9_t2_returns_areej`,
called by the Returns sub-agent via boto3 lambda.invoke() - same pattern as
the Order sub-agent's call to Task 1's week9_t1_areej.

Deploying this required an account-wide SCP condition: lambda:CreateFunction
in this sandbox is denied unless the request carries `owner` and `environment`
resource tags (discovered live - an initial attempt without those exact tag
keys failed with AccessDenied before the requirement was known). See
README.md for the tagged create-function command.

Mock data is keyed by the same order IDs as Task 1's get_order_status Lambda
(ORD-1001..ORD-1006) so that a single order can be asked about from either
sub-agent - this is what makes ambiguous supervisor-routing test cases
meaningful.
"""

import json
from datetime import datetime, timedelta

RETURN_WINDOW_DAYS = 30

# Mock return-eligibility database - in production this would be derived from
# the orders/fulfillment system rather than hardcoded.
MOCK_RETURNS = {
    "ORD-1001": {
        "order_id": "ORD-1001",
        "order_status": "Delivered",
        "delivery_date": "2026-09-01",
        "items": ["SmartHome Hub Pro", "SmartPlug Mini"],
        "eligible": True,
        "reason": "Delivered within the last 30 days.",
        "refund_amount": "$274.96",
        "refund_method": "Original payment method (Credit Card)",
        "already_refunded": False,
    },
    "ORD-1002": {
        "order_id": "ORD-1002",
        "order_status": "In Transit",
        "delivery_date": None,
        "items": ["SmartCam 360", "SmartSensor Door/Window"],
        "eligible": False,
        "reason": "Order has not been delivered yet. Returns can only be requested after delivery.",
        "refund_amount": None,
        "refund_method": None,
        "already_refunded": False,
    },
    "ORD-1003": {
        "order_id": "ORD-1003",
        "order_status": "Processing",
        "delivery_date": None,
        "items": ["SmartHome Hub Pro", "SmartCam 360", "SmartPlug Mini", "SmartSensor Door/Window"],
        "eligible": False,
        "reason": "Order has not shipped yet. Cancel the order instead of requesting a return.",
        "refund_amount": None,
        "refund_method": None,
        "already_refunded": False,
    },
    "ORD-1004": {
        "order_id": "ORD-1004",
        "order_status": "Cancelled",
        "delivery_date": None,
        "items": ["SmartCam 360"],
        "eligible": False,
        "reason": "This order was already cancelled and refunded on 2026-08-26. No further return is applicable.",
        "refund_amount": "$89.99",
        "refund_method": "Original payment method (Apple Pay)",
        "already_refunded": True,
    },
    "ORD-1005": {
        "order_id": "ORD-1005",
        "order_status": "Shipped",
        "delivery_date": None,
        "items": ["SmartPlug Mini", "SmartSensor Door/Window"],
        "eligible": False,
        "reason": "Order has not been delivered yet. Returns can only be requested after delivery.",
        "refund_amount": None,
        "refund_method": None,
        "already_refunded": False,
    },
    "ORD-1006": {
        "order_id": "ORD-1006",
        "order_status": "Delivered",
        "delivery_date": "2026-09-02",
        "items": ["SmartHome Hub Pro"],
        "eligible": True,
        "reason": "Delivered within the last 30 days.",
        "refund_amount": "$199.99",
        "refund_method": "Original payment method (Amazon Pay)",
        "already_refunded": False,
    },
}


def _return_deadline(delivery_date_str):
    if not delivery_date_str:
        return None
    delivered = datetime.strptime(delivery_date_str, "%Y-%m-%d")
    return (delivered + timedelta(days=RETURN_WINDOW_DAYS)).strftime("%Y-%m-%d")


def lambda_handler(event, context):
    """
    Lambda handler for get_return_eligibility action.

    Args:
        event: Dictionary containing order_id parameter
        context: Lambda context object

    Returns:
        Dictionary with return eligibility information or error message
    """
    try:
        print(f"Received event: {json.dumps(event)}")

        if "order_id" in event:
            order_id = event["order_id"]
        elif "parameters" in event and "order_id" in event["parameters"]:
            order_id = event["parameters"]["order_id"]
        elif "arguments" in event and "order_id" in event["arguments"]:
            order_id = event["arguments"]["order_id"]
        elif "input" in event and "order_id" in event["input"]:
            order_id = event["input"]["order_id"]
        else:
            order_id = ""

        order_id = str(order_id).strip().upper()

        if not order_id:
            return {
                "statusCode": 400,
                "error": "Missing required parameter: order_id",
                "message": "Please provide a valid order ID (e.g., ORD-1001)",
            }

        record = MOCK_RETURNS.get(order_id)

        if not record:
            return {
                "statusCode": 404,
                "error": "Order not found",
                "message": f"No order found with ID: {order_id}",
                "suggestion": "Please verify your order ID and try again. Order IDs follow the format ORD-XXXX.",
            }

        response = {
            "statusCode": 200,
            "order_id": record["order_id"],
            "order_status": record["order_status"],
            "items": record["items"],
            "eligible_for_return": record["eligible"],
            "reason": record["reason"],
            "return_window_days": RETURN_WINDOW_DAYS,
            "already_refunded": record["already_refunded"],
        }

        if record["delivery_date"]:
            response["delivery_date"] = record["delivery_date"]
            response["return_deadline"] = _return_deadline(record["delivery_date"])

        if record["eligible"]:
            response["refund_amount"] = record["refund_amount"]
            response["refund_method"] = record["refund_method"]
            response["message"] = (
                f"This order is eligible for return until {response.get('return_deadline')}. "
                f"Refund of {record['refund_amount']} would go to {record['refund_method']}."
            )
        elif record["already_refunded"]:
            response["refund_amount"] = record["refund_amount"]
            response["refund_method"] = record["refund_method"]
            response["message"] = record["reason"]
        else:
            response["message"] = record["reason"]

        return response

    except Exception as e:
        print(f"Error processing return eligibility request: {str(e)}")
        return {
            "statusCode": 500,
            "error": "Internal server error",
            "message": "An error occurred while checking return eligibility. Please try again later.",
        }


# Tool schema for the Returns sub-agent (Bedrock Converse toolSpec format)
TOOL_SCHEMA = {
    "name": "get_return_eligibility",
    "description": (
        "Checks whether an order is eligible for return/refund using its order ID. Returns the "
        "eligibility decision, reason, return deadline (if applicable), and refund amount/method."
    ),
    "inputSchema": {
        "type": "object",
        "description": "Input parameters for checking return eligibility",
        "properties": {
            "order_id": {
                "type": "string",
                "description": "The unique order identifier in format ORD-XXXX (e.g., ORD-1001).",
                "pattern": "^ORD-\\d{4}$",
            }
        },
        "required": ["order_id"],
    },
    "outputSchema": {
        "type": "object",
        "description": "Return eligibility information",
        "properties": {
            "statusCode": {"type": "integer"},
            "order_id": {"type": "string"},
            "eligible_for_return": {"type": "boolean"},
            "reason": {"type": "string"},
            "return_deadline": {"type": "string"},
            "refund_amount": {"type": "string"},
            "refund_method": {"type": "string"},
            "message": {"type": "string"},
            "error": {"type": "string"},
        },
        "required": ["statusCode"],
    },
}
