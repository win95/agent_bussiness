#!/bin/bash

# Hotel AI System Deployment Script
# Complete deployment with OpenAI-compatible API endpoints

set -e

echo "🚀 Hotel AI System - Complete Deployment"
echo "========================================"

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
    docker-compose down --remove-orphans || true
    docker stop ai-pms-neo4j-local ai-pms-app || true
    docker rm ai-pms-neo4j-local ai-pms-app || true
    print_status "Existing containers stopped"
}

# Build and start services
deploy_services() {
    print_step "Building and starting Hotel AI services..."
    
    # Start infrastructure services first
    print_status "Starting infrastructure (Neo4j + Redis)..."
    docker-compose up -d neo4j redis redis-queue redis-cache redis-socketio
    
    # Wait for Neo4j to be ready
    print_status "Waiting for Neo4j to initialize..."
    for i in {1..30}; do
        if docker-compose exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" >/dev/null 2>&1; then
            print_status "Neo4j is healthy and ready"
            break
        fi
        if [ $i -eq 30 ]; then
            print_warning "Neo4j may still be initializing, continuing anyway..."
        fi
        sleep 10
    done
    
    # Check Redis services
    print_status "Checking Redis services..."
    redis_services=("redis" "redis-queue" "redis-cache" "redis-socketio")
    for redis_service in "${redis_services[@]}"; do
        for i in {1..10}; do
            if docker-compose exec -T $redis_service redis-cli ping >/dev/null 2>&1; then
                print_status "$redis_service is ready"
                break
            fi
            if [ $i -eq 10 ]; then
                print_warning "$redis_service may still be initializing"
            fi
            sleep 2
        done
    done
    
    # Start AI application
    print_status "Starting AI application..."
    docker-compose up --build -d ai-app
    
    # Wait for AI application
    print_status "Waiting for AI application to initialize..."
    for i in {1..20}; do
        if curl -f http://localhost:8000/docs >/dev/null 2>&1; then
            print_status "AI application is ready"
            break
        fi
        if [ $i -eq 20 ]; then
            print_warning "AI application may still be starting"
        fi
        sleep 5
    done
    
    # Start optional services
    print_status "Starting Hop workflow GUI..."
    docker-compose up -d hop
    
    print_status "All Hotel AI services started"
}

# Verify deployment
verify_deployment() {
    print_step "Verifying Hotel AI deployment..."
    
    echo "Checking service status..."
    docker-compose ps
    
    echo ""
    echo "Testing connectivity..."
    
    # Test AI application API
    if curl -f http://localhost:8000/docs >/dev/null 2>&1; then
        print_status "✅ AI Application API is responding"
    else
        print_warning "⚠️ AI Application API not yet ready (may still be starting)"
    fi
    
    # Test OpenAI-compatible endpoint
    if curl -f http://localhost:8000/dynamic/tools >/dev/null 2>&1; then
        print_status "✅ OpenAI-compatible API is working"
    else
        print_warning "⚠️ OpenAI-compatible API not yet ready"
    fi
    
    # Test Redis
    if docker-compose exec -T redis redis-cli ping >/dev/null 2>&1; then
        print_status "✅ Redis is responding"
    else
        print_warning "⚠️ Redis not yet ready"
    fi
    
    # Test Neo4j
    if docker-compose exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" >/dev/null 2>&1; then
        print_status "✅ Neo4j is responding"
    else
        print_warning "⚠️ Neo4j not yet ready (may still be initializing)"
    fi
}

# Show access information
show_access_info() {
    echo ""
    echo "🎉 Hotel AI Deployment Complete!"
    echo "================================="
    echo ""
    echo "📱 Access Points:"
    echo "  🤖 AI Application API: http://localhost:8000"
    echo "  📚 API Documentation: http://localhost:8000/docs"
    echo "  🔧 OpenAI-Compatible API: http://localhost:8000/dynamic/invoke"
    echo "  🛠️ Available Tools: http://localhost:8000/dynamic/tools"
    echo "  🗄️ Neo4j Browser: http://localhost:7474"
    echo "  🔄 Hop Workflow GUI: http://localhost:8080"
    echo ""
    echo "🔑 Default Credentials:"
    echo "  Neo4j Username: neo4j"
    echo "  Neo4j Password: hotel_ai_password_2024"
    echo ""
    echo "🧪 Hotel AI API Testing:"
    echo "  # Simple OpenAI-compatible request"
    echo "  curl -X POST 'http://localhost:8000/dynamic/invoke' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"messages\":[{\"role\":\"user\",\"content\":\"Hello\"}]}'"
    echo ""
    echo "  # Test function calling"
    echo "  curl -X POST 'http://localhost:8000/dynamic/invoke' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"messages\":[{\"role\":\"user\",\"content\":\"Book a room\"}], \"tools\":[{\"type\":\"function\",\"function\":{\"name\":\"create_reservation\"}}]}'"
    echo ""
    echo "  # Get available hotel tools"
    echo "  curl -X GET 'http://localhost:8000/dynamic/tools'"
    echo ""
    echo "  # Test thread persistence"
    echo "  curl -X POST 'http://localhost:8000/dynamic/invoke' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"messages\":[{\"role\":\"user\",\"content\":\"Continue booking\"}], \"thread_id\":\"test-123\"}'"
    echo ""
    echo "🔧 Monitoring:"
    echo "  # View logs"
    echo "  docker-compose logs -f [ai-app|neo4j|redis]"
    echo ""
    echo "  # Check service health"
    echo "  docker-compose ps"
    echo ""
    echo "🛑 To stop services:"
    echo "  docker-compose down"
    echo ""
}

# Main execution
main() {
    check_docker
    stop_existing
    deploy_services
    
    echo ""
    print_step "Waiting for services to fully initialize..."
    sleep 30
    
    verify_deployment
    show_access_info
    
    echo ""
    print_status "🎯 Hotel AI System is ready!"
    print_status "📝 Open http://localhost:8000/docs to access API documentation"
}

# Handle script arguments
case "${1:-}" in
    "stop")
        print_step "Stopping all services..."
        docker-compose down
        print_status "All services stopped"
        exit 0
        ;;
    "logs")
        docker-compose logs -f
        exit 0
        ;;
    "status")
        docker-compose ps
        exit 0
        ;;
    "clean")
        print_step "Cleaning up all containers and volumes..."
        docker-compose down -v --remove-orphans
        docker system prune -f
        print_status "Cleanup complete"
        exit 0
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  (no args)  Deploy the Hotel AI system"
        echo "  stop       Stop all services"
        echo "  logs       Show logs"
        echo "  status     Show service status"
        echo "  clean      Clean up everything"
        echo "  help       Show this help"
        exit 0
        ;;
esac

main "$@"
