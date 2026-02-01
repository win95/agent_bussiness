#!/bin/bash

# docker-dev.sh - Quick Development Commands for Hotel AI
# Fast development workflow commands

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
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

print_command() {
    echo -e "${BLUE}[CMD]${NC} $1"
}

# Determine docker-compose command
DOCKER_COMPOSE="docker-compose"
if ! command -v docker-compose > /dev/null 2>&1; then
    if docker compose version > /dev/null 2>&1; then
        DOCKER_COMPOSE="docker compose"
    else
        print_error "Docker Compose not available"
        exit 1
    fi
fi

# Quick startup
quick_start() {
    print_status "🚀 Quick starting Hotel AI services..."
    export DOCKER_BUILDKIT=1
    $DOCKER_COMPOSE up -d --build
    sleep 15
    
    print_status "✅ Services started. Access points:"
    echo "  API: http://localhost:8000"
    echo "  Docs: http://localhost:8000/docs"
    echo "  Neo4j: http://localhost:7474"
}

# Fast restart with rebuild
restart_app() {
    print_status "🔄 Restarting AI application with rebuild..."
    $DOCKER_COMPOSE stop ai-app
    $DOCKER_COMPOSE build --no-cache ai-app
    $DOCKER_COMPOSE up -d ai-app
    print_status "✅ AI application restarted"
}

# Show logs with filtering
show_logs() {
    local service="${1:-ai-app}"
    print_status "📋 Showing logs for $service..."
    $DOCKER_COMPOSE logs -f --tail=100 "$service"
}

# Open development shells
shell() {
    local service="${1:-ai-app}"
    print_status "🐚 Opening shell in $service..."
    $DOCKER_COMPOSE exec "$service" /bin/bash
}

# Database management
db_reset() {
    print_warning "⚠️ This will reset all database data!"
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "🗑️ Resetting databases..."
        $DOCKER_COMPOSE down
        docker volume rm ai_pms_neo4j_data ai_pms_redis_data 2>/dev/null || true
        $DOCKER_COMPOSE up -d neo4j redis
        print_status "✅ Databases reset"
    fi
}

# Performance monitoring
monitor() {
    print_status "📊 System Performance:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}" \
        ai-pms-app ai-pms-neo4j ai-pms-redis 2>/dev/null || {
        print_warning "Some containers not running"
    }
    
    echo ""
    print_status "📈 Container Status:"
    $DOCKER_COMPOSE ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"
}

# Development tools
dev_tools() {
    print_status "🛠️ Starting development tools..."
    $DOCKER_COMPOSE --profile tools up -d
    print_status "✅ Tools started. Access:"
    echo "  Redis Commander: http://localhost:8081 (admin/admin123)"
    echo "  Hop GUI: http://localhost:8080"
}

# Frontend development
frontend_dev() {
    print_status "⚛️ Starting frontend development server..."
    $DOCKER_COMPOSE --profile frontend-dev up -d frontend
    print_status "✅ Frontend dev server: http://localhost:3000"
}

# Health check
health() {
    print_status "🏥 Health Check Results:"
    
    # AI App
    if curl -s http://localhost:8000/health >/dev/null 2>&1; then
        print_status "✅ AI Application: Healthy"
    else
        print_warning "⚠️ AI Application: Not responding"
    fi
    
    # Neo4j
    if $DOCKER_COMPOSE exec -T neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1" >/dev/null 2>&1; then
        print_status "✅ Neo4j: Healthy"
    else
        print_warning "⚠️ Neo4j: Not responding"
    fi
    
    # Redis
    if $DOCKER_COMPOSE exec -T redis redis-cli ping >/dev/null 2>&1; then
        print_status "✅ Redis: Healthy"
    else
        print_warning "⚠️ Redis: Not responding"
    fi
}

# API testing
test_api() {
    print_status "🧪 Testing API endpoints..."
    
    echo "Testing health endpoint..."
    curl -s http://localhost:8000/health | jq '.' 2>/dev/null || curl -s http://localhost:8000/health
    
    echo ""
    echo "Testing OpenAI-compatible endpoint..."
    curl -s -X POST 'http://localhost:8000/dynamic/invoke' \
        -H 'Content-Type: application/json' \
        -d '{"messages":[{"role":"user","content":"Hello, test"}]}' | jq '.' 2>/dev/null || \
        curl -s -X POST 'http://localhost:8000/dynamic/invoke' \
        -H 'Content-Type: application/json' \
        -d '{"messages":[{"role":"user","content":"Hello, test"}]}'
}

# Cleanup
cleanup() {
    print_status "🧹 Cleaning up..."
    $DOCKER_COMPOSE down --remove-orphans
    docker system prune -f
    docker volume prune -f
    print_status "✅ Cleanup complete"
}

# Help
show_help() {
    echo "Hotel AI Docker Development Helper"
    echo "=================================="
    echo ""
    echo "Usage: $0 [command]"
    echo ""
    echo "Quick Commands:"
    echo "  start       Quick start all services"
    echo "  restart     Rebuild and restart AI app"
    echo "  logs [svc]  Show logs (default: ai-app)"
    echo "  shell [svc] Open shell in container"
    echo "  health      Check all services health"
    echo ""
    echo "Development:"
    echo "  tools       Start dev tools (Redis GUI, Hop)"
    echo "  frontend    Start frontend dev server"
    echo "  monitor     Show system performance"
    echo ""
    echo "Management:"
    echo "  status      Show container status"
    echo "  db-reset    Reset all databases"
    echo "  test        Test API endpoints"
    echo "  cleanup     Clean up everything"
    echo ""
    echo "Examples:"
    echo "  $0 start           # Start all services"
    echo "  $0 logs            # Show AI app logs"
    echo "  $0 logs redis      # Show Redis logs"
    echo "  $0 shell ai-app    # Open shell in AI app"
    echo "  $0 tools           # Start development tools"
}

# Main command router
case "${1:-}" in
    "start"|"up")
        quick_start
        ;;
    "restart"|"rebuild")
        restart_app
        ;;
    "logs"|"log")
        show_logs "$2"
        ;;
    "shell"|"sh"|"bash")
        shell "$2"
        ;;
    "status"|"ps")
        $DOCKER_COMPOSE ps
        ;;
    "health"|"check")
        health
        ;;
    "tools"|"dev-tools")
        dev_tools
        ;;
    "frontend"|"fe")
        frontend_dev
        ;;
    "monitor"|"stats")
        monitor
        ;;
    "db-reset"|"reset")
        db_reset
        ;;
    "test"|"api-test")
        test_api
        ;;
    "cleanup"|"clean")
        cleanup
        ;;
    "help"|"-h"|"--help"|"")
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        show_help
        exit 1
        ;;
esac