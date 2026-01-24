#!/bin/bash

# system_up.sh - Streamlined system startup without docker-compose
# Starts essential services: Neo4j, Redis, Backend, Frontend

set -e

echo "🚀 Starting AI PMS System (Direct Docker)"
echo "=========================================="

# Basic colored output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Health check functions
check_neo4j() {
    if docker exec ai-pms-neo4j cypher-shell -u neo4j -p ai_pms_system_password_2024 "RETURN 1" >/dev/null 2>&1; then
        print_status "✅ Neo4j is healthy"
        return 0
    else
        print_error "❌ Neo4j not ready"
        return 1
    fi
}

check_redis() {
    if docker exec ai-pms-redis redis-cli ping >/dev/null 2>&1; then
        print_status "✅ Redis is healthy"
        return 0
    else
        print_error "❌ Redis not ready"
        return 1
    fi
}

check_backend() {
    if curl -s http://localhost:8000/health >/dev/null 2>&1; then
        print_status "✅ Backend API is healthy"
        return 0
    else
        print_error "❌ Backend API not ready"
        return 1
    fi
}

check_frontend() {
    local port=${1:-3000}
    if curl -s "http://localhost:${port}" >/dev/null 2>&1; then
        print_status "✅ Frontend Dashboard is healthy"
        return 0
    else
        print_warning "⚠️ Frontend Dashboard may still be building"
        return 0
    fi
}

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    print_error "Docker is not running. Please start Docker and try again."
    exit 1
fi
print_status "Docker is running"

# Create network if needed
print_status "Creating network if needed..."
docker network create hotel_network 2>/dev/null || true

# Stop and remove existing containers
print_status "Cleaning up existing containers..."
docker stop ai-pms-neo4j ai-pms-redis ai-pms-backend ai-pms-dashboard 2>/dev/null || true
docker rm ai-pms-neo4j ai-pms-redis ai-pms-backend ai-pms-dashboard 2>/dev/null || true

# Check if images exist
print_status "Checking Docker images..."
if ! docker images | grep -q "ai-pms-backend"; then
    print_error "Backend image not found. Please build first:"
    print_error "  docker build -f Dockerfile.simple -t ai-pms-backend:latest ."
    exit 1
fi

if ! docker images | grep -q "ai-pms-dashboard"; then
    print_error "Dashboard image not found. Please build first:"
    print_error "  cd dashboard && docker build -t ai-pms-dashboard:latest ."
    exit 1
fi

# Start services in dependency order
print_status "Starting Neo4j database..."
docker run -d \
  --name ai-pms-neo4j \
  --restart unless-stopped \
  --network hotel_network \
  -p 7474:7474 \
  -p 7687:7687 \
  -v neo4j_data:/data \
  -e NEO4J_AUTH=neo4j/ai_pms_system_password_2024 \
  -e NEO4J_dbms_memory_heap_initial__size=512m \
  -e NEO4J_dbms_memory_heap_max__size=1g \
  -e NEO4J_dbms_memory_pagecache_size=512m \
  -e NEO4J_dbms_default__database=neo4j \
  -e NEO4J_PLUGINS=["apoc"] \
  neo4j:5.15-community

print_status "Starting Redis..."
docker run -d \
  --name ai-pms-redis \
  --restart unless-stopped \
  --network hotel_network \
  -p 6379:6379 \
  -v redis_data:/data \
  redis:7-alpine redis-server --appendonly yes

# Wait for databases to initialize
print_status "Waiting for databases to initialize..."
sleep 25

# Check database health
print_status "Checking database health..."
for i in {1..10}; do
    if check_neo4j && check_redis; then
        break
    fi
    if [ $i -eq 10 ]; then
        print_warning "Databases may still be initializing, continuing anyway..."
    fi
    sleep 3
done

print_status "Starting Backend API..."
docker run -d \
  --name ai-pms-backend \
  --restart unless-stopped \
  --network hotel_network \
  -p 8000:8000 \
  -e ENVIRONMENT=production \
  -e DEBUG=false \
  -e NEO4J_URI=bolt://neo4j:7687 \
  -e NEO4J_USERNAME=neo4j \
  -e NEO4J_PASSWORD=ai_pms_system_password_2024 \
  -e REDIS_URL=redis://redis:6379/0 \
  -e OPENAI_API_KEY=${OPENAI_API_KEY:-mock-development-key-llm-testing} \
  -e OPENAI_MODEL=gpt-4 \
  ai-pms-backend:latest

# Wait for backend
print_status "Waiting for backend to start..."
sleep 20

print_status "Starting Frontend Dashboard..."
# Check if port 3000 is already in use
if docker ps --format "{{.Ports}}" | grep -q ":3000->80/tcp"; then
    print_warning "Port 3000 is already in use, using port 3001 instead..."
    docker run -d \
      --name ai-pms-dashboard \
      --restart unless-stopped \
      --network hotel_network \
      -p 3001:80 \
      -e NODE_ENV=production \
      -e REACT_APP_API_URL=http://localhost:8000 \
      -e REACT_APP_WS_URL=ws://localhost:8000 \
      ai-pms-dashboard:latest
    DASHBOARD_PORT=3001
else
    docker run -d \
      --name ai-pms-dashboard \
      --restart unless-stopped \
      --network hotel_network \
      -p 3000:80 \
      -e NODE_ENV=production \
      -e REACT_APP_API_URL=http://localhost:8000 \
      -e REACT_APP_WS_URL=ws://localhost:8000 \
      ai-pms-dashboard:latest
    DASHBOARD_PORT=3000
fi

# Wait for services to be ready
print_status "Waiting for services to fully initialize..."
sleep 25

# Perform health checks
print_status "Performing health checks..."
overall_healthy=true

if ! check_neo4j; then overall_healthy=false; fi
if ! check_redis; then overall_healthy=false; fi
if ! check_backend; then overall_healthy=false; fi
if ! check_frontend $DASHBOARD_PORT; then overall_healthy=false; fi

# Display access information
echo ""
echo "🎉 System Startup Complete!"
echo "==========================="
echo ""
echo "📱 Access Points:"
echo "  🌐 Frontend Dashboard: http://localhost:${DASHBOARD_PORT:-3000}"
echo "  🔌 Backend API: http://localhost:8000"
echo "  📚 API Documentation: http://localhost:8000/docs"
echo "  🗄️ Neo4j Browser: http://localhost:7474"
echo ""
echo "🔑 Default Credentials:"
echo "  Neo4j Username: neo4j"
echo "  Neo4j Password: ai_pms_system_password_2024"
echo ""
echo "🔧 Quick Commands:"
echo "  # Check container status"
echo "  docker ps"
echo ""
echo "  # View logs"
echo "  docker logs ai-pms-backend"
echo "  docker logs ai-pms-dashboard"
echo "  docker logs ai-pms-neo4j"
echo "  docker logs ai-pms-redis"
echo ""
echo "🛑 To stop services:"
echo "  ./system_down.sh"
echo ""

if [ "$overall_healthy" = true ]; then
    print_status "🎯 All services are healthy and ready!"
else
    print_warning "⚠️ Some services may still be starting up. Check logs if needed."
fi

print_status "📝 Open http://localhost:3000 to access the dashboard"