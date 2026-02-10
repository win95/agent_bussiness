#!/bin/bash
# Hotel AI PMS Deployment Script
# Production deployment with Docker Compose

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
DOCKER_DIR="./docker"
ENV_FILE="../.env"
COMPOSE_FILE="docker-compose.yml"
DEV_COMPOSE_FILE="docker-compose.dev.yml"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
    
    # Check .env file
    if [ ! -f "$ENV_FILE" ]; then
        log_error "Environment file not found: $ENV_FILE"
        log_warn "Please copy .env.example to .env and configure your settings"
        exit 1
    fi
    
    log_info "Prerequisites check passed ✓"
}

validate_environment() {
    log_info "Validating environment configuration..."
    
    # Load environment variables
    source "$ENV_FILE"
    
    # Check required variables
    required_vars=(
        "NEO4J_PASSWORD"
        "LLM_PROVIDER"
        "API_PORT"
    )
    
    missing_vars=()
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            missing_vars+=("$var")
        fi
    done
    
    if [ ${#missing_vars[@]} -ne 0 ]; then
        log_error "Missing required environment variables: ${missing_vars[*]}"
        exit 1
    fi
    
    # Validate LLM provider
    if [ "$LLM_PROVIDER" = "openai" ] && [ -z "$OPENAI_API_KEY" ]; then
        log_warn "OpenAI provider selected but OPENAI_API_KEY is not set"
    fi
    
    if [ "$LLM_PROVIDER" = "ollama" ] && [ -z "$OLLAMA_BASE_URL" ]; then
        log_warn "Ollama provider selected but OLLAMA_BASE_URL is not set"
    fi
    
    log_info "Environment validation passed ✓"
}

build_images() {
    log_info "Building Docker images..."
    
    # Don't change directory - run from where script is called
    
    # Build development or production images
    if [ "$1" = "dev" ]; then
        docker-compose -f "$DEV_COMPOSE_FILE" build --no-cache
    else
        docker-compose -f "$COMPOSE_FILE" build --no-cache
    fi
    
    if [ $? -eq 0 ]; then
        log_info "Docker images built successfully ✓"
    else
        log_error "Failed to build Docker images"
        exit 1
    fi
    
    cd - > /dev/null
}

start_services() {
    log_info "Starting services..."
    
    cd "$DOCKER_DIR"
    
    # Start development or production services
    if [ "$1" = "dev" ]; then
        docker-compose -f "$DEV_COMPOSE_FILE" up -d
    else
        docker-compose -f "$COMPOSE_FILE" --profile production up -d
    fi
    
    if [ $? -eq 0 ]; then
        log_info "Services started successfully ✓"
    else
        log_error "Failed to start services"
        exit 1
    fi
    
    cd - > /dev/null
}

stop_services() {
    log_info "Stopping services..."
    
    cd "$DOCKER_DIR"
    
    # Stop all services
    docker-compose -f "$COMPOSE_FILE" -f "$DEV_COMPOSE_FILE" down
    
    if [ $? -eq 0 ]; then
        log_info "Services stopped successfully ✓"
    else
        log_error "Failed to stop services"
        exit 1
    fi
    
    cd - > /dev/null
}

show_status() {
    log_info "Showing service status..."
    
    cd "$DOCKER_DIR"
    docker-compose -f "$COMPOSE_FILE" -f "$DEV_COMPOSE_FILE" ps
    cd - > /dev/null
}

show_logs() {
    log_info "Showing service logs..."
    
    cd "$DOCKER_DIR"
    
    if [ -n "$1" ]; then
        docker-compose -f "$COMPOSE_FILE" -f "$DEV_COMPOSE_FILE" logs -f "$1"
    else
        docker-compose -f "$COMPOSE_FILE" -f "$DEV_COMPOSE_FILE" logs -f
    fi
    
    cd - > /dev/null
}

cleanup() {
    log_info "Cleaning up Docker resources..."
    
    cd "$DOCKER_DIR"
    
    # Remove containers
    docker-compose -f "$COMPOSE_FILE" -f "$DEV_COMPOSE_FILE" down -v --remove-orphans
    
    # Remove images
    docker images | grep "ai-pms-app" | awk '{print $3}' | xargs -I {} docker rmi {} || true
    
    # Remove volumes (WARNING: This will delete data!)
    if [ "$1" = "--all" ]; then
        log_warn "This will delete all data volumes. Type 'yes' to continue:"
        read -r confirmation
        if [ "$confirmation" = "yes" ]; then
            docker-compose -f "$COMPOSE_FILE" -f "$DEV_COMPOSE_FILE" down -v
            docker volume prune -f
            log_info "All volumes cleaned up ✓"
        else
            log_info "Cleanup cancelled"
        fi
    fi
    
    cd - > /dev/null
}

health_check() {
    log_info "Performing health check..."
    
    # Check if containers are running
    cd "$DOCKER_DIR"
    running_containers=$(docker-compose -f "$COMPOSE_FILE" -f "$DEV_COMPOSE_FILE" ps -q | wc -l)
    
    if [ "$running_containers" -ge 2 ]; then
        log_info "Core services are running ✓"
        
        # Check API health endpoint
        sleep 10  # Wait for services to start
        if curl -f http://localhost:${API_PORT:-8000}/health &> /dev/null; then
            log_info "API health check passed ✓"
        else
            log_warn "API health check failed"
        fi
    else
        log_warn "Some services may not be running properly"
        show_status
    fi
    
    cd - > /dev/null
}

# Main script logic
case "$1" in
    "dev")
        check_prerequisites
        validate_environment
        build_images dev
        start_services dev
        health_check
        ;;
    "prod"|"production")
        check_prerequisites
        validate_environment
        build_images prod
        start_services prod
        health_check
        ;;
    "stop")
        stop_services
        ;;
    "restart")
        stop_services
        sleep 5
        start_services
        health_check
        ;;
    "status")
        show_status
        ;;
    "logs")
        show_logs "$2"
        ;;
    "cleanup")
        cleanup "$2"
        ;;
    "health")
        health_check
        ;;
    *)
        echo "Hotel AI PMS Deployment Script"
        echo ""
        echo "Usage: $0 {command}"
        echo ""
        echo "Commands:"
        echo "  dev        - Start development environment"
        echo "  prod       - Start production environment"
        echo "  stop       - Stop all services"
        echo "  restart    - Restart all services"
        echo "  status     - Show service status"
        echo "  logs       - Show service logs [service_name]"
        echo "  cleanup    - Clean up Docker resources [--all for volumes]"
        echo "  health     - Perform health check"
        echo ""
        echo "Examples:"
        echo "  $0 dev                    # Start development"
        echo "  $0 prod                   # Start production"
        echo "  $0 logs ai-app            # Show ai-app logs"
        echo "  $0 cleanup --all          # Clean up everything including data"
        exit 1
        ;;
esac