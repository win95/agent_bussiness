#!/bin/bash

# Force cleanup of existing containers
echo "🧹 Force cleaning up existing containers..."

# Stop and remove all containers by name
docker ps -q --filter "name=ai-pms-" | xargs -r docker kill 2>/dev/null || true
docker ps -aq --filter "name=ai-pms-" | xargs -r docker rm -f 2>/dev/null || true

# Also try common hotel container names
docker ps -q --filter "name=hotel-" | xargs -r docker kill 2>/dev/null || true
docker ps -aq --filter "name=hotel-" | xargs -r docker rm -f 2>/dev/null || true

echo "✅ Cleanup complete"
echo ""
echo "🔄 Now starting fresh independent services..."