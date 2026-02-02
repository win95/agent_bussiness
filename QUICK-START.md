# Hotel AI System - OpenAI v1 Compatible Quick Start Guide

## 🚀 5-Minute Quick Start

Get the Hotel AI system with OpenAI v1 compatible API running on your local machine in minutes with our optimized deployment.

### Prerequisites

- **Docker** (version 20.10+)
- **Docker Compose** (version 1.29+ or Docker Compose v2)
- **4GB+ RAM** available
- **Ports 8000, 7474, 7687, 6379, 8081** should be free

### One-Command Deployment

```bash
# Clone and setup
git clone <repository-url>
cd hotel-ai-system
chmod +x setup-local.sh

# Deploy everything
./setup-local.sh
```

That's it! The system will automatically:
- ✅ Check prerequisites
- ✅ Setup environment configuration  
- ✅ Build and start all services
- ✅ Verify deployment health
- ✅ Display access information

## 📱 Access Points

Once deployed, access these services:

| Service | URL | Purpose |
|---------|-----|---------|
| **AI API** | http://localhost:8000 | Main FastAPI application |
| **API Docs** | http://localhost:8000/docs | Interactive API documentation |
| **OpenAI API** | http://localhost:8000/dynamic/invoke | OpenAI-compatible endpoint |
| **Tools List** | http://localhost:8000/dynamic/tools | Available hotel tools |
| **Neo4j Browser** | http://localhost:7474 | Graph database interface |
| **Redis Commander** | http://localhost:8081 | Redis database GUI |

### Default Credentials
- **Neo4j**: `neo4j` / `hotel_ai_password_2024`
- **Redis Commander**: `admin` / `admin123`

## 🧪 Quick API Testing

### 1. Health Check
```bash
curl http://localhost:8000/health
```

### 2. Simple Chat (OpenAI Format)
```bash
curl -X POST 'http://localhost:8000/dynamic/invoke' \
  -H 'Content-Type: application/json' \
  -d '{
    "messages": [
      {"role": "user", "content": "Hello! Tell me about your hotel."}
    ]
  }'
```

### 3. Get Available Tools
```bash
curl -X GET 'http://localhost:8000/dynamic/tools'
```

### 4. Function Calling Example
```bash
curl -X POST 'http://localhost:8000/dynamic/invoke' \
  -H 'Content-Type: application/json' \
  -d '{
    "messages": [
      {"role": "user", "content": "Book a room for 2 guests"}
    ],
    "tools": [
      {
        "type": "function",
        "function": {
          "name": "create_reservation",
          "description": "Create a hotel reservation"
        }
      }
    ],
    "tool_choice": "auto"
  }'
```

## 🔧 Management Commands

### Service Management
```bash
# Check service status
./setup-local.sh status

# View logs
./setup-local.sh logs

# View specific service logs
./setup-local.sh logs neo4j

# Restart all services
./setup-local.sh restart

# Stop all services
./setup-local.sh stop

# Full cleanup and restart
./setup-local.sh clean && ./setup-local.sh
```

### Docker Compose Direct Commands
```bash
# Restart specific service
docker-compose restart ai-app

# Rebuild application (no cache)
docker-compose build --no-cache ai-app

# Access database consoles
docker-compose exec neo4j cypher-shell -u neo4j -p hotel_ai_password_2024
docker-compose exec redis redis-cli
```

## 🏗️ Architecture Overview

```
Hotel AI System (Docker Compose)
├── AI Application (Port 8000)
│   ├── FastAPI + LangGraph
│   ├── OpenAI-compatible API
│   └── Hot reload for development
├── Neo4j Database (Port 7474/7687)
│   ├── Graph database for agents
│   ├── Browser interface
│   └── APOC + GDS plugins
├── Redis (Port 6379)
│   ├── Cache (DB 0)
│   ├── Queue (DB 2)
│   └── Socket.IO (DB 3)
└── Redis Commander (Port 8081)
    └── Web-based Redis GUI
```

## 📊 Service Health Monitoring

The system includes comprehensive health checks:

- **AI Application**: `/health` endpoint with database connectivity
- **Neo4j**: Cypher-shell connectivity test
- **Redis**: PING command test
- **Redis Commander**: HTTP endpoint test

### Manual Health Check
```bash
# All services status
docker-compose ps

# Individual service health
curl http://localhost:8000/health
docker-compose exec neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1"
docker-compose exec redis redis-cli ping
```

## 🛠️ Development Features

### Hot Reload
- **Backend**: Code changes in `./ai-pms-app/` auto-reload
- **Frontend**: Changes in `./frontend/` auto-reload (Vite HMR)
- **Debug Port**: 5678 available for IDE debugging

### Volume Mounts
```yaml
# Code for hot reload
./ai-pms-app:/app/ai-pms-app
./frontend:/app/frontend

# Persistent data
neo4j_data:/data
redis_data:/data

# Build caches
pip_cache:/root/.cache/pip
npm_cache:/root/.npm
```

## 🔒 Security Notes

- **Development Setup**: Uses default passwords for convenience
- **Network Isolation**: Services communicate via Docker network
- **Port Exposure**: Only necessary ports exposed to host
- **No TLS**: HTTP only (suitable for local development)

## 🐛 Troubleshooting

### Port Conflicts
```bash
# Check what's using ports
lsof -i :8000
lsof -i :7474

# Kill processes on ports
sudo lsof -ti:8000 | xargs kill -9
```

### Container Issues
```bash
# View container logs
docker-compose logs ai-app
docker-compose logs neo4j

# Restart specific service
docker-compose restart ai-app

# Full reset
docker-compose down -v && ./setup-local.sh
```

### Memory Issues
```bash
# Check memory usage
docker stats

# Increase Docker memory allocation
# Docker Desktop → Settings → Resources → Memory
```

### Database Connection Issues
```bash
# Reset Neo4j
docker-compose down neo4j
docker volume rm ai_pms_neo4j_data
docker-compose up -d neo4j

# Reset Redis
docker-compose down redis
docker-compose restart redis
```

## 📖 Next Steps

1. **Explore API**: Open http://localhost:8000/docs
2. **Check Database**: Open http://localhost:7474 for Neo4j Browser
3. **Monitor Redis**: Open http://localhost:8081 for Redis Commander
4. **Run Tests**: `pytest tests/ -v`
5. **Start Development**: Edit code in `./ai-pms-app/` or `./frontend/`

## 🎯 Phase 2 Enhancements (Coming Soon)

- **Monitoring Stack**: Prometheus + Grafana
- **Automated Testing**: GitHub Actions CI/CD
- **Security Hardening**: Secrets management
- **Performance Optimization**: Advanced caching

## 📞 Support

- **Documentation**: Check `AGENTS.md` for development guidelines
- **Issues**: Report bugs via GitHub issues
- **Logs**: Use `./setup-local.sh logs` for troubleshooting

---

**🎉 Congratulations! Your Hotel AI system is now running locally and ready for development!**