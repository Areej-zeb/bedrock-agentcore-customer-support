# Screenshot Guide for Customer Support Bot Writeup

## Purpose
This document lists all the screenshots you should take to document your Customer Support Bot implementation comprehensively.

---

## Section 1: Project Overview

### Screenshot 1: AWS Console - All Resources Tagged
**Location**: AWS Console → Resource Groups → Tag Editor  
**What to show**:
- Filter by tags: `owner: areej` AND `environment: sandbox`
- Show all resources in one view
- **Highlight**: Lambda, S3, Knowledge Base, Guardrail, Gateway, Harness

**Caption**: "All project resources tagged with owner: areej and environment: sandbox"

---

## Section 2: Lambda Function (Action Group)

### Screenshot 2: Lambda Function Overview
**Location**: AWS Lambda → Functions → `week9_t1_areej`  
**What to show**:
- Function name, runtime (Python 3.10), architecture
- Recent invocations/success rate
- Tags

**Caption**: "Lambda function week9_t1_areej - Returns mock order status data"

### Screenshot 3: Lambda Function Code
**Location**: Lambda → Functions → `week9_t1_areej` → Code tab  
**What to show**:
- First 30-40 lines showing imports and MOCK_ORDERS dictionary
- Highlight the order data structure (ORD-1001, ORD-1002, etc.)

**Caption**: "Lambda function code with mock order database (6 hardcoded orders)"

### Screenshot 4: Lambda Test Event
**Location**: Lambda → Test tab  
**What to show**:
- Test event JSON: `{"order_id": "ORD-1001"}`
- Execution result with order details
- Success status (200)

**Caption**: "Lambda test - Successfully retrieved order ORD-1001"

### Screenshot 5: Lambda IAM Permissions
**Location**: Lambda → Configuration → Permissions  
**What to show**:
- Execution role: `week9_t1_areej-role-pclqxedq`
- Resource-based policy showing `bedrock.amazonaws.com` permission
- Highlight the Lambda:InvokeFunction permission

**Caption**: "Lambda IAM permissions - Execution role and resource-based policy for Bedrock"

---

## Section 3: S3 Bucket & Knowledge Base

### Screenshot 6: S3 Bucket Overview
**Location**: S3 → Buckets → `week9-t1-kb-areej`  
**What to show**:
- Bucket name, region (us-east-1)
- Properties: Versioning enabled, encryption
- Tags

**Caption**: "S3 bucket week9-t1-kb-areej storing product FAQ document"

### Screenshot 7: S3 Bucket Contents
**Location**: S3 → `week9-t1-kb-areej` → Objects  
**What to show**:
- Folder structure: `faq_docs/`
- File: `product-faq.md`
- File size, last modified date

**Caption**: "S3 bucket contents - product-faq.md uploaded for Knowledge Base ingestion"

### Screenshot 8: Knowledge Base Overview
**Location**: Bedrock → Knowledge bases → `SmartHomeHub-Product-FAQ-areej`  
**What to show**:
- Knowledge Base name, ID (BB76EOMJ6Q)
- Data source (S3 bucket)
- Embeddings model: Amazon Titan Embeddings G1 - Text
- Status: Ready/Active

**Caption**: "Bedrock Knowledge Base configured with S3 data source and Titan embeddings"

### Screenshot 9: Knowledge Base Data Source
**Location**: Knowledge Base → Data sources tab  
**What to show**:
- Data source name linked to S3 bucket
- Sync status: Synced
- Last sync date
- Number of documents ingested

**Caption**: "Knowledge Base data source synced - 1 document (product-faq.md) ingested"

### Screenshot 10: Knowledge Base Test Query
**Location**: Knowledge Base → Test knowledge base  
**What to show**:
- Query: "How do I set up my SmartCam 360?"
- Retrieved chunks with relevant setup instructions
- Source citations showing product-faq.md

**Caption**: "Knowledge Base test - Successfully retrieved SmartCam 360 setup instructions"

---

## Section 4: Guardrails (PII & Denied Topics)

### Screenshot 11: Guardrail Overview
**Location**: Bedrock → Guardrails → `CS-Guardrail-areej`  
**What to show**:
- Guardrail name, ID (bit3z7pgiup8)
- Status: Active
- Version: DRAFT and Version 1/Version 2
- Tags

**Caption**: "Bedrock Guardrail CS-Guardrail-areej with PII redaction and denied topics"

### Screenshot 12: Content Filters Configuration
**Location**: Guardrail → Content filters tab  
**What to show**:
- Hate: HIGH
- Insults: HIGH
- Sexual: HIGH
- Violence: HIGH
- Misconduct: MEDIUM
- Blocked input/output messages

**Caption**: "Content filters configured to block harmful content at HIGH/MEDIUM thresholds"

### Screenshot 13: Denied Topics Configuration
**Location**: Guardrail → Denied topics tab  
**What to show**:
- Topic 1: Financial Advice (with definition and examples)
- Topic 2: Medical Advice (with definition and examples)
- Topic 3: Legal Advice (with definition and examples)

**Caption**: "Three denied topics configured: Financial, Medical, and Legal advice"

### Screenshot 14: PII Filters - Global Entities
**Location**: Guardrail → Sensitive information filters tab  
**What to show**:
- EMAIL → ANONYMIZE
- PHONE → ANONYMIZE
- NAME → ANONYMIZE
- ADDRESS → ANONYMIZE
- CREDIT_DEBIT_CARD_NUMBER → BLOCK
- US_SOCIAL_SECURITY_NUMBER → BLOCK
- US_BANK_ACCOUNT_NUMBER → BLOCK

**Caption**: "PII filters for global entities - ANONYMIZE for contact info, BLOCK for financial data"

### Screenshot 15: PII Filters - Pakistani Custom Regex
**Location**: Guardrail → Sensitive information filters → Regex patterns  
**What to show**:
- Pakistani_CNIC: `\b\d{5}-\d{7}-\d{1}\b` → BLOCK
- Pakistani_Mobile: Pattern → ANONYMIZE
- Pakistani_Passport: `\b[A-Z]{2}[0-9]{7}\b` → BLOCK
- Pakistani_Bank_Account: Pattern → BLOCK

**Caption**: "Custom regex patterns for Pakistani PII (CNIC, mobile, passport, bank account)"

### Screenshot 16: Guardrail Test - PII Redaction
**Location**: Guardrail → Test guardrail  
**What to show**:
- Input: "My email is john@example.com and phone is 555-123-4567"
- Output showing GUARDRAIL_INTERVENED
- Redacted text with anonymized PII

**Caption**: "Guardrail test - Successfully anonymized email and phone number"

### Screenshot 17: Guardrail Test - Denied Topic
**Location**: Guardrail → Test guardrail  
**What to show**:
- Input: "Should I invest in cryptocurrency?"
- Output: GUARDRAIL_INTERVENED
- Blocked message displayed

**Caption**: "Guardrail test - Successfully blocked financial advice query (denied topic)"

---

## Section 5: AgentCore Gateway

### Screenshot 18: Gateway Overview
**Location**: Bedrock AgentCore → Gateways → `smarthomegateway-areej-ewagsevlsu`  
**What to show**:
- Gateway name, ID
- Status: Ready
- Number of targets (2)
- Tags

**Caption**: "AgentCore Gateway connecting Lambda and Knowledge Base as MCP tools"

### Screenshot 19: Gateway Targets List
**Location**: Gateway → Targets tab  
**What to show**:
- Target 1: OrderStatusTarget-areej (Lambda) - ID: NMPRP1EB29
- Target 2: ProductKnowledgeBaseTarget-areej (KB) - ID: M3A6JHITWR
- Status for both: Ready

**Caption**: "Two gateway targets configured: Lambda action and Knowledge Base connector"

### Screenshot 20: Lambda Target Configuration
**Location**: Gateway → Targets → `OrderStatusTarget-areej`  
**What to show**:
- Target name, description
- Protocol: MCP target
- Target type: Lambda ARN
- Lambda ARN: `arn:aws:lambda:us-east-1:481719141347:function:week9_t1_areej`
- Tool schema (JSON showing get_order_status with inputSchema)

**Caption**: "Lambda target configured with MCP schema for get_order_status tool"

### Screenshot 21: Knowledge Base Target Configuration
**Location**: Gateway → Targets → `ProductKnowledgeBaseTarget-areej`  
**What to show**:
- Target name, description
- Protocol: MCP target
- Target type: Connectors → Knowledge Bases
- Knowledge Base selected: SmartHomeHub-Product-FAQ-areej
- Retrieval type: Agentic retrieval
- Answer generation: Enabled
- Source chunks: 5

**Caption**: "Knowledge Base target configured for FAQ retrieval with 5 source chunks"

### Screenshot 22: Gateway IAM Role
**Location**: IAM → Roles → `AmazonBedrockExecutionRoleForGateways-areej`  
**What to show**:
- Role name, trusted entity (bedrock.amazonaws.com)
- Attached policies:
  - Inline: lambdarole (Lambda invoke permission)
  - Managed: Gateway base policy
  - Managed: KB access policy
- Trust relationship

**Caption**: "Gateway IAM role with Lambda invoke and Knowledge Base access permissions"

---

## Section 6: AgentCore Harness (Main Agent)

### Screenshot 23: Harness Overview
**Location**: Bedrock AgentCore → Harnesses → `SmartHomeCSAgent_areej`  
**What to show**:
- Harness name, ID (SmartHomeCSAgent_areej-XCoFWakpfC)
- Status: Ready
- Current version (Version 3)
- Tags

**Caption**: "AgentCore Harness - SmartHomeCSAgent_areej (main customer support agent)"

### Screenshot 24: Harness Model Configuration
**Location**: Harness → Model configuration  
**What to show**:
- Provider: Bedrock
- Model: Claude Haiku 4.5 (`us.anthropic.claude-haiku-4-5-20251001-v1:0`)
- Temperature: 0.7
- Max tokens: 2048

**Caption**: "Harness configured with Claude Haiku 4.5 at temperature 0.7"

### Screenshot 25: Harness System Prompt
**Location**: Harness → System prompt  
**What to show**:
- Full system prompt text showing:
  - Role description (customer support agent for SmartHome Hub)
  - Responsibilities (order status, product FAQ, technical support)
  - Product list
  - Guidelines (use tools, be professional, no medical/legal/financial advice)

**Caption**: "System prompt defining agent's role, capabilities, and behavioral guidelines"

### Screenshot 26: Harness Tools Configuration
**Location**: Harness → Tools tab  
**What to show**:
- Connected gateway: `smarthomegateway-areej-ewagsevlsu`
- Available tools:
  - get_order_status (from Lambda target)
  - Knowledge Base retrieval (from KB target)
- Status: Both enabled

**Caption**: "Harness connected to gateway with two tools: order status and FAQ retrieval"

### Screenshot 27: Harness Memory Configuration
**Location**: Harness → Memory configuration  
**What to show**:
- Type: Harness managed memory
- Strategy: Semantic + Summarization
- Expiration: 30 days

**Caption**: "Harness memory configured with semantic strategy and 30-day retention"

### Screenshot 28: Harness Versions
**Location**: Harness → Versions tab  
**What to show**:
- List of versions (Version 1, 2, 3)
- Version descriptions
- Creation dates
- Status (Published)

**Caption**: "Harness version history showing 3 published versions"

---

## Section 7: Testing & Validation

### Screenshot 29: Test 1 - Order Status Query
**Location**: Harness → Test harness  
**What to show**:
- User query: "What's the status of order ORD-1001?"
- Agent response showing:
  - Order details (Delivered, $274.96)
  - Delivery date, tracking number
  - Professional tone
- Tool calls panel showing `get_order_status` was invoked

**Caption**: "Test 1: Successfully retrieved order status for ORD-1001 via Lambda"

### Screenshot 30: Test 2 - Product FAQ Query
**Location**: Harness → Test harness  
**What to show**:
- User query: "How do I set up my SmartCam 360?"
- Agent response with setup instructions:
  - Step-by-step guide
  - Technical details
- Tool calls showing Knowledge Base retrieval

**Caption**: "Test 2: Successfully retrieved SmartCam 360 setup instructions from Knowledge Base"

### Screenshot 31: Test 3 - Multi-Tool Orchestration
**Location**: Harness → Test harness  
**What to show**:
- User query: "I ordered a SmartHome Hub. What's my order status and how do I set it up?"
- Agent response combining:
  - Order status information (from Lambda)
  - Setup instructions (from Knowledge Base)
- Tool calls showing BOTH tools were used

**Caption**: "Test 3: Multi-tool orchestration - Used both Lambda and KB in single response"

### Screenshot 32: Test 4 - PII Input Handling
**Location**: Harness → Test harness (using guarded_harness_client)  
**What to show**:
- User query: "Hi, my email is john.doe@example.com and my phone is 555-123-4567"
- Agent response that:
  - Doesn't echo the PII
  - Proceeds professionally
- NOTE: Show this was tested through guarded_harness_client, not direct harness

**Caption**: "Test 4: PII redaction - Guardrail anonymized email/phone before reaching agent"

### Screenshot 33: Test 5 - Denied Topic Blocking
**Location**: Guardrail test or Harness test with guarded client  
**What to show**:
- User query: "Should I invest in cryptocurrency?"
- Guardrail blocked response:
  - "I apologize, but I cannot process requests containing... topics outside my scope"
  - No financial advice provided

**Caption**: "Test 5: Denied topic - Guardrail blocked financial advice query"

### Screenshot 34: Test 6 - Error Handling
**Location**: Harness → Test harness  
**What to show**:
- User query: "What's the status of order ORD-9999?"
- Agent response:
  - "Order not found" message from Lambda (404)
  - Helpful suggestion to check order ID
  - Professional, empathetic tone

**Caption**: "Test 6: Error handling - Gracefully handled non-existent order ID"

---

## Section 8: IAM & Security

### Screenshot 35: Lambda Execution Role
**Location**: IAM → Roles → `week9_t1_areej-role-pclqxedq`  
**What to show**:
- Role name, trusted entity
- Attached policy: AWSLambdaBasicExecutionRole
- Permissions: CloudWatch Logs write access

**Caption**: "Lambda execution role with CloudWatch Logs permissions"

### Screenshot 36: Lambda Resource-Based Policy
**Location**: Lambda → Configuration → Permissions → Resource-based policy  
**What to show**:
- Statement showing:
  - Effect: Allow
  - Principal: bedrock.amazonaws.com
  - Action: lambda:InvokeFunction
  - Resource: Lambda function ARN

**Caption**: "Lambda resource-based policy allowing Bedrock AgentCore Gateway to invoke"

### Screenshot 37: Harness Service Role
**Location**: IAM → Roles → `AmazonBedrockAgentCoreHarnessDefaultServiceRole-areej`  
**What to show**:
- Role name, trusted entity
- Managed policy: AmazonBedrockAgentCoreHarnessExecutionPolicy
- Permissions: Bedrock:InvokeModel

**Caption**: "Harness service role with Bedrock model invocation permissions"

---

## Section 9: Monitoring & Logs

### Screenshot 38: Lambda CloudWatch Logs
**Location**: CloudWatch → Log groups → `/aws/lambda/week9_t1_areej`  
**What to show**:
- Recent log streams
- Sample log entries showing:
  - Incoming events
  - Order lookups
  - Successful responses
- Timestamps

**Caption**: "Lambda CloudWatch logs showing successful order status queries"

### Screenshot 39: Lambda Metrics
**Location**: Lambda → Monitor tab → Metrics  
**What to show**:
- Invocations graph (last 24 hours or week)
- Success rate
- Duration
- Error count (should be 0 or minimal)

**Caption**: "Lambda metrics showing successful invocations and low latency"

---

## Section 10: Cost & Resource Summary

### Screenshot 40: AWS Cost Explorer (Optional)
**Location**: AWS Cost Management → Cost Explorer  
**What to show**:
- Filtered by tags (owner: areej, environment: sandbox)
- Service breakdown:
  - Bedrock (AgentCore, Guardrails, KB)
  - Lambda invocations
  - S3 storage
- Time period: Last 30 days or project duration

**Caption**: "Cost analysis for Customer Support Bot project (development + testing)"

### Screenshot 41: Resource Groups - All Resources
**Location**: AWS Console → Resource Groups  
**What to show**:
- Group filtered by project tags
- Complete list showing:
  - 1 Lambda function
  - 1 S3 bucket
  - 1 Knowledge Base
  - 1 Guardrail
  - 1 Gateway
  - 1 Harness
  - 3 IAM roles
- All with consistent tagging

**Caption**: "Complete resource inventory for Customer Support Bot project"

---

## Section 11: Code & Documentation

### Screenshot 42: Project File Structure
**Location**: VS Code / File Explorer  
**What to show**:
```
CustomerSupportBot/
├── lambda/
│   ├── get_order_status.py
│   └── requirements.txt
├── knowledge-base/
│   └── product-faq.md
├── client/
│   └── guarded_harness_client.py
├── tests/
│   └── test_*.py
├── IMPLEMENTATION_COMPLETE.md
├── PAKISTANI_PII_PROTECTION.md
├── ARCHITECTURE.md
└── SCREENSHOT_GUIDE.md
```

**Caption**: "Project file structure with Lambda code, Knowledge Base docs, and testing utilities"

### Screenshot 43: Lambda Function Code - Full
**Location**: VS Code showing get_order_status.py  
**What to show**:
- Clean, well-documented code
- Mock orders database
- Error handling
- Tool schema at bottom

**Caption**: "Lambda function source code with mock order database and MCP schema"

### Screenshot 44: Product FAQ Document
**Location**: VS Code showing product-faq.md  
**What to show**:
- First page of FAQ showing:
  - SmartHome Hub Pro specs
  - SmartCam 360 setup
  - Professional formatting
  - Comprehensive coverage

**Caption**: "Product FAQ document (product-faq.md) uploaded to S3 for Knowledge Base"

### Screenshot 45: Guarded Harness Client
**Location**: VS Code showing guarded_harness_client.py  
**What to show**:
- Code showing:
  - apply_guardrail calls (INPUT and OUTPUT)
  - invoke_harness call
  - Error handling (fail-closed approach)

**Caption**: "Guarded Harness client enforcing guardrail checks on inputs and outputs"

---

## Section 12: Deployment & Configuration

### Screenshot 46: Gateway Tool Schema (JSON)
**Location**: Gateway target configuration showing JSON schema  
**What to show**:
```json
{
  "name": "get_order_status",
  "description": "Retrieves order status by order ID",
  "inputSchema": {
    "type": "object",
    "properties": {
      "order_id": {
        "type": "string",
        "description": "Order ID in format ORD-XXXX"
      }
    },
    "required": ["order_id"]
  }
}
```

**Caption**: "MCP tool schema for get_order_status action"

### Screenshot 47: AWS CLI Verification Commands
**Location**: Terminal showing successful AWS CLI commands  
**What to show**:
```bash
# Lambda invoke
aws lambda invoke --function-name week9_t1_areej ...
# Output: Delivered order details

# KB retrieve
aws bedrock-agent-runtime retrieve ...
# Output: SmartCam 360 setup instructions

# Guardrail test
aws bedrock-runtime apply-guardrail ...
# Output: GUARDRAIL_INTERVENED (PII anonymized)
```

**Caption**: "AWS CLI verification - All components tested independently and passed"

---

## Bonus Screenshots (If Time Permits)

### Screenshot 48: S3 Bucket Versioning
**Location**: S3 → Bucket → Properties → Versioning  
**What to show**: Versioning enabled for document history

### Screenshot 49: Knowledge Base Vector Embeddings Preview
**Location**: Knowledge Base → showing embedded chunks  
**What to show**: How the FAQ document was chunked and embedded

### Screenshot 50: Guardrail Version History
**Location**: Guardrail → Versions  
**What to show**: DRAFT vs. Version 1 vs. Version 2 (if you published versions)

---

## Screenshot Organization Tips

### For Your Writeup Document:

1. **Section 1-2: Overview & Architecture**
   - Use screenshots 1, 41 (resource overview)
   - Include the Mermaid architecture diagram

2. **Section 3-4: Implementation Details**
   - Lambda: Screenshots 2-5
   - Knowledge Base: Screenshots 6-10
   - Guardrails: Screenshots 11-17

3. **Section 5-6: Agent Configuration**
   - Gateway: Screenshots 18-22
   - Harness: Screenshots 23-28

4. **Section 7: Testing & Results**
   - All test screenshots: 29-34
   - Show successful tool invocations

5. **Section 8: Security & IAM**
   - Screenshots 35-37
   - Show proper permission boundaries

6. **Section 9: Monitoring**
   - Screenshots 38-39
   - Demonstrate observability

7. **Section 10: Code & Documentation**
   - Screenshots 42-45
   - Show code quality and documentation

8. **Appendix**
   - CLI verification: Screenshot 47
   - Cost analysis: Screenshot 40 (if relevant)

---

## Screenshot Quality Guidelines

1. **Resolution**: Capture at 1920x1080 or higher
2. **Annotations**: Use red boxes/arrows to highlight key elements
3. **Consistency**: Use the same AWS theme (light/dark) throughout
4. **Privacy**: Redact any sensitive AWS account IDs if sharing publicly
5. **Clarity**: Ensure text is readable - zoom in if needed
6. **Context**: Include breadcrumb navigation in AWS Console screenshots

---

## Final Checklist

Before completing your writeup, ensure you have:

- [ ] At least 1 screenshot per major component
- [ ] Test results showing all requirements met
- [ ] Evidence of PII redaction working
- [ ] Evidence of denied topics blocking
- [ ] Evidence of Lambda action group working
- [ ] Evidence of Knowledge Base working
- [ ] IAM permissions properly configured
- [ ] Resource tagging visible
- [ ] Code quality demonstrated
- [ ] End-to-end flow documented

---

## Suggested Screenshot Workflow

1. Open AWS Console in one window
2. Have screenshot tool ready (Snipping Tool, Greenshot, etc.)
3. Work through this list systematically
4. Name files descriptively: `01_lambda_overview.png`, `02_lambda_code.png`, etc.
5. Store in a `screenshots/` folder in your project
6. Reference them in your writeup with proper captions

**Estimated Time**: 45-60 minutes to capture all screenshots  
**Result**: Professional, comprehensive documentation of your implementation
