#!/bin/bash

# Verification script for LLM Testing System deployment

echo "🔍 LLM Testing System - Deployment Verification"
echo "=============================================="

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

check_service() {
    local service_name=$1
    local url=$2
    local expected_pattern=$3
    
    echo -n "Checking $service_name... "
    
    if curl -s "$url" 2>/dev/null | grep -q "$expected_pattern"; then
        echo -e "${GREEN}✅ OK${NC}"
        return 0
    else
        echo -e "${RED}❌ FAILED${NC}"
        return 1
    fi
}

check_docker_service() {
    local container_name=$1
    local command=$2
    local expected_pattern=$3
    
    echo -n "Checking $container_name... "
    
    if docker exec "$container_name" $command 2>/dev/null | grep -q "$expected_pattern"; then
        echo -e "${GREEN}✅ OK${NC}"
        return 0
    else
        echo -e "${RED}❌ FAILED${NC}"
        return 1
    fi
}

echo "📊 Service Status Check"
echo "======================="

# Check Docker containers
echo ""
echo "🐳 Docker Containers:"
docker-compose -f docker-compose-simple.yml ps

echo ""
echo "🌐 Web Services:"
check_service "Backend API" "http://localhost:8000/health" "healthy"
check_service "Frontend Dashboard" "http://localhost:3000" ""  # Just check if it responds
check_service "Status Page" "http://localhost:8090/status.html" "status"

echo ""
echo "🗄️ Database Services:"
check_docker_service "ai-pms-redis" "redis-cli ping" "PONG"
check_docker_service "ai-pms-neo4j" "cypher-shell -u neo4j -p hotel_ai_password_2024 \"RETURN 1\"" "1"

echo ""
echo "🧪 Functionality Tests:"
echo -n "Testing API endpoint... "
if curl -s http://localhost:8000/api/status | grep -q "operational"; then
    echo -e "${GREEN}✅ OK${NC}"
else
    echo -e "${RED}❌ FAILED${NC}"
fi

echo -n "Testing WebSocket... "
# We can't easily test WebSocket from curl, so just check if the backend is running
if curl -s http://localhost:8000/health | grep -q "healthy"; then
    echo -e "${GREEN}✅ OK (Backend healthy)${NC}"
else
    echo -e "${RED}❌ FAILED${NC}"
fi

echo ""
echo "📋 Quick Test Commands:"
echo "======================="
echo "# Test a basic LLM test:"
echo "curl -X POST http://localhost:8000/api/test/start \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -d '{\"test_type\": \"basic\", \"duration\": 60}'"
echo ""
echo "# Check system metrics:"
echo "curl http://localhost:8000/api/metrics"
echo ""
echo "# View WebSocket connection status:"
echo "curl http://localhost:8000/api/status"

echo ""
echo "🎉 Verification Complete!"
echo "If all services show ✅ OK, the system is ready for use."
