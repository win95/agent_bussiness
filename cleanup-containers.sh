#!/bin/bash

# Cleanup script for Hotel AI containers
# Removes all problematic and duplicate containers

echo "🧹 Cleaning up Hotel AI containers..."

# List containers to be removed
containers_to_remove="
hotel-backend-v4
hotel-backend-v3  
hotel-backend-fixed
hotel-backend-v2
indie-backend
ai-pms-app
hotel-neo4j-indie
hotel-redis-indie
"

echo "📋 Containers to remove:"
for container in $containers_to_remove; do
    if docker ps -a --format "table {{.Names}}" | grep -q "$container"; then
        echo "   • $container"
    fi
done

echo ""
echo "🔄 Attempting to remove containers..."

for container in $containers_to_remove; do
    if docker ps -a --format "{{.Names}}" | grep -q "^${container}$"; then
        echo "   Removing $container..."
        if docker rm -f "$container" 2>/dev/null; then
            echo "   ✅ $container removed"
        else
            echo "   ❌ Failed to remove $container (permission denied)"
        fi
    fi
done

echo ""
echo "📊 Current container status:"
docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep -E "(hotel|indie|ai-pms)" || echo "   No hotel-related containers found"

echo ""
echo "✅ Cleanup completed!"
echo ""
echo "🎯 Healthy containers to keep:"
echo "   • hotel-backend-working (port 8005) - Main backend"
echo "   • indie-redis (port 6380) - Database"  
echo "   • indie-neo4j (port 7475) - Database"
echo "   • indie-frontend (port 3001) - Frontend"