#!/bin/bash

# run-docker-main.sh - Simple Docker runner for Hotel AI main app
# Uses existing Docker setup with minimal configuration

set -e

echo "🚀 Starting Hotel AI Main App with Docker"
echo "=========================================="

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

# Stop any existing containers
print_status "Stopping existing containers..."
sg docker -c "docker stop ai-pms-app-main ai-pms-app-simple 2>/dev/null || true"
sg docker -c "docker rm ai-pms-app-main ai-pms-app-simple 2>/dev/null || true"

# Build new Docker image with all dependencies
print_status "Building Docker image with all dependencies..."
cat > Dockerfile.simple << 'EOF'
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y curl build-essential && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY ai-pms-app/requirements.txt* ./
RUN pip install --upgrade pip && \\
    pip install --no-cache-dir \\
    langchain-core \\
    langgraph \\
    langchain-ollama \\
    langchain-openai \\
    aioredis \\
    sse-starlette

# Copy application code
COPY ai-pms-app/ /app/

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \\
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info"]
EOF

# Build the image
sg docker -c "docker build -t hotel-ai-main -f Dockerfile.simple ."

# Run the container with proper network and environment
print_status "Starting Hotel AI main application..."
sg docker -c "docker run -d --name hotel-ai-main \\
    --network agent_bussiness_ai_pms_network \\
    -p 8000:8000 \\
    -e NEO4J_URI=neo4j://neo4j:7687 \\
    -e NEO4J_USERNAME=neo4j \\
    -e NEO4J_PASSWORD=hotel_ai_password_2024 \\
    -e REDIS_URL=redis://redis:6379/0 \\
    -e DEBUG=true \\
    -e LOG_LEVEL=INFO \\
    hotel-ai-main"

# Wait for container to start
print_status "Waiting for container to initialize..."
sleep 10

# Check if container is running
if sg docker -c "docker ps | grep hotel-ai-main" > /dev/null; then
    print_status "✅ Hotel AI main container is running"
    
    echo ""
    echo "🌐 Application Status:"
    echo "  📍 API: http://localhost:8000"
    echo "  📚 Documentation: http://localhost:8000/docs"
    echo "  🔍 Health Check: http://localhost:8000/health"
    echo ""
    
    # Test the health endpoint
    echo "🧪 Testing API endpoints..."
    for i in {1..5}; do
        if curl -f http://localhost:8000/health >/dev/null 2>&1; then
            print_status "✅ Health endpoint responding after ${i} attempts"
            break
        fi
        sleep 2
    done
    
    if [ $i -eq 5 ]; then
        print_warning "⚠️ Health endpoint not responding after 5 attempts"
        echo "Checking container logs..."
        sg docker -c "docker logs hotel-ai-main | tail -10"
    fi
    
    echo ""
    echo "🔍 Container Management:"
    echo "  # View logs: sg docker -c 'docker logs -f hotel-ai-main'"
    echo "  # Stop: sg docker -c 'docker stop hotel-ai-main'"
    echo "  # Restart: sg docker -c 'docker restart hotel-ai-main'"
    echo "  # Remove: sg docker -c 'docker rm hotel-ai-main'"
    echo ""
    echo "🎯 Hotel AI System is ready!"
    
else
    print_error "❌ Failed to start Hotel AI container"
    print_status "Checking Docker setup..."
    sg docker -c "docker ps"
    sg docker -c "docker network ls"
fi