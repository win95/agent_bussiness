#!/bin/bash

# system_down.sh - Streamlined system shutdown without docker-compose
# Stops all Hotel AI services gracefully

set -e

echo "🛑 Stopping Hotel AI System"
echo "============================"

# Basic colored output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    print_warning "Docker is not running"
    exit 0
fi
print_status "Docker is running"

# Stop ALL containers
print_status "Stopping ALL containers..."
running_containers=$(docker ps -q)
if [ -n "$running_containers" ]; then
    docker stop $running_containers
    print_status "All running containers stopped"
else
    print_warning "No running containers found"
fi

# Remove ALL containers
print_status "Removing ALL containers..."
all_containers=$(docker ps -aq)
if [ -n "$all_containers" ]; then
    docker rm $all_containers
    print_status "All containers removed"
else
    print_warning "No containers found to remove"
fi

# Show status
echo ""
print_status "Checking remaining containers..."
remaining_containers=$(docker ps -a --format "table {{.Names}}\t{{.Status}}")
if [ -n "$remaining_containers" ]; then
    echo "$remaining_containers"
    print_warning "Some containers may still exist"
else
    print_status "✅ All containers stopped and removed"
fi

# Display cleanup info
echo ""
echo "🧹 Cleanup Information:"
echo "======================"
echo ""
echo "💾 Data Persistence:"
echo "  Neo4j data is preserved in 'neo4j_data' volume"
echo "  Redis data is preserved in 'redis_data' volume"
echo ""
echo "🔧 Additional cleanup options:"
echo "  # Remove data volumes (WARNING: deletes all data)"
echo "  docker volume rm neo4j_data redis_data"
echo ""
echo "  # Remove unused Docker resources"
echo "  docker system prune -f"
echo ""
echo "  # Remove hotel network (if not needed)"
echo "  docker network rm hotel_network"
echo ""
print_status "🎯 System shutdown complete!"
print_status "💾 Your data is safely preserved in Docker volumes"