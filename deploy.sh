#!/bin/bash

# LLM Testing System Deployment Script
# Simplified deployment with essential services only

set -e

echo "🚀 LLM Testing System - Simplified Deployment"
echo "============================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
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

# Check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
    print_status "Docker is running"
}

# Stop existing containers
stop_existing() {
    print_step "Stopping existing containers..."
    docker-compose -f docker-compose-simple.yml down --remove-orphans || true
    docker stop ai-pms-neo4j ai-pms-redis ai-pms-backend ai-pms-dashboard ai-pms-status || true
    docker rm ai-pms-neo4j ai-pms-redis ai-pms-backend ai-pms-dashboard ai-pms-status || true
    print_status "Existing containers stopped"
}

# Clean up Neo4j data to fix plugin issues
cleanup_neo4j() {
    print_step "Cleaning up Neo4j data to fix plugin issues..."
    docker volume rm ai-pms-neo4j_data || true
    print_status "Neo4j data cleaned"
}

# Build and start services
deploy_services() {
    print_step "Building and starting essential services..."
    
    # Start with databases first
    print_status "Starting databases..."
    docker-compose -f docker-compose-simple.yml up -d neo4j redis
    
    # Wait for databases to be ready
    print_status "Waiting for databases to initialize..."
    sleep 30
    
    # Check database health
    print_status "Checking database health..."
    for i in {1..10}; do
        if docker-compose -f docker-compose-simple.yml ps neo4j | grep -q "Up (healthy)"; then
            print_status "Neo4j is healthy"
            break
        fi
        if [ $i -eq 10 ]; then
            print_warning "Neo4j may still be initializing, continuing anyway..."
        fi
        sleep 5
    done
    
    # Start backend
    print_status "Starting backend..."
    docker-compose -f docker-compose-simple.yml up -d backend
    
    # Wait for backend
    sleep 15
    
    # Start frontend
    print_status "Starting frontend dashboard..."
    docker-compose -f docker-compose-simple.yml up -d dashboard
    
    # Start status page
    print_status "Starting status page..."
    docker-compose -f docker-compose-simple.yml up -d status
    
    print_status "All services started"
}

# Verify deployment
verify_deployment() {
    print_step "Verifying deployment..."
    
    echo "Checking service status..."
    docker-compose -f docker-compose-simple.yml ps
    
    echo ""
    echo "Testing connectivity..."
    
    # Test backend
    if curl -s http://localhost:8000/health > /dev/null; then
        print_status "✅ Backend API is responding"
    else
        print_warning "⚠️ Backend API not yet ready (may still be starting)"
    fi
    
    # Test frontend
    if curl -s http://localhost:3000 > /dev/null; then
        print_status "✅ Frontend dashboard is responding"
    else
        print_warning "⚠️ Frontend dashboard not yet ready (may still be building)"
    fi
    
    # Test Redis
    if docker exec ai-pms-redis redis-cli ping > /dev/null 2>&1; then
        print_status "✅ Redis is responding"
    else
        print_warning "⚠️ Redis not yet ready"
    fi
    
    # Test Neo4j
    if docker exec ai-pms-neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" > /dev/null 2>&1; then
        print_status "✅ Neo4j is responding"
    else
        print_warning "⚠️ Neo4j not yet ready (may still be initializing)"
    fi
}

# Show access information
show_access_info() {
    echo ""
    echo "🎉 Deployment Complete!"
    echo "======================"
    echo ""
    echo "📱 Access Points:"
    echo "  🌐 Frontend Dashboard: http://localhost:3000"
    echo "  🔌 Backend API: http://localhost:8000"
    echo "  📚 API Documentation: http://localhost:8000/docs"
    echo "  📊 Status Page: http://localhost:8090"
    echo "  🗄️ Neo4j Browser: http://localhost:7474"
    echo ""
    echo "🔑 Default Credentials:"
    echo "  Neo4j Username: neo4j"
    echo "  Neo4j Password: hotel_ai_password_2024"
    echo ""
    echo "🧪 Testing Commands:"
    echo "  # Start a basic test"
    echo "  curl -X POST http://localhost:8000/api/test/start \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"test_type\": \"basic\", \"duration\": 300}'"
    echo ""
    echo "  # Check system status"
    echo "  curl http://localhost:8000/api/status"
    echo ""
    echo "  # Test LLM integration"
    echo "  curl -X POST http://localhost:8000/api/llm/test"
    echo ""
    echo "🔧 Monitoring:"
    echo "  # View logs"
    echo "  docker-compose -f docker-compose-simple.yml logs -f"
    echo ""
    echo "  # Check service health"
    echo "  docker-compose -f docker-compose-simple.yml ps"
    echo ""
    echo "🛑 To stop services:"
    echo "  docker-compose -f docker-compose-simple.yml down"
    echo ""
}

# Main execution
main() {
    check_docker
    stop_existing
    cleanup_neo4j
    deploy_services
    
    echo ""
    print_step "Waiting for services to fully initialize..."
    sleep 30
    
    verify_deployment
    show_access_info
    
    echo ""
    print_status "🎯 System is ready for LLM testing!"
    print_status "📝 Open http://localhost:3000 to access the dashboard"
}

# Handle script arguments
case "${1:-}" in
    "stop")
        print_step "Stopping all services..."
        docker-compose -f docker-compose-simple.yml down
        print_status "All services stopped"
        exit 0
        ;;
    "logs")
        docker-compose -f docker-compose-simple.yml logs -f
        exit 0
        ;;
    "status")
        docker-compose -f docker-compose-simple.yml ps
        exit 0
        ;;
    "clean")
        print_step "Cleaning up all containers and volumes..."
        docker-compose -f docker-compose-simple.yml down -v --remove-orphans
        docker system prune -f
        print_status "Cleanup complete"
        exit 0
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  (no args)  Deploy the system"
        echo "  stop       Stop all services"
        echo "  logs       Show logs"
        echo "  status     Show service status"
        echo "  clean      Clean up everything"
        echo "  help       Show this help"
        exit 0
        ;;
esac

main "$@"
