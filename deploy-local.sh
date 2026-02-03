#!/bin/bash

# Hotel AI System - Local Deployment Script
# Deploys all services locally using Docker Compose with .env configuration

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions for output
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

# Check if .env file exists
check_env_file() {
    if [[ ! -f ".env" ]]; then
        print_error ".env file not found! Please create .env file based on .env.example"
        exit 1
    fi
    print_status "✅ .env file found"
}

# Check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
    print_status "✅ Docker is running"
}

# Load environment variables from .env
load_env_vars() {
    print_step "Loading environment variables from .env..."
    set -a
    source .env
    set +a
    print_status "✅ Environment variables loaded"
}

# Stop existing containers
stop_existing() {
    print_step "Stopping existing containers..."
    docker-compose down --remove-orphans || true
    print_status "✅ Existing containers stopped"
}

# Build and deploy services
deploy_services() {
    print_step "Building and deploying Hotel AI services..."
    
    # Use environment variables from .env for deployment
    export NEO4J_URI=${NEO4J_URI:-bolt://localhost:7687}
    export NEO4J_USERNAME=${NEO4J_USERNAME:-neo4j}
    export NEO4J_PASSWORD=${NEO4J_PASSWORD:-your_strong_password}
    export REDIS_URL=${REDIS_URL:-redis://localhost:6379/0}
    export API_HOST=${API_HOST:-0.0.0.0}
    export API_PORT=${API_PORT:-8000}
    export OLLAMA_BASE_URL=${OLLAMA_BASE_URL:-http://localhost:11434}
    export LLM_MODEL=${LLM_MODEL:-qwen3:30b-instruct}
    export DEBUG=${DEBUG:-true}
    export LOG_LEVEL=${LOG_LEVEL:-INFO}
    
    # Build and start all services
    docker-compose up --build -d
    
    print_status "✅ Services deployment started"
}

# Wait for services to be healthy
wait_for_services() {
    print_step "Waiting for services to be healthy..."
    
    # Wait for databases (up to 60 seconds)
    print_status "Waiting for Neo4j to be ready..."
    for i in {1..30}; do
        if docker-compose exec -T neo4j cypher-shell -u neo4j -p "${NEO4J_PASSWORD:-hotel_ai_password_2024}" "RETURN 1" >/dev/null 2>&1; then
            print_status "✅ Neo4j is healthy"
            break
        fi
        if [ $i -eq 30 ]; then
            print_warning "Neo4j may still be initializing"
        fi
        sleep 2
    done
    
    print_status "Waiting for Redis to be ready..."
    for i in {1..10}; do
        if docker-compose exec -T redis redis-cli ping >/dev/null 2>&1; then
            print_status "✅ Redis is healthy"
            break
        fi
        if [ $i -eq 10 ]; then
            print_warning "Redis may still be initializing"
        fi
        sleep 2
    done
    
    # Wait for backend API (up to 30 seconds)
    print_status "Waiting for backend API to be ready..."
    for i in {1..15}; do
        if curl -f http://localhost:${API_PORT:-8000}/health >/dev/null 2>&1; then
            print_status "✅ Backend API is healthy"
            break
        fi
        if [ $i -eq 15 ]; then
            print_warning "Backend API may still be starting"
        fi
        sleep 2
    done
}

# Verify deployment
verify_deployment() {
    print_step "Verifying deployment..."
    
    echo ""
    echo "Service Status:"
    docker-compose ps
    
    echo ""
    echo "Testing connectivity..."
    
    # Test Backend API
    if curl -f http://localhost:${API_PORT:-8000}/docs >/dev/null 2>&1; then
        print_status "✅ Backend API is responding"
    else
        print_warning "⚠️ Backend API not yet ready"
    fi
    
    # Test OpenAI-compatible endpoint
    if curl -f http://localhost:${API_PORT:-8000}/dynamic/tools >/dev/null 2>&1; then
        print_status "✅ OpenAI-compatible API is working"
    else
        print_warning "⚠️ OpenAI-compatible API not yet ready"
    fi
    
    # Test Databases
    if docker-compose exec -T redis redis-cli ping >/dev/null 2>&1; then
        print_status "✅ Redis is responding"
    else
        print_warning "⚠️ Redis not responding"
    fi
    
    if docker-compose exec -T neo4j cypher-shell -u neo4j -p "${NEO4J_PASSWORD:-hotel_ai_password_2024}" "RETURN 1" >/dev/null 2>&1; then
        print_status "✅ Neo4j is responding"
    else
        print_warning "⚠️ Neo4j not responding"
    fi
}

# Show access information
show_access_info() {
    echo ""
    echo "🎉 Hotel AI Local Deployment Complete!"
    echo "====================================="
    echo ""
    echo "📱 Access Points:"
    echo "  🤖 Backend API: http://localhost:${API_PORT:-8000}"
    echo "  📚 API Documentation: http://localhost:${API_PORT:-8000}/docs"
    echo "  🔧 OpenAI-Compatible API: http://localhost:${API_PORT:-8000}/dynamic/invoke"
    echo "  🛠️ Available Tools: http://localhost:${API_PORT:-8000}/dynamic/tools"
    echo "  🗄️ Neo4j Browser: http://localhost:7474"
    echo ""
    echo "🔑 Database Credentials:"
    echo "  Neo4j Username: ${NEO4J_USERNAME:-neo4j}"
    echo "  Neo4j Password: ${NEO4J_PASSWORD:-your_strong_password}"
    echo ""
    echo "🧪 API Testing Examples:"
    echo "  # Simple OpenAI-compatible request"
    echo "  curl -X POST 'http://localhost:${API_PORT:-8000}/dynamic/invoke' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"messages\":[{\"role\":\"user\",\"content\":\"Hello\"}]}'"
    echo ""
    echo "  # Test function calling"
    echo "  curl -X POST 'http://localhost:${API_PORT:-8000}/dynamic/invoke' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"messages\":[{\"role\":\"user\",\"content\":\"Book a room\"}], \"tools\":[{\"type\":\"function\",\"function\":{\"name\":\"create_reservation\"}}]}'"
    echo ""
    echo "  # Get available hotel tools"
    echo "  curl -X GET 'http://localhost:${API_PORT:-8000}/dynamic/tools'"
    echo ""
    echo "🔧 Management Commands:"
    echo "  # View logs"
    echo "  docker-compose logs -f [ai-app|neo4j|redis]"
    echo ""
    echo "  # Check service status"
    echo "  docker-compose ps"
    echo ""
    echo "  # Restart specific service"
    echo "  docker-compose restart [service-name]"
    echo ""
    echo "🛑 To stop all services:"
    echo "  docker-compose down"
    echo ""
}

# Main execution
main() {
    echo "🚀 Hotel AI System - Local Deployment"
    echo "====================================="
    
    check_env_file
    check_docker
    load_env_vars
    stop_existing
    deploy_services
    wait_for_services
    verify_deployment
    show_access_info
    
    echo ""
    print_status "🎯 Hotel AI System is ready locally!"
    print_status "📝 Configuration loaded from .env file"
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
    "restart")
        print_step "Restarting services..."
        docker-compose restart
        print_status "Services restarted"
        exit 0
        ;;
    "clean")
        print_step "Cleaning up all containers and volumes..."
        docker-compose down -v --remove-orphans
        docker system prune -f
        print_status "Cleanup complete"
        exit 0
        ;;
    "build")
        print_step "Building images without starting services..."
        docker-compose build --no-cache
        print_status "Build complete"
        exit 0
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  (no args)  Deploy the Hotel AI system locally using .env"
        echo "  stop       Stop all services"
        echo "  logs       Show logs"
        echo "  status     Show service status"
        echo "  restart    Restart services"
        echo "  clean      Clean up everything"
        echo "  build      Build images only"
        echo "  help       Show this help"
        exit 0
        ;;
esac

main "$@"