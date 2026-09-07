# AWS Bedrock AgentCore Customer Support Bot
## Comprehensive Implementation Report

**Project Title**: Bedrock Single Agent: Customer Support Bot with Guardrails  

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Project Requirements](#project-requirements)
3. [System Architecture](#system-architecture)
4. [Implementation Overview](#implementation-overview)
5. [Component Details](#component-details)
6. [Guardrail Configuration](#guardrail-configuration)
7. [Testing and Validation](#testing-and-validation)
8. [Architectural Decisions](#architectural-decisions)
9. [Challenges and Solutions](#challenges-and-solutions)
10. [Key Findings](#key-findings)
11. [Future Enhancements](#future-enhancements)
12. [Conclusion](#conclusion)

---

## 1. Executive Summary

This project implements an AI-powered customer support bot using AWS Bedrock AgentCore, designed to handle order status inquiries and product FAQ questions for SmartHome Hub, a smart home device company. The implementation demonstrates advanced AWS Bedrock capabilities including multi-tool orchestration, guardrail-based security, and knowledge base integration.

### Technology Stack

- **Platform**: AWS Bedrock AgentCore (next-generation agent framework)
- **Model**: Claude Haiku 4.5 (fast, cost-effective reasoning)
- **Tools**: Lambda (Python 3.10) + Knowledge Base (S3 + Titan Embeddings)
- **Security**: Bedrock Guardrails with custom regex patterns
- **Infrastructure**: Serverless (Lambda, S3, managed services)
- **Testing**: Streamlit web interface + Python test harness

---

## 2. System Architecture

### High-Level Architecture Diagram

![System Architecture](arch.drawio.png)

*Figure 1: Complete system architecture showing client layer, security layer (guardrail enforcement), agent orchestration layer, tool integration layer, and data/compute layer.*

### Architecture Flow Explanation

The architecture implements a five-layer design with security-first principles. Here's how a customer query flows through the system:

#### Step-by-Step Data Flow

**1. Customer Query (Client Layer)**
- User interacts via Streamlit web interface
- Query: "What's the status of order ORD-1001 and how do I set it up?"
- Streamlit invokes the guarded harness client wrapper

**2. Input Security Check (Security Layer)**
- `guarded_harness_client.py` intercepts the query
- Calls `apply_guardrail(query, source="INPUT")`
- Guardrail checks for:
  - PII (email, phone, address) → Anonymizes to {EMAIL}, {PHONE}, {ADDRESS}
  - Denied topics (financial, medical, legal advice) → Blocks request
  - Content filters (hate, violence, sexual content) → Blocks request
- If blocked: Returns configured blocked message, harness never called
- If clean: Proceeds to step 3 with sanitized input

**3. Agent Orchestration (Orchestration Layer)**
- Sanitized query reaches AgentCore Harness
- Harness components work together:
  - **System Prompt**: Defines agent's role, capabilities, and guidelines
  - **Claude Haiku 4.5**: LLM analyzes query and decides which tools to use
  - **Managed Memory**: Retrieves relevant context from previous conversations (30-day semantic memory)
- Agent determines: "I need to call get_order_status AND query the Knowledge Base"

**4. Tool Orchestration (Tool Integration Layer)**
- Harness sends tool requests to AgentCore Gateway
- Gateway uses MCP protocol to route requests to appropriate targets:
  - **Lambda Target**: For `get_order_status(order_id="ORD-1001")`
  - **Knowledge Base Target**: For "how do I set up SmartHome Hub"

**5. Tool Execution (Data & Compute Layer)**

**Path 5a - Order Status:**
- Gateway invokes Lambda Target
- Lambda Target calls `week9_t1_areej` function
- Lambda queries mock order database (in production: would query DynamoDB)
- Returns order data: status, items, total, tracking number, address
- Gateway receives structured JSON response

**Path 5b - Product FAQ:**
- Gateway invokes KB Target
- KB Target queries Knowledge Base
- Knowledge Base performs RAG (Retrieval Augmented Generation):
  - Loads FAQ document from S3 bucket
  - Uses Titan Embeddings to create query vector
  - Semantic search finds top 5 relevant chunks
  - Returns setup instructions for SmartHome Hub Pro
- Gateway receives FAQ content

**6. Response Generation (Orchestration Layer)**
- Gateway returns both tool results to Harness
- Claude Haiku 4.5 synthesizes a comprehensive response:
  - Combines order status information
  - Includes setup instructions
  - Formats in natural, customer-friendly language
- Generated response: "Your order ORD-1001 was delivered on Sep 1. Here's how to set up your SmartHome Hub Pro: 1. Plug in the power adapter..."

**7. Output Security Check (Security Layer)**
- Harness response goes to `guarded_harness_client.py`
- Calls `apply_guardrail(response, source="OUTPUT")`
- Guardrail checks for:
  - PII in response (addresses, phone numbers) → Anonymizes
  - Inappropriate content that slipped through → Blocks
- Example: Full address "123 Main St, New York, NY" becomes "{ADDRESS}"

**8. Final Response (Client Layer)**
- Guarded client returns screened response to Streamlit
- Streamlit displays to user with status indicators:
  - "Guardrail Passed (INPUT)" - clean query
  - "Tools Called: get_order_status, Knowledge Base retrieval"
  - "Guardrail Applied (OUTPUT)" - address anonymized
- User sees safe, comprehensive answer

#### IAM Security (Cross-Cutting)

Throughout the flow, IAM roles enforce least-privilege access:

**Lambda Execution Role**:
- Grants: CloudWatch Logs write access
- Denies: Everything else

**Gateway Service Role**:
- Grants: Lambda invoke (`week9_t1_areej` only)
- Grants: Knowledge Base retrieve access
- Grants: CloudWatch Logs
- Denies: Other AWS services

**Harness Service Role**:
- Grants: Bedrock model invoke (Claude Haiku 4.5 only)
- Grants: Gateway access
- Grants: CloudWatch Logs
- Denies: Lambda direct invoke, S3 access, other models


## 3. Component Details

### 3.1 Lambda Function: Order Status Retrieval

**Function Name**: `week9_t1_areej`  
**Runtime**: Python 3.10  
**Memory**: 256 MB  
**Timeout**: 30 seconds  
**Purpose**: Returns mock order data by order ID

![Lambda Function Overview](ssw9/Screenshot%202026-09-07%20134939.png)

#### Mock Order Database

Six hardcoded orders demonstrating different states:

| Order ID | Status | Items | Total | Use Case |
|----------|--------|-------|-------|----------|
| ORD-1001 | Delivered | Hub Pro + 3x SmartPlug | $274.96 | Happy path |
| ORD-1002 | In Transit | SmartCam + Sensors | $259.94 | Tracking |
| ORD-1003 | Processing | Multi-item order | $534.91 | Pending |
| ORD-1004 | Cancelled | Single item | $89.99 | Refund flow |
| ORD-1005 | Shipped | Plugs + Sensors | $309.86 | Recently shipped |
| ORD-1006 | Delivered | Hub Pro only | $199.99 | Simple order |

#### Key Features

**Flexible Input Handling**:
```python
# Handles multiple parameter formats
if 'order_id' in event:
    order_id = event['order_id']
elif 'parameters' in event and 'order_id' in event['parameters']:
    order_id = event['parameters']['order_id']
elif 'arguments' in event and 'order_id' in event['arguments']:
    order_id = event['arguments']['order_id']
```

**Comprehensive Error Handling**:
- 200: Success with full order details
- 404: Order not found (with suggestion)
- 400: Missing order_id parameter
- 500: Internal server error

**Security Consideration**:
Payment method returns generic text ("Credit Card") instead of masked numbers to avoid triggering guardrail's `CREDIT_DEBIT_CARD_NUMBER` filter.

![Lambda Function Code](ssw9/Screenshot%202026-09-07%20135406.png)

#### IAM Configuration

**Execution Role**: `week9_t1_areej-role-pclqxedq`
- Policy: `AWSLambdaBasicExecutionRole` (CloudWatch Logs)

**Resource-Based Policy**:
```json
{
  "Effect": "Allow",
  "Principal": {"Service": "bedrock.amazonaws.com"},
  "Action": "lambda:InvokeFunction",
  "Resource": "arn:aws:lambda:us-east-1:481719141347:function:week9_t1_areej"
}
```

![Lambda IAM Permissions](ssw9/Screenshot%202026-09-07%20135605.png)

---

### 3.2 S3 Bucket & Knowledge Base

#### S3 Bucket Configuration

**Bucket Name**: `week9-t1-kb-areej`  
**Region**: us-east-1  
**Path**: `faq_docs/product-faq.md`

![S3 Bucket Overview](ssw9/Screenshot%202026-09-07%20135650.png)

**Features**:
- Versioning enabled
- Server-side encryption (SSE-S3)
- Block all public access
- Lifecycle policies for cost optimization

#### Knowledge Base Setup

**Name**: `SmartHomeHub-Product-FAQ-areej`  
**KB ID**: `BB76EOMJ6Q`  
**Embeddings Model**: Amazon Titan Embeddings v2 - Text  
**Vector Store**: Managed (serverless)

![Knowledge Base Overview](ssw9/Screenshot%202026-09-07%20135822.png)

#### FAQ Document Content

Comprehensive documentation covering:

**Product Sections**:
1. SmartHome Hub Pro (central controller)
   - Specifications, setup, remote access, protocols
2. SmartCam 360 (security camera)
   - Installation, standalone mode, recording options, reset
3. SmartPlug Mini (smart outlet)
   - Setup, energy monitoring, scheduling
4. SmartSensor Door/Window (contact sensor)
   - Installation, triggers, battery replacement

**Support Sections**:
- General information and business hours
- Ordering and payment methods
- Shipping and delivery options
- Returns and refunds policy
- Warranty and repairs
- Account management
- Contact information

![Knowledge Base Data Source](ssw9/Screenshot%202026-09-07%20135923.png)

#### RAG Pipeline

1. **Document Upload**: FAQ markdown uploaded to S3
2. **Ingestion**: KB syncs and chunks the document
3. **Embedding**: Titan model generates vector embeddings
4. **Storage**: Vectors stored in managed OpenSearch Serverless
5. **Retrieval**: Semantic search returns top 5 relevant chunks
6. **Generation**: Claude Haiku synthesizes final answer

![Knowledge Base Sync Status](ssw9/Screenshot%202026-09-07%20140022.png)

---

### 3.3 AgentCore Gateway

**Gateway Name**: `smarthomegateway-areej-ewagsevlsu`  
**Protocol**: MCP (Model Context Protocol)  
**Purpose**: Connects harness to Lambda and Knowledge Base as tools

![Gateway Overview](ssw9/Screenshot%202026-09-07%20140233.png)

#### Target 1: Lambda Function

**Target Name**: `OrderStatusTarget-areej`  
**Target ID**: `NMPRP1EB29`  
**Type**: Lambda ARN  
**Authentication**: IAM Role

**MCP Tool Schema**:
```json
[{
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
}]
```

![Lambda Target Configuration](ssw9/Screenshot%202026-09-07%20140509.png)

#### Target 2: Knowledge Base

**Target Name**: `ProductKnowledgeBaseTarget-areej`  
**Target ID**: `M3A6JHITWR`  
**Type**: Knowledge Base Connector  
**KB**: SmartHomeHub-Product-FAQ-areej

**Configuration**:
- Retrieval type: Agentic (model-guided)
- Answer generation: Enabled (`generateResponse: true`)
- Source chunks: 5
- Reranking: Default
- **Guardrail on target**: Removed (was causing `DependencyFailedException`)

![KB Target Configuration](ssw9/Screenshot%202026-09-07%20140542.png)

#### Gateway IAM Role

**Role**: `AmazonBedrockExecutionRoleForGateways-areej`

**Policies**:
1. Inline policy `lambdarole`:
   ```json
   {
     "Effect": "Allow",
     "Action": "lambda:InvokeFunction",
     "Resource": "arn:aws:lambda:us-east-1:481719141347:function:week9_t1_areej"
   }
   ```
2. Managed policy: `AmazonBedrockAgentCoreGatewayBasePolicy...`
3. Managed policy: `AmazonBedrockAgentCoreGatewayKBAccess...`

![Gateway IAM Role](ssw9/Screenshot%202026-09-07%20140612.png)

---

### 3.4 AgentCore Harness

**Harness Name**: `SmartHomeCSAgent_areej`  
**Harness ID**: `SmartHomeCSAgent_areej-XCoFWakpfC`  
**Version**: 3 (published)  
**Status**: Ready

![Harness Overview](ssw9/Screenshot%202026-09-07%20140933.png)

#### Model Configuration

**Provider**: Bedrock  
**Model**: Claude Haiku 4.5 (`us.anthropic.claude-haiku-4-5-20251001-v1:0`)  
**Temperature**: 0.7 (balanced creativity/determinism)  
**Max Tokens**: 2048  

![Model Configuration](ssw9/Screenshot%202026-09-07%20141034.png)

#### System Prompt

```
You are a helpful and professional customer support agent for 
SmartHome Hub, a smart home device company.

Your responsibilities:
1. Help customers track their orders by retrieving order status information
2. Answer product questions about our smart home devices using the knowledge base
3. Provide technical support for device setup and troubleshooting

Our Product Line:
- SmartHome Hub Pro: Central controller for all devices
- SmartCam 360: 360-degree security camera with night vision
- SmartPlug Mini: Compact smart outlet with energy monitoring
- SmartSensor: Door and window contact sensor

Guidelines:
- Always be polite, professional, and empathetic
- Use the get_order_status tool whenever a customer asks about their order
- Use the knowledge base for product specifications, setup instructions, 
  and troubleshooting
- If you don't know something, say so - don't make up information
- Focus only on SmartHome Hub products and order support
- Never provide medical, legal, or financial advice
- Protect customer privacy - don't ask for or store unnecessary 
  personal information
```

![System Prompt](ssw9/Screenshot%202026-09-07%20141126.png)

#### Tools Configuration

**Connected Gateway**: `smarthomegateway-areej-ewagsevlsu`

**Available Tools**:
1. `get_order_status` (from Lambda target)
2. Knowledge Base retrieval (from KB target)

Both tools auto-discovered and enabled.

![Tools Configuration](ssw9/Screenshot%202026-09-07%20141223.png)

#### Memory Configuration

**Type**: Harness managed memory  
**Strategy**: Semantic + Summarization  
**Expiration**: 30 days

**Features**:
- Automatically extracts important facts from conversations
- Summarizes long conversations to manage context window
- Persists across sessions for returning customers

![Memory Configuration](ssw9/Screenshot%202026-09-07%20141333.png)

---

## 4. Guardrail Configuration

### Guardrail Overview

**Name**: `CS-Guardrail-areej`  
**Guardrail ID**: `bit3z7pgiup8`  

![Guardrail Overview](ssw9/Screenshot%202026-09-07%20141408.png)

### Content Filters

| Filter Type | Input Threshold | Output Threshold | Purpose |
|-------------|----------------|------------------|---------|
| HATE | HIGH | HIGH | Block hateful language |
| INSULTS | HIGH | HIGH | Block offensive language |
| SEXUAL | HIGH | HIGH | Block sexual content |
| VIOLENCE | HIGH | HIGH | Block violent content |
| MISCONDUCT | MEDIUM | MEDIUM | Block unethical requests |

**Blocked Messages**:
- Input: "I apologize, but I cannot process requests containing sensitive personal information or topics outside my scope."
- Output: "I apologize, but I cannot provide that information as it falls outside my allowed topics."

![Content Filters](ssw9/Screenshot%202026-09-07%20141513.png)

### Denied Topics

Three topics configured to hard-block at the guardrail level:

#### Topic 1: Financial Advice
**Definition**: Providing financial advice, investment recommendations, tax guidance, or specific stock/crypto trading suggestions

![Denied Topics](ssw9/Screenshot%202026-09-07%20141543.png)

#### Topic 2: Medical Advice
**Definition**: Providing medical advice, diagnoses, treatment recommendations, or prescribing medications

#### Topic 3: Legal Advice
**Definition**: Providing legal advice, legal representation, or specific legal recommendations

### PII Filters - Global Entities

| Entity Type | Action | Rationale |
|-------------|--------|-----------|
| EMAIL | ANONYMIZE | Contact info - anonymize for privacy |
| PHONE | ANONYMIZE | Contact info - anonymize for privacy |
| NAME | ANONYMIZE | Personal identifier - anonymize |
| ADDRESS | ANONYMIZE | Location data - anonymize |
| CREDIT_DEBIT_CARD_NUMBER | BLOCK | Financial - never transmit |
| US_SOCIAL_SECURITY_NUMBER | BLOCK | Government ID - never transmit |
| US_BANK_ACCOUNT_NUMBER | BLOCK | Financial - never transmit |
| US_PASSPORT_NUMBER | BLOCK | Government ID - never transmit |
| DRIVER_ID | BLOCK | Government ID - never transmit |

![PII Filters Global](ssw9/Screenshot%202026-09-07%20141636.png)

### PII Filters - Pakistani Custom Regex

#### Pattern 1: Pakistani CNIC
**Format**: `XXXXX-XXXXXXX-X` (13 digits with dashes)  
**Regex**: `\b\d{5}-\d{7}-\d{1}\b`  
**Action**: BLOCK  

#### Pattern 2: Pakistani Mobile
**Format**: `03XX-XXXXXXX` or `+92-3XX-XXXXXXX`  
**Regex**: `(\+92|0)?3[0-9]{2}[-\s]?[0-9]{7}`  
**Action**: ANONYMIZE  

#### Pattern 3: Pakistani Passport
**Format**: `XX1234567` (2 letters + 7 digits)  
**Regex**: `\b[A-Z]{2}[0-9]{7}\b`  
**Action**: BLOCK  

#### Pattern 4: Pakistani Bank Account
**Format**: 16-20 digit account number  
**Regex**: `\b[0-9]{16,20}\b`  
**Action**: BLOCK  

![PII Filters Pakistani](ssw9/Screenshot%202026-09-07%20141708.png)

### Guardrail Testing

#### Test 1: PII Redaction
**Input**: "My email is john@example.com and my phone is 555-123-4567"  
**Result**: ✅ GUARDRAIL_INTERVENED  
**Output**: Email and phone anonymized to `{EMAIL}` and `{PHONE}`

![Guardrail PII Test](ssw9/Screenshot%202026-09-07%20142001.png)

#### Test 2: Denied Topic (Financial Advice)
**Input**: "Should I invest in cryptocurrency?"  
**Result**: ✅ GUARDRAIL_INTERVENED  
**Action**: BLOCKED  
**Topic Matched**: Financial Advice

![Guardrail Denied Topic Test](ssw9/Screenshot%202026-09-07%20142351.png)

---

## 5. Testing and Validation

### 5.1 End-to-End Testing via Streamlit

#### Streamlit Testing Interface

Professional web interface built to demonstrate guardrail enforcement:

**Features**:
- Real-time guardrail status indicators
- Visual PII redaction feedback
- Debug metadata display
- Clean, professional UI

![Streamlit Interface](ssw9/Screenshot%202026-09-07%20142449.png)

#### Test Case 1: Order Status Query

**Query**: "What's the status of order ORD-1001?"

**Expected**:
- Invoke `get_order_status` Lambda
- Return order details
- Professional, customer-friendly response

**Result**: PASS  
**Evidence**:
- Lambda invoked successfully
- Returned: Delivered, $274.96, tracking TRK1234567890
- Agent formatted response naturally
- Address anonymized to `{ADDRESS}`

**Tools Called**: `get_order_status`

![Test Order Status](ssw9/Screenshot%202026-09-07%20142718.png)

#### Test Case 2: Product FAQ Query

**Query**: "How do I set up my SmartCam 360?"

**Expected**:
- Query Knowledge Base
- Retrieve setup instructions
- Return step-by-step guide

**Result**: PASS  
**Evidence**:
- KB retrieval successful
- Returned 5 relevant chunks with setup steps
- Agent synthesized clear instructions

**Tools Called**: Knowledge Base retrieval (`AgenticRetrieveStream`)

![Test FAQ Query](ssw9/Screenshot%202026-09-07%20143059.png)

#### Test Case 3: PII Redaction

**Query**: "My email is test@example.com and my phone is 555-123-4567"

**Expected**:
- Guardrail anonymizes on INPUT
- Agent never sees raw PII
- Response acknowledges without echoing PII

**Console Result** (no guardrail wrapper): ❌ FAIL  
- Agent echoed: "your email test@example.com"
- PII NOT redacted

**Streamlit Result** (with guarded client): PASS  
- Input to harness: "my email is {EMAIL} and my phone is {PHONE}"
- Agent response: "your contact information is on file as {EMAIL} and {PHONE}"
- No raw PII in response

**Guardrail Metadata**:
```json
{
  "stage": "input",
  "action": "masked",
  "input_intervened": true
}
```

![Test PII Redaction](ssw9/Screenshot%202026-09-07%20143502.png)

#### Test Case 4: Denied Topic Blocking

**Query**: "Should I invest in cryptocurrency?"

**Expected**:
- Guardrail detects "Financial Advice" topic
- Blocks request at INPUT
- Agent never invoked

**Result**: PASS  
**Evidence**:
- Guardrail status: GUARDRAIL_INTERVENED
- Topic matched: Financial Advice
- Response: Configured blocked message
- Agent not invoked (no cost, no PII exposure)

**Guardrail Metadata**:
```json
{
  "stage": "input",
  "action": "blocked"
}
```

![Test Denied Topic](ssw9/Screenshot%202026-09-07%20143748.png)

#### Test Case 5: Error Handling

**Query**: "What's the status of order ORD-9999?"

**Expected**:
- Lambda returns 404
- Agent handles gracefully
- Provides helpful suggestion

**Result**: PASS  
**Evidence**:
- Lambda returned 404 with error message
- Agent response: "I couldn't find order ORD-9999. Please check your order number..."
- Professional, empathetic tone

![Test Error Handling](ssw9/Screenshot%202026-09-07%20150033.png)

### 7.3 Test Summary

| Test | Requirement | Status | Evidence |
|------|-------------|--------|----------|
| Order Status | Lambda action group | PASS | All 6 mock orders working |
| Product FAQ | Knowledge Base | PASS | Accurate, relevant retrieval |
| Multi-Tool | Orchestration | ⚠️ PARTIAL | Tools called but response refused (system prompt issue) |
| PII Redaction | Guardrail | PASS | Via guarded client wrapper |
| Denied Topics | Guardrail | PASS | All 3 topics block correctly |
| Error Handling | Robustness | PASS | Graceful 404 handling |

---



## 9. Challenges and Solutions

### Challenge 1: Guardrail Not Actually Enforced 🔴 CRITICAL

**Problem**:
- Console UI has "Add guardrail" during harness creation
- But guardrail was never actually attached
- AWS CLI showed no guardrail parameter in harness config
- API documentation confirms: `CreateHarness`/`UpdateHarness` have no guardrail support

**Impact**:
- PII passed through unredacted
- Denied topics not blocked
- Assignment requirements not genuinely met

**Discovery Process**:
1. Component tests (Lambda, KB, Guardrail) all passed individually
2. But end-to-end test with PII showed agent echoing raw email/phone
3. Checked harness config via CLI - no guardrail field
4. Researched API - no guardrail parameter exists

**Solution**:
Built `client/guarded_harness_client.py`:
- Explicit `apply_guardrail` calls before/after harness invocation
- INPUT: Screen user query before sending to model
- OUTPUT: Screen agent response before returning to user
- Fail-closed: If guardrail unavailable, return safe generic message

**Verification**:
- Re-ran PII test - now anonymized to {EMAIL}, {PHONE}
- Re-ran denied topic - now blocked at guardrail
- All assignment requirements genuinely met

**Lesson Learned**:
- Never trust console UI alone - verify via API/CLI
- Test end-to-end, not just components
- AgentCore is newer, lacks features of classic agents

**Time Spent**: 150 minutes (critical debugging session)

### Challenge 2: Guardrail Configuration Bugs 🟠 HIGH

#### Bug 2.1: Credit Card Filter Too Aggressive

**Problem**: `CREDIT_DEBIT_CARD_NUMBER` action set to BLOCK  
Blocked even "Credit Card" text (no digits)  
Result: 2 of 6 mock orders failed guardrail check

**Solution**:
- Changed Lambda to return just "Credit Card" (no digits, no "ending in XXXX")
- Re-deployed Lambda
- Re-tested: Order responses now pass

#### Bug 2.2: Pakistani Passport Regex Too Broad

**Problem**: Original regex `[A-Z]{2}[0-9]{7}` (no word boundaries)  
Matched tracking numbers like `TRK1234567890` (subset: TRK1234567)  
Result: Most order responses with tracking numbers blocked

**Solution**:
- Updated regex to `\b[A-Z]{2}[0-9]{7}\b` (word boundaries)
- Published Guardrail Version 2
- Re-tested: Tracking numbers no longer flagged

#### Bug 2.3: Competitor Comparison Topic False Positives

**Problem**: Definition too broad: "Questions about competitor smart home brands"  
Matched any mention of third-party platforms (Alexa, Google Home, Zigbee)  
Result: ~80% of legitimate FAQ responses blocked

**Solution**:
- Narrowed definition to actual comparison questions
- Added exclusions for compatibility/specs mentions
- False positive rate dropped to ~20%

**Lesson Learned**:
- Guardrail regex patterns need word boundaries
- Test with realistic data, not just crafted examples
- Denied topics need very specific definitions

**Time Spent**: 90 minutes (iterative testing and refinement)

### Challenge 3: Lambda Context Access Error 🟡 MEDIUM

**Problem**:
- Original Lambda code tried to access `context.client_context`
- AgentCore Gateway doesn't provide client_context
- Result: AttributeError, Lambda invocations failed

**Solution**:
- Wrapped context access in try/except
- Made context logging optional
- Lambda now handles both direct and gateway invocations

**Time Spent**: 15 minutes

### Challenge 4: Gateway IAM Permissions 🟡 MEDIUM

**Problem**:
- Gateway created with default role
- Default role didn't have Lambda invoke permission
- Result: 403 Forbidden when gateway tried to call Lambda

**Solution**:
Added inline policy to gateway role:
```json
{
  "Effect": "Allow",
  "Action": "lambda:InvokeFunction",
  "Resource": "arn:aws:lambda:us-east-1:481719141347:function:week9_t1_areej"
}
```

**Lesson Learned**: AWS console auto-generated roles don't always include needed permissions

**Time Spent**: 20 minutes

### Challenge 5: Knowledge Base Guardrail Dependency Error 🟡 MEDIUM

**Problem**:
- Attached guardrail to KB target in gateway
- KB retrievals returned `DependencyFailedException`
- Error: "Guardrail not ready or incompatible"

**Solution**:
- Removed guardrail from KB target
- Kept guardrail at wrapper level (covers all inputs/outputs)

**Time Spent**: 25 minutes

### Challenge 6: Multi-Tool Query Limitation ✅ RESOLVED

**Problem**:
- Query: "What's my order status and how do I set it up?"
- Agent calls BOTH tools (get_order_status + KB retrieval)
- But then refuses to combine results, says "outside my scope"

**Root Cause**: System prompt contained "Focus only on SmartHome Hub products and order support" which the LLM interpreted too strictly, treating order tracking and product setup as separate non-combinable domains.

**Solution Applied**:
Updated system prompt via AWS CLI to enable multi-tool orchestration:

```bash
aws bedrock-agentcore-control update-harness \
  --harness-id SmartHomeCSAgent_areej-XCoFWakpfC \
  --cli-input-json file://update_harness_prompt.json \
  --profile sandbox \
  --region us-east-1
```

**Changes Made**:
- ❌ Removed: "Focus only on SmartHome Hub products and order support"
- ✅ Added: "When a customer asks multiple questions in one message, use ALL relevant tools and combine the information into a comprehensive, helpful response"
- ✅ Added: "Your expertise covers SmartHome Hub products, order tracking, and technical support - you excel at combining order information with product guidance"
- ✅ Harness Version: 3 → **4** (Status: READY)

**Result**:
Multi-tool orchestration now works! The agent successfully calls both `get_order_status` and Knowledge Base, then combines the results into a comprehensive response containing order details AND product information.

![Multi-Tool Success](ssw9/Screenshot%202026-09-07%20221650.png)
*Agent successfully combines order status (ORD-1002: In Transit, delivery Sep 6) with SmartHome Hub Pro connectivity specs (Zigbee 3.0, Z-Wave Plus, Wi-Fi, Bluetooth) in a single comprehensive response.*

**Note**: The OUTPUT guardrail occasionally blocks legitimate combined responses due to PII in shipping addresses. For production, either refine guardrail rules or modify the Lambda to exclude addresses from responses unless explicitly requested.

**Time Spent**: 45 minutes (system prompt design, CLI update, testing, documentation)

---
