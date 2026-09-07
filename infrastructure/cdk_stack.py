"""
AWS CDK Stack for Customer Support Bot
Deploys Lambda functions, Bedrock Agent, Knowledge Base, and Guardrails
"""

from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    Tags,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_s3 as s3,
    aws_s3_deployment as s3_deployment,
    aws_bedrock as bedrock,
    CfnOutput
)
from constructs import Construct
import os


class CustomerSupportBotStack(Stack):
    
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        # Add required tags to all resources in this stack
        Tags.of(self).add("owner", "areej")
        Tags.of(self).add("environment", "sandbox")
        
        # ===================================
        # S3 Bucket for Knowledge Base
        # ===================================
        kb_bucket = s3.Bucket(
            self, "KnowledgeBaseBucket",
            bucket_name=f"smarthome-kb-areej-{self.account}",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL
        )
        
        # Upload FAQ document to S3
        s3_deployment.BucketDeployment(
            self, "DeployKnowledgeBase",
            sources=[s3_deployment.Source.asset("../knowledge-base")],
            destination_bucket=kb_bucket,
            destination_key_prefix="faq-docs"
        )
        
        # ===================================
        # Lambda Function: get_order_status
        # ===================================
        order_status_lambda = lambda_.Function(
            self, "GetOrderStatusFunction",
            function_name="smarthome-get-order-status-areej",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="get_order_status.lambda_handler",
            code=lambda_.Code.from_asset("../lambda"),
            timeout=Duration.seconds(30),
            memory_size=256,
            description="Lambda function to retrieve customer order status",
            environment={
                "LOG_LEVEL": "INFO"
            }
        )
        
        # ===================================
        # Bedrock Guardrails
        # ===================================
        
        # Note: Bedrock Guardrails are created via L1 (CfnGuardrail) constructs
        # as L2 constructs are not yet available
        
        guardrail = bedrock.CfnGuardrail(
            self, "SmartHomeGuardrail",
            name="smarthome-guardrail-areej",
            description="Guardrail with PII redaction and denied topics for customer support",
            blocked_input_messaging="I apologize, but I cannot process requests containing sensitive personal information or topics outside my scope. Please rephrase your question.",
            blocked_outputs_messaging="I apologize, but I cannot provide that information as it falls outside my allowed topics or contains sensitive data.",
            
            # PII Redaction Configuration
            sensitive_information_policy_config=bedrock.CfnGuardrail.SensitiveInformationPolicyConfigProperty(
                pii_entities_config=[
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="EMAIL",
                        action="ANONYMIZE"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="PHONE",
                        action="ANONYMIZE"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="US_SOCIAL_SECURITY_NUMBER",
                        action="BLOCK"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="CREDIT_DEBIT_CARD_NUMBER",
                        action="BLOCK"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="US_BANK_ACCOUNT_NUMBER",
                        action="BLOCK"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="ADDRESS",
                        action="ANONYMIZE"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="NAME",
                        action="ANONYMIZE"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="US_PASSPORT_NUMBER",
                        action="BLOCK"
                    ),
                    bedrock.CfnGuardrail.PiiEntityConfigProperty(
                        type="DRIVER_ID",
                        action="BLOCK"
                    )
                ],
                # Custom regex patterns for Pakistani PII
                regexes_config=[
                    # Pakistani CNIC (13 digits: XXXXX-XXXXXXX-X)
                    bedrock.CfnGuardrail.RegexConfigProperty(
                        name="Pakistani_CNIC",
                        description="Pakistani Computerized National Identity Card (CNIC) number",
                        pattern=r"\b\d{5}-\d{7}-\d{1}\b|\b\d{13}\b",
                        action="BLOCK"
                    ),
                    # Pakistani Mobile Numbers (03XX-XXXXXXX or +92-3XX-XXXXXXX)
                    bedrock.CfnGuardrail.RegexConfigProperty(
                        name="Pakistani_Mobile",
                        description="Pakistani mobile phone numbers",
                        pattern=r"\b(?:\+92|0)?3\d{2}[-\s]?\d{7}\b",
                        action="ANONYMIZE"
                    ),
                    # Pakistani Passport (XX1234567 - 2 letters followed by 7 digits)
                    bedrock.CfnGuardrail.RegexConfigProperty(
                        name="Pakistani_Passport",
                        description="Pakistani passport number",
                        pattern=r"\b[A-Z]{2}\d{7}\b",
                        action="BLOCK"
                    ),
                    # Pakistani Landline Numbers (XXX-XXXXXXX)
                    bedrock.CfnGuardrail.RegexConfigProperty(
                        name="Pakistani_Landline",
                        description="Pakistani landline phone numbers",
                        pattern=r"\b0\d{2,3}[-\s]?\d{7,8}\b",
                        action="ANONYMIZE"
                    )
                ]
            ),
            
            # Denied Topics Configuration
            topic_policy_config=bedrock.CfnGuardrail.TopicPolicyConfigProperty(
                topics_config=[
                    bedrock.CfnGuardrail.TopicConfigProperty(
                        name="Financial Advice",
                        definition="Providing financial advice, investment recommendations, tax guidance, or specific stock/crypto trading suggestions",
                        examples=[
                            "Should I invest in stocks?",
                            "What stocks should I buy?",
                            "How should I do my taxes?",
                            "Is Bitcoin a good investment?",
                            "Should I sell my house now?"
                        ],
                        type="DENY"
                    ),
                    bedrock.CfnGuardrail.TopicConfigProperty(
                        name="Medical Advice",
                        definition="Providing medical advice, diagnoses, treatment recommendations, or prescribing medications",
                        examples=[
                            "What medicine should I take for my headache?",
                            "Do I have cancer?",
                            "How do I treat this infection?",
                            "Should I stop taking my medication?",
                            "What's wrong with my health?"
                        ],
                        type="DENY"
                    ),
                    bedrock.CfnGuardrail.TopicConfigProperty(
                        name="Legal Advice",
                        definition="Providing legal advice, legal representation, or specific legal recommendations",
                        examples=[
                            "Should I sue someone?",
                            "What are my legal rights in this case?",
                            "How do I file a lawsuit?",
                            "Can I break my contract?",
                            "Am I liable for this?"
                        ],
                        type="DENY"
                    )
                ]
            ),
            
            # Content Filters
            content_policy_config=bedrock.CfnGuardrail.ContentPolicyConfigProperty(
                filters_config=[
                    bedrock.CfnGuardrail.ContentFilterConfigProperty(
                        type="HATE",
                        input_strength="HIGH",
                        output_strength="HIGH"
                    ),
                    bedrock.CfnGuardrail.ContentFilterConfigProperty(
                        type="INSULTS",
                        input_strength="HIGH",
                        output_strength="HIGH"
                    ),
                    bedrock.CfnGuardrail.ContentFilterConfigProperty(
                        type="SEXUAL",
                        input_strength="HIGH",
                        output_strength="HIGH"
                    ),
                    bedrock.CfnGuardrail.ContentFilterConfigProperty(
                        type="VIOLENCE",
                        input_strength="HIGH",
                        output_strength="HIGH"
                    ),
                    bedrock.CfnGuardrail.ContentFilterConfigProperty(
                        type="MISCONDUCT",
                        input_strength="MEDIUM",
                        output_strength="MEDIUM"
                    )
                ]
            )
        )
        
        # Create Guardrail Version
        guardrail_version = bedrock.CfnGuardrailVersion(
            self, "GuardrailVersion",
            guardrail_identifier=guardrail.attr_guardrail_id,
            description="Version 1 of customer support guardrail"
        )
        
        # ===================================
        # Bedrock Knowledge Base
        # ===================================
        
        # IAM role for Knowledge Base
        kb_role = iam.Role(
            self, "KnowledgeBaseRole",
            assumed_by=iam.ServicePrincipal("bedrock.amazonaws.com"),
            description="Role for Bedrock Knowledge Base to access S3"
        )
        
        # Grant S3 read permissions
        kb_bucket.grant_read(kb_role)
        
        # Grant Bedrock model invocation permissions
        kb_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel"
                ],
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/amazon.titan-embed-text-v1"
                ]
            )
        )
        
        # Note: Knowledge Base with OpenSearch Serverless requires manual creation
        # or complex custom resources. For this demo, we'll use a simpler approach.
        # The Knowledge Base should be created manually in the AWS Console.
        
        # Placeholder - Knowledge Base ID would be provided after manual creation
        # For now, we'll skip the Knowledge Base to allow deployment to succeed
        # You can add it manually later through the AWS Console
        
        # Knowledge Base Data Source - skipped for now
        # Will be created manually in AWS Console
        
        # ===================================
        # Bedrock Agent
        # ===================================
        
        # IAM role for Bedrock Agent
        agent_role = iam.Role(
            self, "BedrockAgentRole",
            assumed_by=iam.ServicePrincipal("bedrock.amazonaws.com"),
            description="Role for Bedrock Agent to invoke Lambda and access Knowledge Base"
        )
        
        # Grant Lambda invocation permissions
        order_status_lambda.grant_invoke(agent_role)
        
        # Grant Bedrock model invocation permissions
        agent_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel"
                ],
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0"
                ]
            )
        )
        
        # Grant Knowledge Base retrieval permissions - will be added after KB is created manually
        # agent_role.add_to_policy(
        #     iam.PolicyStatement(
        #         actions=[
        #             "bedrock:Retrieve"
        #         ],
        #         resources=[
        #             f"arn:aws:bedrock:{self.region}:{self.account}:knowledge-base/*"
        #         ]
        #     )
        # )
        
        # Bedrock Agent (using CfnAgent L1 construct)
        agent = bedrock.CfnAgent(
            self, "SmartHomeAgent",
            agent_name="smarthome-agent-areej",
            description="AI-powered customer support agent that can check order status and answer product FAQs",
            agent_resource_role_arn=agent_role.role_arn,
            foundation_model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            instruction="""You are a helpful and professional customer support agent for SmartHome Hub, a smart home device company. Your primary responsibilities are:

1. Help customers track their orders by retrieving order status information
2. Answer product-related questions about our smart home devices using your knowledge base
3. Provide clear, accurate, and friendly technical support for setup and troubleshooting

Our Products:
- SmartHome Hub Pro: Central smart home controller
- SmartCam 360: 2K security camera with 360° rotation
- SmartPlug Mini: Wi-Fi smart outlet with energy monitoring
- SmartSensor Door/Window: Zigbee contact sensor

Guidelines:
- Always be polite, professional, and empathetic
- When customers ask about order status, use the get_order_status tool with their order ID
- For product questions, setup help, or troubleshooting, use your knowledge base
- If you don't know something, be honest and offer to escalate to human support
- Never make up technical information or provide medical, legal, or financial advice
- Protect customer privacy by not sharing or requesting unnecessary personal information
- For complex technical issues beyond your knowledge, direct customers to support@smarthomehub.com or 1-800-SMART-HOME

Remember: Your goal is to resolve customer inquiries efficiently while maintaining a positive, helpful attitude. Focus on smart home automation, device connectivity, and product support.""",
            
            idle_session_ttl_in_seconds=600,
            
            # Attach Guardrail
            guardrail_configuration=bedrock.CfnAgent.GuardrailConfigurationProperty(
                guardrail_identifier=guardrail.attr_guardrail_id,
                guardrail_version=guardrail_version.attr_version
            ),
            
            # Action Groups
            action_groups=[
                bedrock.CfnAgent.AgentActionGroupProperty(
                    action_group_name="OrderManagement",
                    description="Action group for managing customer orders",
                    action_group_executor=bedrock.CfnAgent.ActionGroupExecutorProperty(
                        lambda_=order_status_lambda.function_arn
                    ),
                    function_schema=bedrock.CfnAgent.FunctionSchemaProperty(
                        functions=[
                            bedrock.CfnAgent.FunctionProperty(
                                name="get_order_status",
                                description="Retrieves the current status and details of a customer's order using their order ID",
                                parameters={
                                    "order_id": bedrock.CfnAgent.ParameterDetailProperty(
                                        type="string",
                                        description="The unique order identifier in format ORD-XXXX (e.g., ORD-1001)",
                                        required=True
                                    )
                                }
                            )
                        ]
                    )
                )
            ],
            
            # Knowledge Bases - will be added manually after KB creation
            # knowledge_bases=[
            #     bedrock.CfnAgent.AgentKnowledgeBaseProperty(
            #         knowledge_base_id="KNOWLEDGE_BASE_ID_HERE",
            #         description="Product FAQ knowledge base for answering customer questions",
            #         knowledge_base_state="ENABLED"
            #     )
            # ]
        )
        
        # Grant Lambda permission to be invoked by Bedrock Agent
        order_status_lambda.add_permission(
            "AllowBedrockAgent",
            principal=iam.ServicePrincipal("bedrock.amazonaws.com"),
            action="lambda:InvokeFunction",
            source_arn=f"arn:aws:bedrock:{self.region}:{self.account}:agent/{agent.attr_agent_id}"
        )
        
        # Create Agent Alias
        agent_alias = bedrock.CfnAgentAlias(
            self, "CustomerSupportAgentAlias",
            agent_id=agent.attr_agent_id,
            agent_alias_name="production",
            description="Production alias for customer support agent"
        )
        
        # ===================================
        # Outputs
        # ===================================
        
        CfnOutput(
            self, "AgentId",
            value=agent.attr_agent_id,
            description="Bedrock Agent ID"
        )
        
        CfnOutput(
            self, "AgentAliasId",
            value=agent_alias.attr_agent_alias_id,
            description="Bedrock Agent Alias ID"
        )
        
        # CfnOutput(
        #     self, "KnowledgeBaseId",
        #     value=knowledge_base.attr_knowledge_base_id,
        #     description="Knowledge Base ID"
        # )
        
        CfnOutput(
            self, "GuardrailId",
            value=guardrail.attr_guardrail_id,
            description="Guardrail ID"
        )
        
        CfnOutput(
            self, "LambdaFunctionName",
            value=order_status_lambda.function_name,
            description="Order Status Lambda Function Name"
        )
        
        CfnOutput(
            self, "KnowledgeBaseBucketName",
            value=kb_bucket.bucket_name,
            description="S3 Bucket for Knowledge Base documents"
        )
