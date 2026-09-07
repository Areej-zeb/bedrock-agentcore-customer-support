# PowerShell deployment script for Customer Support Bot

$ErrorActionPreference = "Stop"

Write-Host "======================================"
Write-Host "Customer Support Bot - Deployment"
Write-Host "======================================"
Write-Host ""

# Check prerequisites
Write-Host "Checking prerequisites..."

# Check Node.js
try {
    $nodeVersion = node --version
    Write-Host "✅ Node.js found: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Node.js not found. Please install Node.js 20 or later." -ForegroundColor Red
    exit 1
}

# Check Python
try {
    $pythonVersion = python --version
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found. Please install Python 3.10 or later." -ForegroundColor Red
    exit 1
}

# Check AWS CLI
try {
    $awsVersion = aws --version
    Write-Host "✅ AWS CLI found: $awsVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ AWS CLI not found. Please install and configure AWS CLI." -ForegroundColor Red
    exit 1
}

# Check AgentCore CLI
try {
    $agentcoreVersion = agentcore --version
    Write-Host "✅ AgentCore CLI found: $agentcoreVersion" -ForegroundColor Green
} catch {
    Write-Host "⚠️  AgentCore CLI not found. Installing..." -ForegroundColor Yellow
    npm install -g @aws/agentcore
    Write-Host "✅ AgentCore CLI installed" -ForegroundColor Green
}

Write-Host ""
Write-Host "======================================"
Write-Host "Step 1: Validate AWS Configuration"
Write-Host "======================================"

# Get AWS account ID
$accountId = aws sts get-caller-identity --query Account --output text
$region = aws configure get region

if (-not $region) {
    $region = "us-east-1"
    Write-Host "⚠️  No default region found, using us-east-1" -ForegroundColor Yellow
}

Write-Host "AWS Account ID: $accountId"
Write-Host "AWS Region: $region"

# Update aws-targets.json
Write-Host ""
Write-Host "Updating agentcore/aws-targets.json..."
$awsTargets = @{
    account = $accountId
    region = $region
    profile = "default"
} | ConvertTo-Json

$awsTargets | Out-File -FilePath "agentcore/aws-targets.json" -Encoding UTF8
Write-Host "✅ Configuration updated" -ForegroundColor Green

Write-Host ""
Write-Host "======================================"
Write-Host "Step 2: Test Lambda Function Locally"
Write-Host "======================================"

Push-Location tests
python test_lambda_local.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Lambda tests failed. Please fix errors before deploying." -ForegroundColor Red
    Pop-Location
    exit 1
}
Pop-Location

Write-Host ""
Write-Host "======================================"
Write-Host "Step 3: Deploy with AgentCore"
Write-Host "======================================"
Write-Host ""
Write-Host "Choose deployment method:"
Write-Host "  1) Local development (agentcore dev)"
Write-Host "  2) Deploy to AWS (agentcore deploy)"
Write-Host "  3) Deploy with CDK"
Write-Host "  4) Skip deployment"
Write-Host ""
$choice = Read-Host "Enter choice [1-4]"

switch ($choice) {
    "1" {
        Write-Host ""
        Write-Host "Starting local development server..."
        agentcore dev
    }
    "2" {
        Write-Host ""
        Write-Host "Deploying to AWS..."
        agentcore deploy
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "✅ Deployment successful!" -ForegroundColor Green
            Write-Host ""
            Write-Host "Next steps:"
            Write-Host "1. Note the Agent ID and Alias ID from the output"
            Write-Host "2. Test the agent:"
            Write-Host "   cd tests"
            Write-Host "   python test_agent.py --agent-id YOUR_AGENT_ID --agent-alias-id YOUR_ALIAS_ID --mode interactive"
        } else {
            Write-Host "❌ Deployment failed. Check the error messages above." -ForegroundColor Red
            exit 1
        }
    }
    "3" {
        Write-Host ""
        Write-Host "Deploying with CDK..."
        Push-Location infrastructure
        
        # Check if venv exists
        if (-not (Test-Path "venv")) {
            Write-Host "Creating Python virtual environment..."
            python -m venv venv
        }
        
        # Activate venv
        .\venv\Scripts\Activate.ps1
        
        # Install dependencies
        Write-Host "Installing CDK dependencies..."
        pip install -r requirements.txt
        
        # Bootstrap if needed
        Write-Host "Checking CDK bootstrap..."
        cdk bootstrap "aws://$accountId/$region"
        
        # Deploy
        Write-Host "Deploying CDK stack..."
        cdk deploy --require-approval never
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "✅ CDK deployment successful!" -ForegroundColor Green
            Write-Host ""
            Write-Host "Check the Outputs section for resource IDs"
        } else {
            Write-Host "❌ CDK deployment failed." -ForegroundColor Red
            deactivate
            Pop-Location
            exit 1
        }
        
        deactivate
        Pop-Location
    }
    "4" {
        Write-Host "Skipping deployment."
    }
    default {
        Write-Host "Invalid choice. Exiting."
        exit 1
    }
}

Write-Host ""
Write-Host "======================================"
Write-Host "Deployment Complete!"
Write-Host "======================================"
Write-Host ""
Write-Host "📚 See README.md for usage instructions"
Write-Host "🧪 Run tests with: cd tests; python test_agent.py --help"
Write-Host "📊 View logs with: agentcore logs"
Write-Host "🔍 View traces with: agentcore traces list"
Write-Host ""
