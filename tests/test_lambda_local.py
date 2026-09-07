"""
Local test script for Lambda functions
Tests the Lambda function logic without deploying to AWS
"""

import sys
import os
import json

# Add parent directory to path to import Lambda function
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lambda'))

from get_order_status import lambda_handler, MOCK_ORDERS


class MockContext:
    """Mock Lambda context for local testing"""
    
    def __init__(self):
        self.client_context = {
            'custom': {
                'bedrockAgentCoreMessageVersion': '1.0',
                'bedrockAgentCoreAwsRequestId': 'test-request-123',
                'bedrockAgentCoreMcpMessageId': 'test-mcp-456',
                'bedrockAgentCoreGatewayId': 'test-gateway-789',
                'bedrockAgentCoreTargetId': 'test-target-012',
                'bedrockAgentCoreToolName': 'OrderStatusTarget___get_order_status'
            }
        }


def test_get_order_status():
    """Test the get_order_status Lambda function"""
    
    print("="*60)
    print("LAMBDA FUNCTION LOCAL TESTS - get_order_status")
    print("="*60 + "\n")
    
    context = MockContext()
    
    test_cases = [
        {
            "name": "Valid Order - Delivered",
            "event": {"order_id": "ORD-1001"},
            "expected_status": 200,
            "expected_order_status": "Delivered"
        },
        {
            "name": "Valid Order - In Transit",
            "event": {"order_id": "ORD-1002"},
            "expected_status": 200,
            "expected_order_status": "In Transit"
        },
        {
            "name": "Valid Order - Processing",
            "event": {"order_id": "ORD-1003"},
            "expected_status": 200,
            "expected_order_status": "Processing"
        },
        {
            "name": "Valid Order - Cancelled",
            "event": {"order_id": "ORD-1004"},
            "expected_status": 200,
            "expected_order_status": "Cancelled"
        },
        {
            "name": "Invalid Order - Not Found",
            "event": {"order_id": "ORD-9999"},
            "expected_status": 404,
            "expected_error": True
        },
        {
            "name": "Missing Order ID",
            "event": {},
            "expected_status": 400,
            "expected_error": True
        },
        {
            "name": "Empty Order ID",
            "event": {"order_id": ""},
            "expected_status": 400,
            "expected_error": True
        },
        {
            "name": "Lowercase Order ID (should work)",
            "event": {"order_id": "ord-1001"},
            "expected_status": 200,
            "expected_order_status": "Delivered"
        }
    ]
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_case['name']}")
        print("-" * 60)
        print(f"Input: {json.dumps(test_case['event'])}")
        
        try:
            result = lambda_handler(test_case['event'], context)
            print(f"Output: {json.dumps(result, indent=2)}")
            
            # Verify status code
            if result.get('statusCode') == test_case['expected_status']:
                print("✅ Status code matches expected")
                
                # Verify order status if applicable
                if 'expected_order_status' in test_case:
                    if result.get('status') == test_case['expected_order_status']:
                        print(f"✅ Order status matches expected: {test_case['expected_order_status']}")
                    else:
                        print(f"❌ Order status mismatch. Expected: {test_case['expected_order_status']}, Got: {result.get('status')}")
                        failed += 1
                        continue
                
                # Verify error if applicable
                if test_case.get('expected_error'):
                    if 'error' in result:
                        print("✅ Error field present as expected")
                    else:
                        print("❌ Expected error field but not found")
                        failed += 1
                        continue
                
                print(f"✅ Test PASSED")
                passed += 1
            else:
                print(f"❌ Status code mismatch. Expected: {test_case['expected_status']}, Got: {result.get('statusCode')}")
                failed += 1
                
        except Exception as e:
            print(f"❌ Test FAILED with exception: {str(e)}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"TEST SUMMARY: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("="*60 + "\n")
    
    return failed == 0


def display_mock_orders():
    """Display all mock orders in the database"""
    print("="*60)
    print("MOCK ORDER DATABASE")
    print("="*60 + "\n")
    
    for order_id, order in MOCK_ORDERS.items():
        print(f"\n{order_id}:")
        print(f"  Customer: {order['customer_name']}")
        print(f"  Status: {order['status']}")
        print(f"  Order Date: {order['order_date']}")
        print(f"  Items: {len(order['items'])} item(s)")
        for item in order['items']:
            print(f"    - {item['product_name']} (Qty: {item['quantity']}, ${item['price']})")
        print(f"  Total: ${order['total_amount']}")
        if order.get('tracking_number'):
            print(f"  Tracking: {order['tracking_number']}")
    
    print("\n" + "="*60 + "\n")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Test Lambda functions locally"
    )
    parser.add_argument(
        "--show-orders",
        action="store_true",
        help="Display mock order database"
    )
    
    args = parser.parse_args()
    
    if args.show_orders:
        display_mock_orders()
    
    # Run tests
    success = test_get_order_status()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
