#!/bin/bash

# Hotel AI Full Stack Deployment Script
# This script deploys both frontend and backend services using Docker

set -e  # Exit on any error

echo "🚀 Starting Hotel AI Full Stack Deployment..."
echo "================================================"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running or accessible"
    echo "Please start Docker service first:"
    echo "  sudo systemctl start docker"
    echo "  sudo usermod -aG docker \$USER"
    echo "Then log out and log back in"
    exit 1
fi

# Navigate to project root
cd /home/vm22/agent_bussiness

echo "📋 Checking project structure..."
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ docker-compose.yml not found"
    exit 1
fi

if [ ! -d "frontend" ]; then
    echo "❌ frontend directory not found"
    exit 1
fi

if [ ! -d "ai-pms-app" ]; then
    echo "❌ ai-pms-app directory not found"
    exit 1
fi

echo "✅ Project structure verified"

# Check if frontend is built
if [ ! -d "frontend/dist" ]; then
    echo "🔨 Frontend not built yet, building now..."
    
    # Setup Node.js environment
    if [ ! -f "node-v18.19.0-linux-x64/bin/node" ]; then
        echo "📦 Downloading Node.js..."
        curl -fsSL https://nodejs.org/dist/v18.19.0/node-v18.19.0-linux-x64.tar.xz | tar -xJ
    fi
    
    # Build frontend
    export PATH=$PWD/node-v18.19.0-linux-x64/bin:$PATH
    cd frontend
    npm run build
    cd ..
    
    if [ ! -d "frontend/dist" ]; then
        echo "❌ Frontend build failed"
        exit 1
    fi
    echo "✅ Frontend build completed"
fi

echo "🐳 Starting Docker services..."
echo "This will deploy:"
echo "  - Neo4j Database (ports 7474, 7687)"
echo "  - Redis Cache (port 6379)"
echo "  - Redis Queue"
echo "  - Redis Cache Service"
echo "  - Redis Socket.IO"
echo "  - Hotel AI Backend (port 8000)"
echo "  - Built Frontend"
echo ""

# Create Docker network if it doesn't exist
echo "🔗 Setting up Docker network..."
if ! docker network inspect hotel-ai-network > /dev/null 2>&1; then
    docker network create hotel-ai-network
    echo "✅ Created Docker network"
fi

# Start services with proper permissions
echo "🚀 Starting all services..."

# Stop any existing containers to avoid conflicts
echo "🛑 Stopping existing containers..."
sudo docker-compose down 2>/dev/null || true

# Start services
echo "🔥 Deploying services..."
sudo docker-compose up --build -d

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Deployment successful!"
    echo "================================================"
    echo "🌐 Access your Hotel AI System:"
    echo ""
    echo "🏠 Main Dashboard:     http://localhost:8000/dashboard"
    echo "❤️  Health Dashboard:   http://localhost:8000/health"
    echo "📊 API Documentation:  http://localhost:8000/docs"
    echo "🗃️  Neo4j Browser:    http://localhost:7474"
    echo "📊 Analytics:         http://localhost:8000/analytics"
    echo "🤖 Agent Management:  http://localhost:8000/agents"
    echo "👥 Staff Management:   http://localhost:8000/staff"
    echo ""
    echo "🔍 Check deployment status:"
    echo "  sudo docker-compose ps"
    echo ""
    echo "📋 View logs:"
    echo "  sudo docker-compose logs -f ai-app"
    echo ""
    echo "🛑 Stop services:"
    echo "  sudo docker-compose down"
    echo ""
else
    echo "❌ Deployment failed!"
    echo "Check the logs above for errors"
    exit 1
fi

echo "⏳ Waiting for services to be ready..."
echo "You can check service health with:"
echo "  curl http://localhost:8000/health"

# Display service status
sleep 10
echo ""
echo "📊 Current Service Status:"
sudo docker-compose ps