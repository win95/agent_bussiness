#!/bin/bash
echo "🚀 Setting up AI PMS Local Development Environment"

# 1. Start local services
echo "📦 Starting local services (Redis, Neo4j)..."
docker-compose -f docker-compose-local.yml up -d

# 2. Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 30

# 3. Check services are running
echo "🔍 Checking service status..."
if docker ps --format 'table {{.Names}}\t{{.Status}}' | grep -E "ai-pms-redis|ai-pms-neo4j" | grep -q "Up"; then
    echo "✅ Services are running"
else
    echo "❌ Some services failed to start"
    echo "Run 'docker-compose -f docker-compose-local.yml logs' for details"
    exit 1
fi

# 4. Set up Python environment
echo "🐍 Setting up Python environment..."
cd ai-pms-app

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# 5. Install dependencies
echo "📦 Installing backend dependencies..."
pip install -r ../../requirements-backend.txt

if [ $? -eq 0 ]; then
    echo "✅ Dependencies installed successfully"
else
    echo "❌ Dependency installation failed"
    exit 1
fi

# 6. Start backend
echo "🚀 Starting AI PMS Backend..."
echo ""
echo "✅ Backend will be available at: http://localhost:8000"
echo "✅ API Documentation: http://localhost:8000/docs"
echo "✅ Neo4j Browser: http://localhost:7474"
echo "✅ SSE Endpoints: http://localhost:8000/sse/*"
echo ""
echo "🏨 AI PMS System Ready!"
echo ""

# Start the FastAPI server
echo "🌐 Starting FastAPI server on http://localhost:8000"
echo "Press Ctrl+C to stop the server"
echo ""

uvicorn main:app --reload --host 0.0.0.0 --port 8000