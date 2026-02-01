#!/bin/bash

# Hotel AI Independent Services Setup Script (Alternative Ports)
# Sets up backend, database, and frontend as independent services with non-conflicting ports

set -e

echo "🏨 Setting up Hotel AI Independent Services (Alternative Ports)..."

# Function to check if service is running
check_service() {
    local port=$1
    local name=$2
    
    if curl -f "http://localhost:$port" > /dev/null 2>&1; then
        echo "✅ $name is running on port $port"
        return 0
    else
        echo "❌ $name is not responding on port $port"
        return 1
    fi
}

# Function to wait for service
wait_for_service() {
    local port=$1
    local name=$2
    local max_attempts=30
    local attempt=1
    
    echo "⏳ Waiting for $name to be ready..."
    while [ $attempt -le $max_attempts ]; do
        if check_service $port $name; then
            echo "✅ $name is ready!"
            return 0
        fi
        echo "   Attempt $attempt/$max_attempts - waiting 2 seconds..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    echo "❌ $name failed to start within timeout period"
    return 1
}

echo ""
echo "🗄️  Starting Database Services..."
docker compose -f docker-compose.independent.yml up -d redis neo4j

echo ""
echo "⏳ Waiting for databases to be ready..."
wait_for_service "6380" "Redis"
wait_for_service "7475" "Neo4j"

echo ""
echo "🔧 Starting Backend Service..."
docker compose -f docker-compose.independent.yml up -d backend

echo ""
echo "⏳ Waiting for backend to be ready..."
wait_for_service "8001" "Backend API"

echo ""
echo "🌐 Starting Frontend Service..."
docker compose -f docker-compose.independent.yml up -d frontend

echo ""
echo "⏳ Waiting for frontend to be ready..."
wait_for_service "3001" "Frontend"

echo ""
echo "🎉 Hotel AI Independent Services Setup Complete!"
echo ""
echo "📍 Service URLs (Independent Setup):"
echo "   • Backend API:    http://localhost:8001"
echo "   • API Docs:       http://localhost:8001/docs"
echo "   • Frontend:       http://localhost:3001"
echo "   • Neo4j Browser:  http://localhost:7475"
echo "   • Redis CLI:      docker exec -it hotel-redis-indie redis-cli"
echo ""
echo "🔌 Port Mappings:"
echo "   • Backend: 8000 (container) → 8001 (host)"
echo "   • Frontend: 3000 (container) → 3001 (host)"
echo "   • Neo4j HTTP: 7474 → 7475"
echo "   • Neo4j Bolt: 7687 → 7688"
echo "   • Redis: 6379 → 6380"
echo ""
echo "🛠️  Management Commands:"
echo "   • View logs:       docker compose -f docker-compose.independent.yml logs -f [service]"
echo "   • Stop all:        docker compose -f docker-compose.independent.yml down"
echo "   • Restart:         docker compose -f docker-compose.independent.yml restart [service]"
echo "   • Scale backend:   docker compose -f docker-compose.independent.yml up -d --scale backend=3"
echo ""
echo "📊 Health Check:"
docker compose -f docker-compose.independent.yml ps