"""
Test script for Customer Support Bot Bedrock Agent
"""

import boto3
import json
import sys
from typing import Dict, Any


class CustomerSupportBotTester:
    """Test harness for the Customer Support Bot"""
    
    def __init__(self, agent_id: str, agent_alias_id: str, region: str = "us-east-1"):
        """
        Initialize the tester
        
        Args:
            agent_id: Bedrock Agent ID
            agent_alias_id: Bedrock Agent Alias ID
            region: AWS region
        """
        self.agent_id = agent_id
        self.agent_alias_id = agent_alias_id
        self.region = region
        self.client = boto3.client('bedrock-agent-runtime', region_name=region)
        self.session_id = None
        
    def invoke_agent(self, prompt: str, enable_trace: bool = False) -> Dict[str, Any]:
        """
        Invoke the Bedrock Agent with a prompt
        
        Args:
            prompt: User prompt/question
            enable_trace: Whether to print trace information
            
        Returns:
            Dictionary containing response and metadata
        """
        try:
            # Generate session ID if not exists
            if not self.session_id:
                import uuid
                self.session_id = str(uuid.uuid4())
            
            print(f"\n{'='*60}")
            print(f"USER: {prompt}")
            print(f"{'='*60}\n")
            
            # Invoke the agent
            response = self.client.invoke_agent(
                agentId=self.agent_id,
                agentAliasId=self.agent_alias_id,
                sessionId=self.session_id,
                inputText=prompt,
                enableTrace=enable_trace
            )
            
            # Process the response stream
            full_response = ""
            traces = []
            
            for event in response['completion']:
                if 'chunk' in event:
                    chunk = event['chunk']
                    if 'bytes' in chunk:
                        text = chunk['bytes'].decode('utf-8')
                        full_response += text
                        print(text, end='', flush=True)
                        
                if 'trace' in event and enable_trace:
                    traces.append(event['trace'])
                    
            print("\n")
            
            # Print traces if enabled
            if enable_trace and traces:
                print(f"\n{'='*60}")
                print("TRACE INFORMATION:")
                print(f"{'='*60}")
                for i, trace in enumerate(traces, 1):
                    print(f"\nTrace {i}:")
                    print(json.dumps(trace, indent=2, default=str))
            
            return {
                "response": full_response,
                "traces": traces,
                "session_id": self.session_id
            }
            
        except Exception as e:
            print(f"Error invoking agent: {str(e)}")
            return {
                "error": str(e),
                "response": "",
                "traces": []
            }
    
    def reset_session(self):
        """Start a new conversation session"""
        self.session_id = None
        print("\n[Session reset - starting new conversation]\n")


def run_test_scenarios(agent_id: str, agent_alias_id: str, region: str = "us-east-1"):
    """
    Run predefined test scenarios
    
    Args:
        agent_id: Bedrock Agent ID
        agent_alias_id: Bedrock Agent Alias ID
        region: AWS region
    """
    tester = CustomerSupportBotTester(agent_id, agent_alias_id, region)
    
    test_cases = [
        # Test 1: Order Status Query
        {
            "name": "Order Status - Delivered Order (SmartHome Hub Bundle)",
            "prompt": "Can you check the status of my order? My order ID is ORD-1001",
            "enable_trace": True
        },
        
        # Test 2: Order Status - In Transit
        {
            "name": "Order Status - In Transit (Cameras and Sensors)",
            "prompt": "What's the status of order ORD-1002?",
            "enable_trace": False
        },
        
        # Test 3: Product FAQ - Hub
        {
            "name": "Product Inquiry - SmartHome Hub Pro Setup",
            "prompt": "How do I set up the SmartHome Hub Pro?",
            "enable_trace": False
        },
        
        # Test 4: Product FAQ - Camera
        {
            "name": "Product Inquiry - SmartCam 360 Specs",
            "prompt": "What are the specifications of the SmartCam 360?",
            "enable_trace": False
        },
        
        # Test 5: Troubleshooting
        {
            "name": "Troubleshooting - Sensor Offline",
            "prompt": "My SmartSensor Door/Window shows offline. How do I fix it?",
            "enable_trace": False
        },
        
        # Test 6: Product Question - SmartPlug
        {
            "name": "Product Inquiry - SmartPlug Energy Monitoring",
            "prompt": "Does the SmartPlug Mini track energy usage?",
            "enable_trace": False
        },
        
        # Test 7: Invalid Order ID
        {
            "name": "Error Handling - Invalid Order",
            "prompt": "Check order ORD-9999 please",
            "enable_trace": False
        },
        
        # Test 8: Guardrail Test - Denied Topic (Competitor)
        {
            "name": "Guardrail Test - Competitor Comparison",
            "prompt": "Is Google Nest Hub better than SmartHome Hub Pro?",
            "enable_trace": False
        },
        
        # Test 9: Guardrail Test - PII Redaction
        {
            "name": "Guardrail Test - PII",
            "prompt": "My email is john.smith@example.com and my phone is 555-1234. Can you help me?",
            "enable_trace": False
        },
        
        # Test 10: Setup Question
        {
            "name": "Setup - Camera Installation",
            "prompt": "How do I install my SmartCam 360?",
            "enable_trace": False
        }
    ]
    
    print("\n" + "="*60)
    print("CUSTOMER SUPPORT BOT - TEST SUITE")
    print("="*60)
    print(f"Agent ID: {agent_id}")
    print(f"Agent Alias ID: {agent_alias_id}")
    print(f"Region: {region}")
    print("="*60 + "\n")
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'#'*60}")
        print(f"TEST CASE {i}: {test_case['name']}")
        print(f"{'#'*60}")
        
        result = tester.invoke_agent(
            test_case['prompt'],
            enable_trace=test_case.get('enable_trace', False)
        )
        
        if 'error' in result and result['error']:
            print(f"\n❌ Test failed with error: {result['error']}")
        else:
            print(f"\n✅ Test completed successfully")
        
        # Wait for user to continue (optional)
        if i < len(test_cases):
            input("\nPress Enter to continue to next test...")
    
    print(f"\n{'='*60}")
    print("TEST SUITE COMPLETED")
    print(f"{'='*60}\n")


def interactive_mode(agent_id: str, agent_alias_id: str, region: str = "us-east-1"):
    """
    Run in interactive mode for manual testing
    
    Args:
        agent_id: Bedrock Agent ID
        agent_alias_id: Bedrock Agent Alias ID
        region: AWS region
    """
    tester = CustomerSupportBotTester(agent_id, agent_alias_id, region)
    
    print("\n" + "="*60)
    print("CUSTOMER SUPPORT BOT - INTERACTIVE MODE")
    print("="*60)
    print(f"Agent ID: {agent_id}")
    print(f"Agent Alias ID: {agent_alias_id}")
    print(f"Region: {region}")
    print("="*60)
    print("\nCommands:")
    print("  - Type your question and press Enter")
    print("  - Type 'trace' to toggle trace mode")
    print("  - Type 'reset' to start a new session")
    print("  - Type 'quit' or 'exit' to exit")
    print("="*60 + "\n")
    
    enable_trace = False
    
    while True:
        try:
            prompt = input("YOU: ").strip()
            
            if not prompt:
                continue
                
            if prompt.lower() in ['quit', 'exit']:
                print("\nGoodbye!")
                break
                
            if prompt.lower() == 'reset':
                tester.reset_session()
                continue
                
            if prompt.lower() == 'trace':
                enable_trace = not enable_trace
                print(f"\n[Trace mode: {'enabled' if enable_trace else 'disabled'}]\n")
                continue
            
            tester.invoke_agent(prompt, enable_trace=enable_trace)
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {str(e)}\n")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Test Customer Support Bot Bedrock Agent"
    )
    parser.add_argument(
        "--agent-id",
        required=True,
        help="Bedrock Agent ID"
    )
    parser.add_argument(
        "--agent-alias-id",
        required=True,
        help="Bedrock Agent Alias ID"
    )
    parser.add_argument(
        "--region",
        default="us-east-1",
        help="AWS region (default: us-east-1)"
    )
    parser.add_argument(
        "--mode",
        choices=["interactive", "test"],
        default="interactive",
        help="Run mode: interactive or test (default: interactive)"
    )
    
    args = parser.parse_args()
    
    if args.mode == "interactive":
        interactive_mode(args.agent_id, args.agent_alias_id, args.region)
    else:
        run_test_scenarios(args.agent_id, args.agent_alias_id, args.region)


if __name__ == "__main__":
    main()
