# Hotel AI System - Environment Setup Guide

This comprehensive guide walks you through setting up the Hotel AI System environment for development, staging, and production deployments.

## 🚀 Quick Start

### Development Environment (5 minutes)
```bash
# 1. Clone and navigate to project
git clone <repository-url>
cd agent_bussiness

# 2. Copy environment template
cp .env.example .env

# 3. Configure minimum required settings
nano .env  # Set these variables:
# NEO4J_PASSWORD=your_strong_password
# LLM_PROVIDER=ollama  # or openai
# OLLAMA_BASE_URL=http://localhost:11434  # if using ollama

# 4. Start development environment
./docker/deploy.sh dev

# 5. Verify setup
curl http://localhost:8000/health
```

### Production Environment (10 minutes)
```bash
# 1. Prepare production environment
cp .env.example .env.production
nano .env.production

# 2. Configure required security variables
# JWT_SECRET_KEY=$(openssl rand -hex 32)
# NEO4J_PASSWORD=your_production_password
# LLM_PROVIDER=openai  # or ollama
# OPENAI_API_KEY=your_openai_api_key  # if using openai

# 3. Deploy production
./docker/deploy.sh prod

# 4. Verify production setup
curl https://your-domain.com/health
```

## 📋 Prerequisites

### System Requirements
- **Docker**: Version 20.10+ with Docker Compose v2.0+
- **RAM**: Minimum 4GB (8GB recommended for production)
- **CPU**: 2+ cores (4+ recommended for production)
- **Storage**: 20GB+ free space for databases and logs
- **Network**: Internet connection for LLM providers

### Software Installation

#### Docker & Docker Compose
```bash
# Install Docker (Ubuntu/Debian)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Verify installation
docker --version
docker-compose --version
```

#### Optional: Ollama (for local LLM)
```bash
# Install Ollama for local LLM hosting
curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model
ollama pull qwen2.5:7b-instruct

# Start Ollama server
ollama serve
```

## 🗂️ Environment Overview

### Environment Types
1. **Development** (`development`)
   - Debug mode enabled
   - Hot reload active
   - Single worker process
   - Verbose logging

2. **Staging** (`staging`)
   - Production-like settings
   - Debug mode disabled
   - Monitoring enabled
   - Test data isolation

3. **Production** (`production`)
   - Full security hardening
   - Multi-worker processes
   - Performance optimizations
   - Comprehensive monitoring

### Service Architecture
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend API   │    │    Neo4j        │
│   React/Vite    │◄──►│   FastAPI       │◄──►│   Graph DB      │
│   Port: 3000    │    │   Port: 8000    │    │   Ports: 7474/7687│
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │     Redis       │
                       │   Cache/Queue   │
                       │   Port: 6379    │
                       └─────────────────┘
```

## 🔧 Configuration Files

### Primary Configuration Files
```
# Environment configuration
.env                    # Main configuration file
.env.example           # Template with all variables
.env.production         # Production-specific overrides
.env.backend          # Backend-specific variables
.env.frontend         # Frontend-specific variables

# Docker configuration
docker/
├── docker-compose.yml           # Production services
├── docker-compose.dev.yml      # Development services
├── docker-compose-frontend.yml # Frontend development
├── Dockerfile                  # Production build
├── Dockerfile.dev             # Development build
└── nginx/nginx.conf           # Nginx configuration

# Application configuration
ai-pms-app/core/config.py           # Pydantic settings
config/llm_config.py              # LLM provider config
```

### Configuration Priority
1. **Environment variables** (highest priority)
2. **Docker Compose environment overrides**
3. **Pydantic Settings defaults**
4. **Hard-coded defaults** (lowest priority)

## 🗝️ Environment Variables Setup

### Required Variables (Minimum Setup)
```bash
# Database Configuration
NEO4J_PASSWORD=your_strong_password_here
REDIS_URL=redis://localhost:6379/0

# LLM Provider Configuration
LLM_PROVIDER=ollama  # Options: openai, ollama, auto

# Application Configuration
API_HOST=0.0.0.0
API_PORT=8000
```

### LLM Provider Setup

#### Option 1: OpenAI (Recommended for production)
```bash
# OpenAI Configuration
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4
OPENAI_BASE_URL=https://api.openai.com/v1
```

#### Option 2: Ollama (Free, local)
```bash
# Ollama Configuration
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b-instruct
```

#### Option 3: Auto (Intelligent fallback)
```bash
# Auto Configuration (tries OpenAI first, fallback to Ollama)
LLM_PROVIDER=auto
OPENAI_API_KEY=sk-your-openai-api-key-here  # Optional
OLLAMA_BASE_URL=http://localhost:11434       # Optional
```

### Database Configuration

#### Neo4j Graph Database
```bash
# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_strong_password_here
NEO4J_DATABASE=neo4j

# Optional: Neo4j Memory Configuration
NEO4J_dbms_memory_heap_max__size=2G
NEO4J_dbms_memory_pagecache_size=1G
```

#### Redis Cache System
```bash
# Redis Configuration (multiple databases for different purposes)
REDIS_URL=redis://localhost:6379/0           # Main cache
REDIS_CACHE_URL=redis://localhost:6379/1     # Cache store
REDIS_SESSION_URL=redis://localhost:6379/2   # User sessions
REDIS_SOCKETIO_URL=redis://localhost:6379/3  # WebSocket support
REDIS_QUEUE_URL=redis://localhost:6379/4      # Task queue
REDIS_PUBSUB_URL=redis://localhost:6379/5    # Pub/sub messaging
```

## 🤖 LLM Provider Configuration

### Supported LLM Providers

#### OpenAI (Cloud-based)
- **Models**: GPT-3.5, GPT-4, GPT-4-turbo
- **Features**: High quality, reliable, paid usage
- **Setup**: Requires API key and billing account

#### Ollama (Self-hosted)
- **Models**: Llama, Qwen, Mistral, and many open models
- **Features**: Free, local, privacy-focused
- **Setup**: Requires local Ollama server

#### Auto (Smart Selection)
- **Logic**: Tries OpenAI first, falls back to Ollama
- **Benefits**: Cost optimization with reliability
- **Requirements**: Configure both providers

### LLM Provider Testing
```bash
# Test LLM configuration
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-3.5-turbo",
    "messages": [{"role": "user", "content": "Hello, test message"}],
    "max_tokens": 50
  }'
```

## 🗄️ Database Configuration

### Neo4j Setup Instructions

#### Option 1: Docker Compose (Recommended)
```bash
# Neo4j starts automatically with deploy.sh
docker-compose -f docker-compose.yml up neo4j -d

# Access Neo4j Browser
open http://localhost:7474
# Login: neo4j / your_password
```

#### Option 2: Manual Docker
```bash
docker run -d \
  --name hotel-neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your_password_here \
  -e NEO4J_PLUGINS='["apoc","graph-data-science"]' \
  -e NEO4J_dbms_memory_heap_max__size=2G \
  -v neo4j_data:/data \
  neo4j:5.15-community
```

#### Neo4j Verification
```bash
# Test Neo4j connection
docker exec hotel-neo4j cypher-shell -u neo4j -p your_password_here "RETURN 1"

# Check database info
docker exec hotel-neo4j cypher-shell -u neo4j -p your_password_here "CALL db.info()"
```

### Redis Setup Instructions

#### Option 1: Docker Compose (Recommended)
```bash
# Redis starts automatically with deploy.sh
docker-compose -f docker-compose.yml up redis -d
```

#### Option 2: Manual Docker
```bash
docker run -d \
  --name hotel-redis \
  -p 6379:6379 \
  -v redis_data:/data \
  redis:7-alpine \
  redis-server --appendonly yes
```

#### Redis Verification
```bash
# Test Redis connection
docker exec hotel-redis redis-cli ping

# Check database usage
docker exec hotel-redis redis-cli info keyspace
```

## 🔐 Security Configuration

### JWT Authentication
```bash
# Generate secure JWT secret (required for production)
JWT_SECRET_KEY=$(openssl rand -hex 32)
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Add to .env file
echo "JWT_SECRET_KEY=${JWT_SECRET_KEY}" >> .env
```

### Rate Limiting
```bash
# Enable rate limiting (recommended for production)
ENABLE_RATE_LIMITING=true
MAX_REQUESTS_PER_MINUTE=100
```

### API Key Authentication
```bash
# Enable API key authentication for external integrations
ENABLE_API_KEY_AUTH=true
API_KEY_LENGTH=32
```

### CORS Configuration
```bash
# Configure allowed origins (important for web applications)
CORS_ORIGINS=["http://localhost:3000", "https://yourdomain.com"]
CORS_ALLOW_CREDENTIALS=true
```

## 🏃‍♂️ Environment Validation

### Built-in Validation Tools
```bash
# Run comprehensive environment validation
curl http://localhost:8000/health

# Detailed health check
curl http://localhost:8000/api/monitoring/health

# Configuration validation
./docker/deploy.sh health
```

### Manual Validation Script
```bash
#!/bin/bash
# validate-setup.sh

echo "🔍 Validating Hotel AI System setup..."

# Check containers
echo "📦 Checking containers..."
docker-compose ps

# Check API health
echo "🏥 Checking API health..."
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ API is healthy"
else
    echo "❌ API health check failed"
    exit 1
fi

# Check Neo4j
echo "🗄️ Checking Neo4j..."
if docker exec hotel-neo4j cypher-shell -u neo4j -p "${NEO4J_PASSWORD}" "RETURN 1" > /dev/null 2>&1; then
    echo "✅ Neo4j is connected"
else
    echo "❌ Neo4j connection failed"
    exit 1
fi

# Check Redis
echo "🔴 Checking Redis..."
if docker exec hotel-redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis is connected"
else
    echo "❌ Redis connection failed"
    exit 1
fi

echo "✅ All systems operational!"
```

### Environment Variable Validation
```bash
# Check required environment variables
required_vars=("NEO4J_PASSWORD" "LLM_PROVIDER" "REDIS_URL")
missing_vars=()

for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        missing_vars+=("$var")
    fi
done

if [ ${#missing_vars[@]} -gt 0 ]; then
    echo "❌ Missing required variables: ${missing_vars[*]}"
    echo "Please set these in your .env file"
    exit 1
fi

echo "✅ Required environment variables are set"
```

## 🧪 Testing Your Setup

### Basic Functionality Tests
```bash
# 1. Test API Health
curl http://localhost:8000/health

# 2. Test LLM Provider
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-3.5-turbo", "messages": [{"role": "user", "content": "Say hello"}], "max_tokens": 10}'

# 3. Test Agent Management
curl http://localhost:8000/api/v1/agents

# 4. Test Dynamic Workflow
curl -X POST http://localhost:8000/dynamic/invoke \
  -H "Content-Type: application/json" \
  -d '{"request": {"text": "Create a test agent"}}'
```

### Frontend Testing
```bash
# Start frontend (if not already running)
cd docker
docker-compose -f docker-compose-frontend.yml up -d

# Access frontend
open http://localhost:3000

# Test frontend-backend communication
# - Navigate to Agents page
# - Check if agents load correctly
# - Create a test agent
# - Verify agent appears in list
```

### Load Testing (Optional)
```bash
# Install Apache Bench for load testing
sudo apt-get install apache2-utils

# Test API endpoint with 100 concurrent requests
ab -n 1000 -c 100 http://localhost:8000/health

# Test LLM endpoint with 10 concurrent requests
ab -n 100 -c 10 -T application/json -p test_payload.json http://localhost:8000/v1/chat/completions
```

## 🚨 Common Issues

### Port Conflicts
```bash
# Check what's using ports 8000, 7474, 7687, 6379, 3000
sudo lsof -i :8000
sudo lsof -i :7474
sudo lsof -i :7687
sudo lsof -i :6379
sudo lsof -i :3000

# Kill conflicting processes
sudo kill -9 <PID>
```

### Database Connection Issues
```bash
# Check Neo4j logs
docker-compose logs neo4j

# Reset Neo4j password
docker exec -it hotel-neo4j cypher-shell -u neo4j
# Then: ALTER USER neo4j SET PASSWORD 'new_password';

# Check Redis logs
docker-compose logs redis

# Test Redis manually
docker exec -it hotel-redis redis-cli
# Then: ping
```

### LLM Provider Issues
```bash
# Check LLM configuration
curl http://localhost:8000/v1/models

# Test OpenAI connectivity (if configured)
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://api.openai.com/v1/models

# Test Ollama connectivity (if configured)
curl http://localhost:11434/api/tags
```

### Docker Issues
```bash
# Clean up Docker resources
docker-compose down -v
docker system prune -f
docker volume prune -f

# Rebuild containers
docker-compose build --no-cache
docker-compose up -d
```

### Environment Variable Issues
```bash
# Check environment variables in container
docker exec ai-pms-app env | grep -E "(NEO4J|REDIS|LLM|OPENAI|OLLAMA)"

# Validate .env file syntax
bash -n .env

# Check for special characters in passwords
# Make sure passwords don't contain special chars that need escaping
```

## 📚 Additional Resources

### Documentation
- [API Documentation](http://localhost:8000/docs) - Interactive API docs
- [Docker Deployment Guide](./DEPLOYMENT_GUIDE.md) - Complete deployment procedures
- [Configuration Reference](./CONFIGURATION_REFERENCE.md) - Detailed variable reference
- [Security Setup Guide](./SECURITY_SETUP.md) - Security configuration
- [Troubleshooting Guide](./TROUBLESHOOTING.md) - Common issues and solutions

### External Services
- [Neo4j Documentation](https://neo4j.com/docs/) - Graph database documentation
- [Redis Documentation](https://redis.io/documentation) - Cache and queue documentation
- [OpenAI API Documentation](https://platform.openai.com/docs) - LLM API documentation
- [Ollama Documentation](https://ollama.ai/documentation) - Local LLM server documentation

### Community and Support
- [GitHub Issues](https://github.com/your-repo/issues) - Report bugs and request features
- [Discord/Slack Community](link-to-community) - Community support
- [Stack Overflow](https://stackoverflow.com) - Tag questions with `hotel-ai-system`

### Performance and Monitoring
- [System Monitoring Guide](./MONITORING.md) - Performance monitoring setup
- [Production Checklist](./PRODUCTION_CHECKLIST.md) - Production deployment checklist
- [Performance Optimization](./PERFORMANCE_TUNING.md) - System optimization guides

---

## 🎯 Next Steps

1. **Complete Basic Setup** - Follow the quick start guide
2. **Configure Security** - Set up JWT keys and authentication
3. **Choose LLM Provider** - Configure OpenAI, Ollama, or Auto mode
4. **Test Functionality** - Run the testing procedures
5. **Deploy to Target Environment** - Use the appropriate deployment guide
6. **Set up Monitoring** - Configure health checks and monitoring

For additional help, check the [troubleshooting guide](./TROUBLESHOOTING.md) or open an issue on GitHub.