#!/bin/bash

# Hotel AI Services Management Script
# Manage independent backend, database, and frontend services

set -e

COMPOSE_FILE="docker-compose.independent.yml"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

show_help() {
    echo ""
    echo "🏨 Hotel AI Services Management"
    echo ""
    echo "Usage: $0 [command] [options]"
    echo ""
    echo "Commands:"
    echo "  start [service]    Start all services or specific service"
    echo "  stop [service]     Stop all services or specific service"
    echo "  restart [service]  Restart all services or specific service"
    echo "  status             Show service status"
    echo "  logs [service]     Show logs for all services or specific service"
    echo "  health             Show health check status"
    echo "  clean              Remove all containers and volumes"
    echo "  rebuild [service]  Rebuild service image"
    echo "  scale <num>        Scale backend to N instances"
    echo "  dev                Start development mode with hot reload"
    echo "  prod               Start production mode"
    echo ""
    echo "Services:"
    echo "  redis              Redis database"
    echo "  neo4j              Neo4j graph database"
    echo "  backend            FastAPI backend"
    echo "  frontend           React frontend"
    echo ""
    echo "Examples:"
    echo "  $0 start           # Start all services"
    echo "  $0 start backend   # Start only backend"
    echo "  $0 logs backend    # Show backend logs"
    echo "  $0 scale 3         # Scale backend to 3 instances"
    echo "  $0 dev             # Start development mode"
    echo ""
}

start_services() {
    local service=$1
    if [ -z "$service" ]; then
        echo -e "${BLUE}🚀 Starting all services...${NC}"
        docker compose -f $COMPOSE_FILE up -d
    else
        echo -e "${BLUE}🚀 Starting $service...${NC}"
        docker compose -f $COMPOSE_FILE up -d "$service"
    fi
}

stop_services() {
    local service=$1
    if [ -z "$service" ]; then
        echo -e "${YELLOW}🛑 Stopping all services...${NC}"
        docker compose -f $COMPOSE_FILE down
    else
        echo -e "${YELLOW}🛑 Stopping $service...${NC}"
        docker compose -f $COMPOSE_FILE stop "$service"
    fi
}

restart_services() {
    local service=$1
    if [ -z "$service" ]; then
        echo -e "${BLUE}🔄 Restarting all services...${NC}"
        docker compose -f $COMPOSE_FILE restart
    else
        echo -e "${BLUE}🔄 Restarting $service...${NC}"
        docker compose -f $COMPOSE_FILE restart "$service"
    fi
}

show_status() {
    echo -e "${GREEN}📊 Service Status:${NC}"
    docker compose -f $COMPOSE_FILE ps
    echo ""
    echo -e "${GREEN}🌐 Service URLs:${NC}"
    echo "   Backend API:    http://localhost:8000"
    echo "   API Docs:       http://localhost:8000/docs"
    echo "   Frontend:       http://localhost:3000"
    echo "   Neo4j Browser:  http://localhost:7474"
}

show_logs() {
    local service=$1
    if [ -z "$service" ]; then
        docker compose -f $COMPOSE_FILE logs -f
    else
        docker compose -f $COMPOSE_FILE logs -f "$service"
    fi
}

show_health() {
    echo -e "${GREEN}🏥 Health Check:${NC}"
    echo ""
    
    # Check Redis
    if curl -f http://localhost:6379 > /dev/null 2>&1; then
        echo -e "Redis:          ${GREEN}✅ Healthy${NC}"
    else
        echo -e "Redis:          ${RED}❌ Unhealthy${NC}"
    fi
    
    # Check Neo4j
    if curl -f http://localhost:7474 > /dev/null 2>&1; then
        echo -e "Neo4j:          ${GREEN}✅ Healthy${NC}"
    else
        echo -e "Neo4j:          ${RED}❌ Unhealthy${NC}"
    fi
    
    # Check Backend
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "Backend API:    ${GREEN}✅ Healthy${NC}"
    else
        echo -e "Backend API:    ${RED}❌ Unhealthy${NC}"
    fi
    
    # Check Frontend
    if curl -f http://localhost:3000 > /dev/null 2>&1; then
        echo -e "Frontend:       ${GREEN}✅ Healthy${NC}"
    else
        echo -e "Frontend:       ${RED}❌ Unhealthy${NC}"
    fi
}

clean_all() {
    echo -e "${RED}🧹 Cleaning up...${NC}"
    docker compose -f $COMPOSE_FILE down -v --remove-orphans
    docker system prune -f
    echo -e "${GREEN}✅ Cleanup complete${NC}"
}

rebuild_service() {
    local service=$1
    if [ -z "$service" ]; then
        echo -e "${RED}❌ Please specify a service to rebuild${NC}"
        exit 1
    fi
    echo -e "${BLUE}🔨 Rebuilding $service...${NC}"
    docker compose -f $COMPOSE_FILE build --no-cache "$service"
    docker compose -f $COMPOSE_FILE up -d "$service"
}

scale_backend() {
    local instances=$1
    if [ -z "$instances" ]; then
        echo -e "${RED}❌ Please specify number of instances${NC}"
        exit 1
    fi
    echo -e "${BLUE}⚖️  Scaling backend to $instances instances...${NC}"
    docker compose -f $COMPOSE_FILE up -d --scale backend="$instances"
}

start_dev() {
    echo -e "${BLUE}🛠️  Starting development mode...${NC}"
    docker compose -f $COMPOSE_FILE --env-file .env.backend --env-file .env.frontend up -d
    echo -e "${GREEN}✅ Development mode started with hot reload${NC}"
}

start_prod() {
    echo -e "${BLUE}🚀 Starting production mode...${NC}"
    # Production would use a different compose file or target
    docker compose -f $COMPOSE_FILE up -d --scale backend=3
    echo -e "${GREEN}✅ Production mode started with 3 backend instances${NC}"
}

# Main command handling
case "$1" in
    start)
        start_services "$2"
        ;;
    stop)
        stop_services "$2"
        ;;
    restart)
        restart_services "$2"
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs "$2"
        ;;
    health)
        show_health
        ;;
    clean)
        clean_all
        ;;
    rebuild)
        rebuild_service "$2"
        ;;
    scale)
        scale_backend "$2"
        ;;
    dev)
        start_dev
        ;;
    prod)
        start_prod
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo -e "${RED}❌ Unknown command: $1${NC}"
        show_help
        exit 1
        ;;
esac