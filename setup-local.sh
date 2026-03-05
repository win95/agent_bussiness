#!/bin/bash

# =============================================================================
# Hotel AI PMS - Docker Compose Development Setup
# =============================================================================
# Usage:
#   docker-compose -f docker-compose.dev-full.yml up -d
#   docker-compose -f docker-compose.dev-full.yml logs -f  
#   docker-compose -f docker-compose.dev-full.yml down
# =============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCKER_DIR="$SCRIPT_DIR/docker"

echo "=========================================="
echo "  Hotel AI PMS - Docker Compose Setup"
echo "=========================================="
echo ""

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed."
    echo "Please install Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "Error: Docker Compose is not installed."
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

# Determine docker-compose command
if docker compose version &> /dev/null; then
    DOCKER_COMPOSE="docker compose"
else
    DOCKER_COMPOSE="docker-compose"
fi

# Parse arguments
ACTION="${1:-up}"

case "$ACTION" in
    up|start)
        echo "Starting Hotel AI PMS services..."
        $DOCKER_COMPOSE -f "$DOCKER_DIR/docker-compose.dev-full.yml" up -d
        echo ""
        echo "Services started!"
        echo "=========================================="
        echo "  Access Points:"
        echo "=========================================="
        echo "  - API:          http://localhost:8000"
        echo "  - API Docs:    http://localhost:8000/docs"
        echo "  - FalkorDB:    localhost:6379"
        echo "  - Redis:       localhost:6380"
        echo "  - Redis UI:     http://localhost:8081"
        echo "  - Ollama:      http://localhost:11434"
        echo "=========================================="
        ;;
    down|stop)
        echo "Stopping Hotel AI PMS services..."
        $DOCKER_COMPOSE -f "$DOCKER_DIR/docker-compose.dev-full.yml" down
        ;;
    restart)
        echo "Restarting Hotel AI PMS services..."
        $DOCKER_COMPOSE -f "$DOCKER_DIR/docker-compose.dev-full.yml" restart
        ;;
    logs)
        echo "Showing logs..."
        $DOCKER_COMPOSE -f "$DOCKER_DIR/docker-compose.dev-full.yml" logs -f
        ;;
    status)
        $DOCKER_COMPOSE -f "$DOCKER_DIR/docker-compose.dev-full.yml" ps
        ;;
    build)
        echo "Building images..."
        $DOCKER_COMPOSE -f "$DOCKER_DIR/docker-compose.dev-full.yml" build
        ;;
    *)
        echo "Usage: $0 [up|down|restart|logs|status|build]"
        echo ""
        echo "Commands:"
        echo "  up      - Start all services (default)"
        echo "  down    - Stop all services"
        echo "  restart - Restart all services"
        echo "  logs    - Show logs"
        echo "  status  - Show service status"
        echo "  build   - Build Docker images"
        exit 1
        ;;
esac
