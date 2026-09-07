#!/bin/bash
# Deployment script for Customer Support Bot

set -e

echo "======================================"
echo "Customer Support Bot - Deployment"
echo "======================================"
echo ""

# Check prerequisites
echo "Checking prerequisites..."

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 20 or later."
    exit 1
fi
echo "✅ Node.js found: $(node --version)"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found. Please install Python 3.10 or later."
    exit 1
fi
echo "✅ Python found: $(python3 --version)"

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI not found. Please install and configure AWS CLI."
    exit 1
fi
echo "✅ AWS CLI found: $(aws --version)"

# Check AgentCore CLI
if ! command -v agentcore &> /dev/null; then
    echo "⚠️  AgentCore CLI not found. Installing..."
    npm install -g @aws/agentcore
    echo "✅ AgentCore CLI installed"
else
    echo "✅ AgentCore CLI found: $(agentcore --version)"
fi

echo ""
echo "======================================"
echo "Step 1: Validate AWS Configuration"
echo "======================================"

# Get AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION=$(aws configure get region)

if [ -z "$REGION" ]; then
    REGION="us-east-1"
    echo "⚠️  No default region found, using us-east-1"
fi

echo "AWS Account ID: $ACCOUNT_ID"
echo "AWS Region: $REGION"

# Update aws-targets.json
echo ""
echo "Updating agentcore/aws-targets.json..."
cat > agentcore/aws-targets.json <<EOF
{
  "account": "$ACCOUNT_ID",
  "region": "$REGION",
  "profile": "default"
}
EOF
echo "✅ Configuration updated"

echo ""
echo "======================================"
echo "Step 2: Test Lambda Function Locally"
echo "======================================"

cd tests
python3 test_lambda_local.py
if [ $? -ne 0 ]; then
    echo "❌ Lambda tests failed. Please fix errors before deploying."
    exit 1
fi
cd ..

echo ""
echo "======================================"
echo "Step 3: Deploy with AgentCore"
echo "======================================"
echo ""
echo "Choose deployment method:"
echo "  1) Local development (agentcore dev)"
echo "  2) Deploy to AWS (agentcore deploy)"
echo "  3) Deploy with CDK"
echo "  4) Skip deployment"
echo ""
read -p "Enter choice [1-4]: " choice

case $choice in
    1)
        echo ""
        echo "Starting local development server..."
        agentcore dev
        ;;
    2)
        echo ""
        echo "Deploying to AWS..."
        agentcore deploy
        
        if [ $? -eq 0 ]; then
            echo ""
            echo "✅ Deployment successful!"
            echo ""
            echo "Next steps:"
            echo "1. Note the Agent ID and Alias ID from the output"
            echo "2. Test the agent:"
            echo "   cd tests"
            echo "   python3 test_agent.py --agent-id YOUR_AGENT_ID --agent-alias-id YOUR_ALIAS_ID --mode interactive"
        else
            echo "❌ Deployment failed. Check the error messages above."
            exit 1
        fi
        ;;
    3)
        echo ""
        echo "Deploying with CDK..."
        cd infrastructure
        
        # Check if venv exists
        if [ ! -d "venv" ]; then
            echo "Creating Python virtual environment..."
            python3 -m venv venv
        fi
        
        # Activate venv
        source venv/bin/activate
        
        # Install dependencies
        echo "Installing CDK dependencies..."
        pip install -r requirements.txt
        
        # Bootstrap if needed
        echo "Checking CDK bootstrap..."
        cdk bootstrap aws://$ACCOUNT_ID/$REGION
        
        # Deploy
        echo "Deploying CDK stack..."
        cdk deploy --require-approval never
        
        if [ $? -eq 0 ]; then
            echo ""
            echo "✅ CDK deployment successful!"
            echo ""
            echo "Check the Outputs section for resource IDs"
        else
            echo "❌ CDK deployment failed."
            exit 1
        fi
        
        deactivate
        cd ..
        ;;
    4)
        echo "Skipping deployment."
        ;;
    *)
        echo "Invalid choice. Exiting."
        exit 1
        ;;
esac

echo ""
echo "======================================"
echo "Deployment Complete!"
echo "======================================"
echo ""
echo "📚 See README.md for usage instructions"
echo "🧪 Run tests with: cd tests && python3 test_agent.py --help"
echo "📊 View logs with: agentcore logs"
echo "🔍 View traces with: agentcore traces list"
echo ""
