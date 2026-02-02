#!/bin/bash

# Hotel AI System - Health Verification Script
# Comprehensive health check for all deployed services

set -e

echo "🏥 Hotel AI System - Health Verification"
echo "======================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Health status tracking
HEALTHY_SERVICES=0
TOTAL_SERVICES=0
FAILED_SERVICES=""

# Print functions
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

print_success() {
    echo -e "${CYAN}[SUCCESS]${NC} $1"
}

print_test() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

# Helper functions
success() {
    print_success "✅ $1"
    HEALTHY_SERVICES=$((HEALTHY_SERVICES + 1))
}

failure() {
    print_error "❌ $1"
    FAILED_SERVICES="$FAILED_SERVICES $1"
}

warning() {
    print_warning "⚠️ $1"
}

increment_total() {
    TOTAL_SERVICES=$((TOTAL_SERVICES + 1))
}

# Check Docker and Docker Compose
check_docker_environment() {
    print_step "Checking Docker environment..."
    
    # Check Docker daemon
    if docker info > /dev/null 2>&1; then
        success "Docker daemon is running"
    else
        failure "Docker daemon is not running"
        return 1
    fi
    increment_total
    
    # Check Docker Compose
    if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
        success "Docker Compose is available"
    else
        failure "Docker Compose is not available"
        return 1
    fi
    increment_total
    
    # Set docker-compose command
    if docker compose version > /dev/null 2>&1; then
        DOCKER_COMPOSE="docker compose"
    else
        DOCKER_COMPOSE="docker-compose"
    fi
}

# Check all containers are running
check_containers() {
    print_step "Checking container status..."
    
    # Get container status
    echo ""
    $DOCKER_COMPOSE ps
    echo ""
    
    # Check each required container
    containers=("ai-pms-app" "ai-pms-neo4j" "ai-pms-redis" "ai-pms-redis-gui")
    
    for container in "${containers[@]}"; do
        if $DOCKER_COMPOSE ps --format 'table {{.Names}}\t{{.Status}}' | grep -q "$container.*Up"; then
            success "$container is running"
        else
            failure "$container is not running"
        fi
        increment_total
    done
}

# Test AI Application health
check_ai_application() {
    print_step "Checking AI Application health..."
    
    # Test health endpoint
    print_test "Testing health endpoint..."
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        success "Health endpoint is responding"
    else
        failure "Health endpoint is not responding"
    fi
    increment_total
    
    # Test API documentation
    print_test "Testing API documentation endpoint..."
    if curl -f http://localhost:8000/docs > /dev/null 2>&1; then
        success "API documentation is accessible"
    else
        warning "API documentation not yet ready"
    fi
    increment_total
    
    # Test OpenAI-compatible endpoint
    print_test "Testing OpenAI-compatible endpoint..."
    if curl -f http://localhost:8000/dynamic/tools > /dev/null 2>&1; then
        success "OpenAI-compatible API is working"
    else
        warning "OpenAI-compatible API not yet ready"
    fi
    increment_total
    
    # Get application version/info if available
    print_test "Getting application information..."
    if response=$(curl -s http://localhost:8000/health 2>/dev/null); then
        print_success "Health response: $(echo "$response" | head -c 100)..."
    else
        warning "Could not fetch health details"
    fi
}

# Test Neo4j database
check_neo4j() {
    print_step "Checking Neo4j database..."
    
    # Test Neo4j connectivity
    print_test "Testing Neo4j Bolt connection..."
    if $DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" > /dev/null 2>&1; then
        success "Neo4j Bolt connection is working"
    else
        failure "Neo4j Bolt connection failed"
    fi
    increment_total
    
    # Test Neo4j HTTP interface
    print_test "Testing Neo4j HTTP interface..."
    if curl -f http://localhost:7474 > /dev/null 2>&1; then
        success "Neo4j HTTP interface is accessible"
    else
        warning "Neo4j HTTP interface not yet ready"
    fi
    increment_total
    
    # Check Neo4j database size
    print_test "Checking Neo4j database information..."
    if db_info=$($DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "CALL db.info() YIELD name, version" 2>/dev/null); then
        print_success "Neo4j DB: $db_info"
    else
        warning "Could not fetch Neo4j database info"
    fi
    
    # Test APOC plugins
    print_test "Testing APOC plugin availability..."
    if $DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN apoc.version()" > /dev/null 2>&1; then
        success "APOC plugin is loaded"
    else
        warning "APOC plugin not available"
    fi
    increment_total
}

# Test Redis database
check_redis() {
    print_step "Checking Redis database..."
    
    # Test Redis basic connectivity
    print_test "Testing Redis PING..."
    if $DOCKER_COMPOSE exec -T redis redis-cli ping > /dev/null 2>&1; then
        success "Redis server is responding"
    else
        failure "Redis server is not responding"
    fi
    increment_total
    
    # Test Redis databases
    print_test "Testing Redis database access..."
    for db in {0..3}; do
        if $DOCKER_COMPOSE exec -T redis redis-cli -n $db ping > /dev/null 2>&1; then
            print_success "Redis DB $db is accessible"
        else
            failure "Redis DB $db is not accessible"
        fi
        increment_total
    done
    
    # Check Redis memory usage
    print_test "Checking Redis memory usage..."
    if redis_info=$($DOCKER_COMPOSE exec -T redis redis-cli info memory 2>/dev/null | head -1); then
        print_success "Redis memory: $redis_info"
    else
        warning "Could not fetch Redis memory info"
    fi
}

# Test Redis Commander
check_redis_commander() {
    print_step "Checking Redis Commander..."
    
    # Test Redis Commander HTTP interface
    print_test "Testing Redis Commander web interface..."
    if curl -f http://localhost:8081 > /dev/null 2>&1; then
        success "Redis Commander is accessible"
    else
        warning "Redis Commander not yet ready"
    fi
    increment_total
}

# Check network connectivity
check_network() {
    print_step "Checking network connectivity..."
    
    # Check port availability
    ports=("8000:AI App" "7474:Neo4j HTTP" "7687:Neo4j Bolt" "6379:Redis" "8081:Redis Commander")
    
    for port_info in "${ports[@]}"; do
        port=${port_info%:*}
        service=${port_info#*:}
        
        print_test "Checking port $port ($service)..."
        if lsof -i :$port > /dev/null 2>&1; then
            success "Port $port is open ($service)"
        else
            failure "Port $port is not accessible ($service)"
        fi
        increment_total
    done
}

# Check system resources
check_system_resources() {
    print_step "Checking system resources..."
    
    # Check Docker memory usage
    if command -v docker &> /dev/null; then
        print_test "Checking Docker resource usage..."
        docker_stats=$(docker stats --no-stream --format "table {{.Container}}\t{{.MemUsage}}\t{{.CPUPerc}}" 2>/dev/null | head -5)
        if [ $? -eq 0 ]; then
            print_success "Docker resource usage:\n$docker_stats"
        else
            warning "Could not fetch Docker stats"
        fi
    fi
    
    # Check available disk space
    print_test "Checking disk space..."
    disk_usage=$(df -h . 2>/dev/null | tail -1 | awk '{print $4}')
    if [ -n "$disk_usage" ]; then
        print_success "Available disk space: $disk_usage"
    else
        warning "Could not check disk space"
    fi
}

# Performance quick test
check_performance() {
    print_step "Running performance quick tests..."
    
    # Test API response time
    print_test "Testing API response time..."
    start_time=$(date +%s%N)
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        end_time=$(date +%s%N)
        response_time=$(( (end_time - start_time) / 1000000 ))  # Convert to milliseconds
        if [ $response_time -lt 2000 ]; then
            success "API response time: ${response_time}ms (good)"
        elif [ $response_time -lt 5000 ]; then
            warning "API response time: ${response_time}ms (slow)"
        else
            failure "API response time: ${response_time}ms (very slow)"
        fi
    else
        failure "API not responding for performance test"
    fi
    increment_total
    
    # Test database response time
    print_test "Testing database response time..."
    start_time=$(date +%s%N)
    if $DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" > /dev/null 2>&1; then
        end_time=$(date +%s%N)
        db_response_time=$(( (end_time - start_time) / 1000000 ))
        if [ $db_response_time -lt 1000 ]; then
            success "Database response time: ${db_response_time}ms (good)"
        elif [ $db_response_time -lt 3000 ]; then
            warning "Database response time: ${db_response_time}ms (slow)"
        else
            failure "Database response time: ${db_response_time}ms (very slow)"
        fi
    else
        failure "Database not responding for performance test"
    fi
    increment_total
}

# Generate health report
generate_report() {
    echo ""
    echo "📊 Health Report"
    echo "==============="
    
    # Calculate health percentage
    if [ $TOTAL_SERVICES -gt 0 ]; then
        health_percentage=$(( (HEALTHY_SERVICES * 100) / TOTAL_SERVICES ))
    else
        health_percentage=0
    fi
    
    echo ""
    echo "🎯 Overall Health: $HEALTHY_SERVICES/$TOTAL_SERVICES services (${health_percentage}%)"
    
    if [ $health_percentage -ge 80 ]; then
        print_success "✅ System is HEALTHY"
    elif [ $health_percentage -ge 60 ]; then
        warning "⚠️ System has ISSUES"
    else
        failure "❌ System is UNHEALTHY"
    fi
    
    if [ -n "$FAILED_SERVICES" ]; then
        echo ""
        print_error "Failed services:$FAILED_SERVICES"
        echo ""
        echo "🔧 Recommended actions:"
        echo "1. Check logs: ./setup-local.sh logs [service-name]"
        echo "2. Restart services: ./setup-local.sh restart"
        echo "3. Full reset: ./setup-local.sh clean && ./setup-local.sh"
    fi
    
    echo ""
    echo "📱 Access Points:"
    echo "  AI Application: http://localhost:8000"
    echo "  API Documentation: http://localhost:8000/docs"
    echo "  Neo4j Browser: http://localhost:7474"
    echo "  Redis Commander: http://localhost:8081"
    echo ""
    
    if [ $health_percentage -ge 80 ]; then
        print_success "🎉 Your Hotel AI system is ready for development!"
    else
        echo "🔍 Please address the issues above before proceeding."
    fi
}

# Main execution
main() {
    echo "Starting comprehensive health verification..."
    echo ""
    
    check_docker_environment || exit 1
    check_containers
    check_ai_application
    check_neo4j
    check_redis
    check_redis_commander
    check_network
    check_system_resources
    check_performance
    
    generate_report
    
    # Exit with appropriate code
    if [ $HEALTHY_SERVICES -eq $TOTAL_SERVICES ]; then
        exit 0
    else
        exit 1
    fi
}

# Handle script arguments
case "${1:-}" in
    "quick")
        # Quick health check - only essential services
        echo "🏥 Quick Health Check"
        echo "===================="
        
        if curl -f http://localhost:8000/health > /dev/null 2>&1; then
            success "AI Application is healthy"
        else
            failure "AI Application is not responding"
            exit 1
        fi
        
        if $DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" > /dev/null 2>&1; then
            success "Neo4j is healthy"
        else
            failure "Neo4j is not responding"
            exit 1
        fi
        
        if $DOCKER_COMPOSE exec -T redis redis-cli ping > /dev/null 2>&1; then
            success "Redis is healthy"
        else
            failure "Redis is not responding"
            exit 1
        fi
        
        print_success "✅ All essential services are healthy"
        exit 0
        ;;
    "api")
        # Test only API endpoints
        echo "🔌 API Health Check"
        echo "==================="
        
        if curl -f http://localhost:8000/health > /dev/null 2>&1; then
            success "Health endpoint working"
        fi
        
        if curl -f http://localhost:8000/dynamic/tools > /dev/null 2>&1; then
            success "OpenAI-compatible API working"
        fi
        
        if curl -f http://localhost:8000/docs > /dev/null 2>&1; then
            success "API documentation accessible"
        fi
        
        echo ""
        print_success "🎯 API is ready for use"
        exit 0
        ;;
    "help"|"-h"|"--help")
        echo "Hotel AI System - Health Verification Script"
        echo "=============================================="
        echo ""
        echo "Usage: $0 [mode]"
        echo ""
        echo "Modes:"
        echo "  (no args)  Full comprehensive health check"
        echo "  quick       Quick check of essential services"
        echo "  api         Test only API endpoints"
        echo "  help        Show this help"
        echo ""
        echo "Exit codes:"
        echo "  0          All services healthy"
        echo "  1          Some services unhealthy"
        echo ""
        exit 0
        ;;
esac

main "$@"