#!/bin/bash
# Minimal start script for Hotel AI app
echo "🚀 Starting Hotel AI System..."

# Kill existing processes
pkill -f "python main.py" 2>/dev/null || true

# Setup environment
cd /home/vm2/ductn/agent_bussiness/ai-pms-app
export PYTHONPATH="/home/vm2/ductn/agent_bussiness/ai-pms-app:$PYTHONPATH"

# Start app
echo "📡 Starting FastAPI server..."
/home/vm2/ductn/agent_bussiness/ai-pms-app/venv/bin/python main.py &
APP_PID=$!
echo "App PID: $APP_PID"

# Wait for startup
sleep 3

# Test endpoints
echo "🔍 Testing endpoints..."
curl -s http://localhost:8000/health >/dev/null 2>&1 && echo "✅ Health endpoint OK" || echo "❌ Health endpoint failed"
curl -s http://localhost:8000/v1/health >/dev/null 2>&1 && echo "✅ V1 health endpoint OK" || echo "❌ V1 health endpoint failed"

echo "🎯 Application started!"
echo "📊 Access URLs:"
echo "   Main API: http://localhost:8000"
echo "   V1 API: http://localhost:8000/v1/"
echo "   API Docs: http://localhost:8000/docs"