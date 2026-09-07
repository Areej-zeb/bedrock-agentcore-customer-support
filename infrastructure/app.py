#!/usr/bin/env python3
"""
AWS CDK App for Customer Support Bot
"""

import aws_cdk as cdk
from cdk_stack import CustomerSupportBotStack

app = cdk.App()

CustomerSupportBotStack(
    app, 
    "CustomerSupportBotStack",
    description="Customer Support Bot with Bedrock Agent, Lambda, Knowledge Base, and Guardrails",
    env=cdk.Environment(
        account=app.node.try_get_context("account"),
        region=app.node.try_get_context("region") or "us-east-1"
    )
)

app.synth()
