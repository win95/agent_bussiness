# Getting Started with Hotel AI System

## 🚀 Quick Start Guide (5 Minutes)

This guide will help you get the Hotel AI System running locally with the new post-ERP, OGM-based architecture.

---

## 📋 Prerequisites

### Required Software
- **Docker** & **Docker Compose** (for service orchestration)
- **Node.js** 18+ (for frontend development)
- **Python** 3.12+ (backend development)
- **Git** (for source code management)

### System Requirements
- **RAM**: 8GB+ recommended (16GB for development)
- **Storage**: 20GB+ free disk space
- **Network**: Internet connection for LLM downloads

---

## ⚡ Quick Setup

### 1. Clone Repository
```bash
git clone https://github.com/your-org/hotel-ai-system.git
cd hotel-ai-system
```

### 2. Environment Configuration
```bash
# Copy environment template
cp .env.example .env

# Edit configuration (required)
nano .env
```

**Required Settings:**
```bash
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=hotel_ai_password_2024
NEO4J_DATABASE=neo4j

# Optional Settings
DEBUG=true
LOG_LEVEL=INFO
NEO4J_OGM_ENABLED=true
HYBRID_GRAPH_SERVICE=true
```

### 3. Start Services
```bash
# Start all services in development mode
docker-compose -f docker-compose-dev.yml up --build

# Or start specific services
docker-compose up ai-app ai-db redis
```

### 4. Wait for Initialization
```bash
# Wait for services to be ready (≈30 seconds)
docker-compose logs -f ai-app

# You should see: "Hotel AI System is running"
```

### 5. Verify Setup
```bash
# Check API health
curl http://localhost:8000/health

# Check API documentation
open http://localhost:8000/docs

# Verify Neo4j connection
curl http://localhost:8000/health/neo4j

# Check frontend (if running)
curl http://localhost:3000
```

---

## ✅ Verification Checklist

### Services Running
- [ ] **API Server**: http://localhost:8000 responds to health check
- [ ] **Neo4j Database**: Connected and accepting queries
- [ ] **Redis Cache**: Connected and operational
- [ ] **Frontend**: http://localhost:3000 loads successfully

### API Documentation
- [ ] **Interactive Docs**: http://localhost:8000/docs accessible
- [ ] **ReDoc**: http://localhost:8000/redoc loads correctly
- [ ] **OpenAI API**: `/v1/chat/completions` endpoint works

### Database Access
- [ ] **Neo4j Browser**: http://localhost:7474 shows agent data
- [ ] **Agent Creation**: Can create agents through API
- [ ] **Query Operations**: Agent lookups work with UUIDs

---

## 🎯 First Steps

### Create Your First Agent
```bash
# Using curl
curl -X POST http://localhost:8000/v1/agents \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My First Agent",
    "group_names": ["general"],
    "permissions": ["read", "write"],
    "status": "offline"
  }'

# Using Python
python3 -c "
import requests
import json

response = requests.post('http://localhost:8000/v1/agents', json={
    'name': 'My First Agent',
    'group_names': ['general'],
    'permissions': ['read', 'write'],
    'status': 'offline'
})

if response.status_code == 200:
    agent = response.json()
    print(f'Agent created: {agent[\"id\"]} ({agent[\"name\"]})')
else:
    print(f'Error: {response.status_code} - {response.text}')
"
```

### Test Agent Discovery
```bash
# Find available agents
curl "http://localhost:8000/v1/agents?status=ready&limit=5"

# Expected response: list of ready agents
```

### Start a Workflow
```bash
# Use OpenAI-compatible chat completion
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-3.5-turbo",
    "messages": [
      {"role": "user", "content": "Find me available rooms"}
    ]
  }'
```

---

## 🔧 Development Workflow

### Making Changes
```bash
# 1. Make your code changes
# Edit files, add features, fix bugs, etc.

# 2. Test changes locally
pytest tests/test_your_feature.py -v

# 3. Check system still works
docker-compose logs -f ai-app
curl http://localhost:8000/health
```

### Common Development Commands
```bash
# View logs
docker-compose logs -f ai-app

# Restart services
docker-compose restart ai-app

# Stop all services
docker-compose down

# Clean up
docker-compose down -v  # Remove volumes
docker system prune -f  # Clean up unused images
```

---

## 🔍 Troubleshooting

### Common Issues

#### Services Don't Start
**Problem**: Docker containers fail to start
```bash
# Check logs
docker-compose logs

# Check port conflicts
netstat -tulpn | grep :8000
netstat -tulpn | grep :7687

# Check disk space
df -h

# Check memory
free -h
```

**Solutions:**
- Free up ports (stop other services)
- Increase Docker memory limits
- Clean up Docker volumes: `docker system prune -f`

#### API Not Responding
**Problem**: `curl http://localhost:8000/health` times out
```bash
# Check if service is running
docker-compose ps

# Check service logs
docker-compose logs ai-app

# Test connectivity
docker exec -it ai-app curl http://localhost:8000/health
```

**Solutions:**
- Restart API service: `docker-compose restart ai-app`
- Check environment variables in `.env`
- Verify Neo4j connection: `curl http://localhost:8000/health/neo4j`

#### Database Connection Issues
**Problem**: Neo4j connection failed
```bash
# Test Neo4j directly
docker exec -it ai-db neo4j console

# Check Neo4j logs
docker-compose logs ai-db

# Verify credentials
echo "Username: $NEO4J_USERNAME"
echo "URI: $NEO4J_URI"
```

**Solutions:**
- Verify Neo4j is running: `docker-compose up ai-db`
- Check credentials in `.env`
- Wait for Neo4j to fully initialize (30-60 seconds)

#### Frontend Build Issues
**Problem**: React frontend doesn't load
```bash
# Check Node.js version
node --version

# Clear frontend cache
rm -rf frontend/node_modules frontend/dist

# Reinstall dependencies
cd frontend && npm install

# Rebuild
npm run build
```

**Solutions:**
- Use Node.js 18+ (recommended for Vite)
- Clear Docker build cache: `docker-compose build --no-cache`
- Check environment variables for frontend

### Getting Help

#### Check Logs
```bash
# All services
docker-compose logs

# Specific service
docker-compose logs ai-app
docker-compose logs ai-db
docker-compose logs redis

# Follow logs in real-time
docker-compose logs -f ai-app
```

#### Debug Mode
```bash
# Enable debug mode
export DEBUG=true

# Restart services with debug
docker-compose -f docker-compose-dev.yml up --build

# Access debug endpoints
curl http://localhost:8000/debug/agents
```

#### Reset Database
```bash
# Reset Neo4j (development only!)
docker-compose -f docker-compose-dev.yml exec ai-db \
  cypher-shell -u neo4j -p hotel_ai_password_2024 \
  "MATCH (n) DETACH DELETE n"

# Restart services
docker-compose down && docker-compose up --build
```

---

## 📚 Next Steps

### Learn More
- **[Agent Development Guide](docs/AGENTS.md)**: Complete agent system documentation
- **[Agent Architecture](docs/AGENT_ARCHITECTURE.md)**: Deep dive into system design
- **[Database Schema](docs/DATABASE_SCHEMA.md)**: Neo4j graph structure and queries
- **[Docker Setup](docs/DOCKER_SETUP.md)**: Advanced development environment

### Explore Features
- **API Documentation**: http://localhost:8000/docs (interactive)
- **System Monitoring**: Check health endpoints for detailed metrics
- **Agent Management**: Create, update, and manage agents through APIs
- **Workflow Execution**: Create and run automated hotel workflows

### Production Considerations
- **Security**: Configure proper authentication and HTTPS
- **Performance**: Optimize database queries and enable caching
- **Monitoring**: Set up logging and metrics collection
- **Scaling**: Consider load balancers and database clustering

---

## 🎉 Success!

If you've completed all the verification steps above, you now have a fully functional Hotel AI System with:

- ✅ **Neo4j-based agent management** (no ERP dependencies)
- ✅ **Modern OGM architecture** with optimized queries
- ✅ **Real-time workflow execution** powered by LangGraph
- ✅ **Comprehensive API** with OpenAI compatibility
- ✅ **React dashboard** for system monitoring

**Ready to start building hotel automation workflows!** 🚀