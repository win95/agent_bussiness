#!/bin/bash

# run-local.sh - Simple local development runner for Hotel AI
# Runs the app without external dependencies for basic testing

set -e

echo "🚀 Starting Hotel AI Local Development"
echo "===================================="

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Check if we're in the right directory
if [ ! -f "main.py" ]; then
    print_error "main.py not found. Please run this from the ai-pms-app directory."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_error "Virtual environment not found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    print_status "Virtual environment created and dependencies installed"
else
    print_status "Virtual environment found"
fi

# Activate virtual environment
source venv/bin/activate

# Install additional dependencies we fixed earlier
print_status "Installing additional dependencies..."
pip install langchain-core langgraph langchain-ollama langchain-openai aioredis sse-starlette 2>/dev/null || print_warning "Some dependencies may have failed to install"

# Create a simple .env.local file for local development
if [ ! -f ".env.local" ]; then
    print_status "Creating local environment configuration..."
    cat > .env.local << EOF
# Local Development Configuration
DEBUG=true
LOG_LEVEL=INFO
APP_ENV=development

# Database Configuration (using mock for local development)
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=local_dev_password
NEO4J_DATABASE=neo4j

# Redis Configuration (using mock for local development)
REDIS_URL=redis://localhost:6379/0

# LLM Configuration
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b-instruct
OLLAMA_TEMPERATURE=0.1
OLLAMA_MAX_TOKENS=4000

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=["*"]

# LangSmith Tracing (optional)
LANGCHAIN_TRACING_V2=false

# Security
JWT_SECRET_KEY=local-dev-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
EOF
    print_status "Created .env.local configuration file"
fi

# Set environment variables
export $(cat .env.local | grep -v '^#' | xargs)

print_status "Starting Hotel AI application..."
print_status "API will be available at: http://localhost:8000"
print_status "API Documentation: http://localhost:8000/docs"
print_status "Press Ctrl+C to stop the server"
echo ""

# Start the application
python main.py