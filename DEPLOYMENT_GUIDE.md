# 🚀 Hotel AI Full Stack Deployment Guide

## Option 1: Docker Compose Full Stack Deployment

### Prerequisites
- Docker and Docker Compose installed
- Docker daemon running with proper permissions
- Sudo access for Docker operations

### Quick Deployment Commands

```bash
# 1. Navigate to project directory
cd /home/vm22/agent_bussiness

# 2. Build and deploy all services
sudo docker-compose up --build

# 3. Check deployment status
sudo docker-compose ps

# 4. View logs
sudo docker-compose logs -f ai-app
```

### Services Deployed

| Service | Port | Description |
|---------|------|-------------|
| **Neo4j Database** | 7474, 7687 | Graph database for agents and workflows |
| **Redis Cache** | 6379 | Caching and session storage |
| **Redis Queue** | - | Background job queue |
| **Redis Cache Service** | - | Dedicated cache service |
| **Redis Socket.IO** | - | Real-time WebSocket support |
| **Hotel AI Backend** | 8000 | OpenAI v1 compatible FastAPI application |
| **Frontend** | 8000 | React admin dashboard (served by backend) |

### Access URLs

Once deployed, access your Hotel AI System with OpenAI v1 API:

- **🏠 Main Dashboard**: `http://localhost:8000/dashboard`
- **🤖 OpenAI v1 API**: `http://localhost:8000/v1/chat/completions` ⭐ **NEW**
- **🤖 Models**: `http://localhost:8000/v1/models` ⭐ **NEW**
- **🔧 Tools**: `http://localhost:8000/v1/tools` ⭐ **NEW**
- **❤️ Health Dashboard**: `http://localhost:8000/v1/health` ⭐ **NEW**
- **📊 API Documentation**: `http://localhost:8000/docs`
- **🗃️ Neo4j Browser**: `http://localhost:7474`
- **📊 Analytics**: `http://localhost:8000/analytics`
- **🤖 Agent Management**: `http://localhost:8000/agents`
- **👥 Staff Management**: `http://localhost:8000/staff`

### Management Commands

```bash
# Stop all services
sudo docker-compose down

# Restart services
sudo docker-compose restart

# View logs for specific service
sudo docker-compose logs -f ai-app
sudo docker-compose logs -f neo4j
sudo docker-compose logs -f redis

# Rebuild and restart
sudo docker-compose up --build --force-recreate

# Scale services (if needed)
sudo docker-compose up --scale ai-app=2
```

### Health Checks

```bash
# Check overall system health
curl http://localhost:8000/health

# Check API documentation
curl http://localhost:8000/docs

# Check Neo4j connectivity
curl http://localhost:7474

# Test specific endpoints
curl http://localhost:8000/api/admin/agents/stats
```

## 🔧 Troubleshooting

### Common Issues

#### 1. Docker Permission Denied
```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Then log out and log back in, or run:
newgrp docker
```

#### 2. Port Conflicts
```bash
# Check what's using ports
sudo netstat -tulpn | grep -E "(8000|7474|7687|6379)"

# Kill conflicting processes if needed
sudo kill -9 <PID>
```

#### 3. Build Failures
```bash
# Clean build and rebuild
sudo docker-compose down
sudo docker system prune -f
sudo docker-compose up --build --force-recreate
```

#### 4. Service Not Starting
```bash
# Check logs for errors
sudo docker-compose logs ai-app

# Check container status
sudo docker-compose ps

# Restart specific service
sudo docker-compose restart ai-app
```

#### 5. Database Connection Issues
```bash
# Check Neo4j container
sudo docker-compose exec neo4j cypher-shell -u neo4j -p hotel_ai_password_2024 "RETURN 1"

# Reset Neo4j data if needed
sudo docker-compose down
sudo docker volume rm hotel-ai_neo4j_data
sudo docker-compose up -d neo4j
```

### Environment Configuration

Create/update `.env` file with proper settings:

```bash
# Database Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=hotel_ai_password_2024

# LLM Configuration
OLLAMA_BASE_URL=http://192.168.19.142:11434
LLM_MODEL=qwen3:30b-instruct

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Security
JWT_SECRET_KEY=your-secure-jwt-secret-key-here
```

## 📊 Monitoring and Maintenance

### System Health Monitoring

The new Health Dashboard (`/health`) provides real-time monitoring of:

- ✅ **Neo4j Database**: Connection status, agent count, query performance
- ✅ **Redis Cache**: Hit rates, memory usage, connectivity  
- ✅ **LLM Service**: Ollama connectivity, model availability, response times
- ✅ **API Service**: Backend health, endpoint availability
- ✅ **Analytics Engine**: ML models status, prediction accuracy
- ✅ **Graphiti Knowledge**: Search functionality, graph connectivity

### Log Management

```bash
# View all logs
sudo docker-compose logs

# Follow logs in real-time
sudo docker-compose logs -f

# View logs for specific time range
sudo docker-compose logs --since="1h" ai-app

# Export logs to file
sudo docker-compose logs > hotel-ai-logs.txt
```

### Performance Monitoring

```bash
# Check resource usage
sudo docker stats

# Check container health
sudo docker-compose ps

# Monitor disk usage
sudo docker system df
```

## 🔄 Development Workflow

### Making Changes

1. **Frontend Changes**:
   ```bash
   cd frontend
   npm run build
   sudo docker-compose restart ai-app
   ```

2. **Backend Changes**:
   ```bash
   sudo docker-compose up --build ai-app
   ```

3. **Configuration Changes**:
   ```bash
   # Update .env file
   sudo docker-compose restart
   ```

### Hot Reload Development

For development with hot reload:

```bash
# Start with development mode
sudo docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
```

## 🚀 Production Deployment

### Production Optimizations

1. **Use Production Dockerfile**:
   ```bash
   sudo docker-compose -f docker-compose.prod.yml up -d
   ```

2. **Enable HTTPS**:
   ```bash
   # Add SSL certificates to nginx reverse proxy
   sudo docker-compose -f docker-compose.prod.yml up -d
   ```

3. **Set Up Monitoring**:
   ```bash
   # Add monitoring services
   sudo docker-compose -f docker-compose.monitoring.yml up -d
   ```

### Backup and Recovery

```bash
# Backup Neo4j data
sudo docker-compose exec neo4j neo4j-admin dump --database=neo4j --to=/backup/neo4j-backup.dump

# Backup Redis data
sudo docker-compose exec redis redis-cli BGSAVE

# Restore from backup
sudo docker-compose down
sudo docker volume restore hotel-ai_neo4j_data /path/to/backup
sudo docker-compose up -d
```

## 📞 Support

If you encounter issues:

1. **Check logs**: `sudo docker-compose logs`
2. **Verify services**: `sudo docker-compose ps`
3. **Test endpoints**: `curl http://localhost:8000/health`
4. **Review this guide** for troubleshooting steps

---

**🎉 Ready to Deploy!**

Run `sudo docker-compose up --build` to start your Hotel AI system with the comprehensive Health Dashboard!