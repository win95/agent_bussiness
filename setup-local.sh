#!/bin/bash

# setup-local.sh - Optimized Hotel AI Local Development Setup
# Fast, efficient setup using optimized docker-compose

set -e

echo "🚀 Setting up AI PMS Local Development Environment"
echo "================================================="

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Print functions
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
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

# Check if docker-compose is available
check_docker_compose() {
    # Prefer docker compose (v2) over docker-compose (v1)
    if docker compose version > /dev/null 2>&1; then
        DOCKER_COMPOSE="docker compose"
    elif command -v docker-compose > /dev/null 2>&1; then
        DOCKER_COMPOSE="docker-compose"
    else
        print_error "Docker Compose is not available. Please install Docker Compose."
        exit 1
    fi
    print_status "Using: $DOCKER_COMPOSE"
}

# Stop existing containers
stop_existing() {
    print_step "Stopping existing containers..."
    $DOCKER_COMPOSE down --remove-orphans --volumes --timeout 30 || true
    print_status "Existing containers stopped"
}

# Build and start optimized services
setup_services() {
    print_step "Building and starting Hotel AI services..."
    
    # Enable BuildKit for better performance
    export DOCKER_BUILDKIT=1
    export COMPOSE_DOCKER_CLI_BUILD=1
    
    # Start core infrastructure first
    print_status "Starting core infrastructure (Neo4j + Redis)..."
    $DOCKER_COMPOSE up -d neo4j redis
    
    # Wait for databases to be ready
    print_status "Waiting for databases to initialize..."
    
    # Wait for Neo4j
    for i in {1..30}; do
        if $DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" >/dev/null 2>&1; then
            print_status "✅ Neo4j is ready"
            break
        fi
        if [ $i -eq 30 ]; then
            print_warning "Neo4j may still be initializing, continuing anyway..."
        fi
        sleep 2
    done
    
    # Wait for Redis
    for i in {1..15}; do
        if $DOCKER_COMPOSE exec -T redis redis-cli ping >/dev/null 2>&1; then
            print_status "✅ Redis is ready"
            break
        fi
        if [ $i -eq 15 ]; then
            print_warning "Redis may still be initializing"
        fi
        sleep 2
    done
    
    # Start AI application with optimized build
    print_status "Building and starting AI application..."
    $DOCKER_COMPOSE up --build -d ai-app
    
    # Wait for AI application
    print_status "Waiting for AI application to initialize..."
    for i in {1..30}; do
        if curl -f http://localhost:8000/health >/dev/null 2>&1; then
            print_status "✅ AI application is ready"
            break
        fi
        if [ $i -eq 30 ]; then
            print_warning "AI application may still be starting"
        fi
        sleep 3
    done
}

# Setup local environment
setup_local_env() {
    print_step "Setting up local development environment..."
    
    # Create local directories
    mkdir -p logs uploads
    
    # Create development environment file if it doesn't exist
    if [ ! -f ".env.development" ]; then
        print_status "Creating development environment file..."
        cat > .env.development << EOF
# Development Environment Configuration
DEBUG=true
LOG_LEVEL=DEBUG
APP_ENV=development

# Fast Reload Settings
UVICORN_RELOAD=true
UVICORN_RELOAD_DIRS=/app/ai-pms-app,/app/frontend

# Development Database (using Docker containers)
NEO4J_URI=bolt://localhost:7687
REDIS_URL=redis://localhost:6379/0

# LLM Configuration (local Ollama)
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=qwen2.5:7b-instruct
OLLAMA_TEMPERATURE=0.1
EOF
        print_status "✅ Created .env.development"
    fi
}

# Verify setup
verify_setup() {
    print_step "Verifying setup..."
    
    echo ""
    echo "🔍 Service Status:"
    $DOCKER_COMPOSE ps
    
    echo ""
    echo "🏥 Health Checks:"
    
    # Test Neo4j
    if $DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" >/dev/null 2>&1; then
        print_status "✅ Neo4j is healthy"
    else
        print_warning "⚠️ Neo4j not yet ready"
    fi
    
    # Test Redis
    if $DOCKER_COMPOSE exec -T redis redis-cli ping >/dev/null 2>&1; then
        print_status "✅ Redis is healthy"
    else
        print_warning "⚠️ Redis not yet ready"
    fi
    
    # Test AI Application
    if curl -f http://localhost:8000/health >/dev/null 2>&1; then
        print_status "✅ AI Application is healthy"
    else
        print_warning "⚠️ AI Application not yet ready"
    fi
}

# Show access information
show_access_info() {
    echo ""
    echo "🎉 Hotel AI Development Setup Complete!"
    echo "======================================"
    echo ""
    echo "📱 Access Points:"
    echo "  🌐 AI Application API: http://localhost:8000"
    echo "  📚 API Documentation: http://localhost:8000/docs"
    echo "  🧠 Neo4j Browser: http://localhost:7474"
    echo "  🗄️ Redis Commander: http://localhost:8081 (with --profile tools)"
    echo ""
    echo "🔑 Default Credentials:"
    echo "  Neo4j Username: neo4j"
    echo "  Neo4j Password: hotel_ai_password_2024"
    echo ""
    echo "🧪 Quick Development Commands:"
    echo "  # View logs"
    echo "  $DOCKER_COMPOSE logs -f ai-app"
    echo ""
    echo "  # Restart services"
    echo "  $DOCKER_COMPOSE restart ai-app"
    echo ""
    echo "  # Rebuild with cache"
    echo "  $DOCKER_COMPOSE build --no-cache ai-app"
    echo ""
    echo "  # Add development tools"
    echo "  $DOCKER_COMPOSE --profile tools up -d"
    echo ""
    echo "  # Stop all services"
    echo "  $DOCKER_COMPOSE down"
    echo ""
    echo "🚀 API Testing:"
    echo "  # Health check"
    echo "  curl http://localhost:8000/health"
    echo ""
    echo "  # Test OpenAI-compatible endpoint"
    echo "  curl -X POST 'http://localhost:8000/dynamic/invoke' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"messages\":[{\"role\":\"user\",\"content\":\"Hello\"}]}'"
    echo ""
}

# Main execution
main() {
    check_docker
    check_docker_compose
    stop_existing
    setup_local_env
    setup_services
    verify_setup
    show_access_info
    
    echo ""
    print_status "🎯 Hotel AI Development Environment is ready!"
    print_status "📝 Open http://localhost:8000/docs to access API documentation"
}

# Handle script arguments
case "${1:-}" in
    "stop")
        print_step "Stopping all services..."
        $DOCKER_COMPOSE down
        print_status "All services stopped"
        exit 0
        ;;
    "logs")
        $DOCKER_COMPOSE logs -f "${2:-ai-app}"
        exit 0
        ;;
    "status")
        $DOCKER_COMPOSE ps
        exit 0
        ;;
    "clean")
        print_step "Cleaning up all containers and volumes..."
        $DOCKER_COMPOSE down -v --remove-orphans --timeout 30
        docker system prune -f
        docker volume prune -f
        print_status "Cleanup complete"
        exit 0
        ;;
    "rebuild")
        print_step "Rebuilding AI application..."
        $DOCKER_COMPOSE build --no-cache ai-app
        $DOCKER_COMPOSE up -d ai-app
        print_status "Rebuild complete"
        exit 0
        ;;
    "tools")
        print_step "Starting development tools..."
        $DOCKER_COMPOSE --profile tools up -d
        print_status "Development tools started"
        show_access_info
        exit 0
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  (no args)  Set up development environment"
        echo "  stop       Stop all services"
        echo "  logs [svc] Show logs (default: ai-app)"
        echo "  status     Show service status"
        echo "  clean      Clean up everything"
        echo "  rebuild    Rebuild AI application"
        echo "  tools      Start development tools"
        echo "  help       Show this help"
        echo ""
        echo "Examples:"
        echo "  $0              # Start development environment"
        echo "  $0 logs         # Show AI app logs"
        echo "  $0 logs redis   # Show Redis logs"
        echo "  $0 tools        # Start Redis Commander and Hop"
        exit 0
        ;;
esac

main "$@"