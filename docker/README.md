# Hotel AI PMS - Docker Deployment

This directory contains all the Docker configuration files and deployment scripts for the Hotel AI Property Management System.

## 📁 File Structure

```
docker/
├── docker-compose.yml           # Production deployment
├── docker-compose.dev.yml      # Development deployment  
├── docker-compose-frontend.yml # Frontend-only development
├── Dockerfile                 # Production multi-stage build
├── Dockerfile.dev             # Development build
├── Dockerfile.prod             # Production optimized build
├── deploy.sh                  # Deployment automation script
├── nginx/
│   └── nginx.conf             # Production Nginx configuration
└── README.md                  # This file
```

## 🚀 Quick Start

### Prerequisites

1. **Docker & Docker Compose**
   ```bash
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   
   # Install Docker Compose
   sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   ```

2. **Environment Configuration**
   ```bash
   # Copy and configure environment variables
   cp .env.example .env
   # Edit .env with your configuration
   ```

### Development Deployment

```bash
# Start development environment
cd docker
./deploy.sh dev

# Or manually
docker-compose -f docker-compose.dev.yml up -d
```

### Production Deployment

```bash
# Start production environment
cd docker
./deploy.sh prod

# Or manually
docker-compose --profile production up -d
```

## 📋 Environment Configuration

The system uses a comprehensive `.env` file for configuration. Key sections:

### LLM Provider Configuration
```bash
# Auto mode (recommended) - tries OpenAI first, fallback to Ollama
LLM_PROVIDER=auto

# Or specify provider explicitly
LLM_PROVIDER=openai    # or ollama

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4
OPENAI_BASE_URL=https://api.openai.com/v1

# Ollama Configuration  
OLLAMA_BASE_URL=http://your-ollama-server:11434
OLLAMA_MODEL=qwen3:30b-a3b
OLLAMA_TIMEOUT=30
```

### Database Configuration
```bash
# Neo4j Configuration
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_strong_password
NEO4J_DATABASE=neo4j

# Redis Configuration
REDIS_URL=redis://localhost:6379/0
```

### Application Configuration
```bash
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=["*"]

# Application Settings
APP_NAME=Hotel AI System
DEBUG=false
ENVIRONMENT=production
```

## 🛠️ Deployment Script Usage

The `deploy.sh` script provides automated deployment commands:

```bash
# Development deployment
./deploy.sh dev

# Production deployment
./deploy.sh prod

# Service management
./deploy.sh stop          # Stop all services
./deploy.sh restart       # Restart all services
./deploy.sh status        # Show service status
./deploy.sh logs          # Show logs
./deploy.sh logs ai-app   # Show specific service logs
./deploy.sh health         # Health check
./deploy.sh cleanup        # Clean up resources
./deploy.sh cleanup --all  # Clean up everything (including data)
```

## 🏗️ Docker Build Options

### Development Build
```bash
# Using Dockerfile.dev
docker build -f docker/Dockerfile.dev -t ai-pms-app:dev ..
```

### Production Build
```bash
# Multi-stage optimized build
docker build -f docker/Dockerfile.prod -t ai-pms-app:latest ..
```

## 🌐 Service Architecture

### Core Services
- **ai-app**: Main FastAPI application
- **redis**: In-memory database and caching
- **neo4j**: Graph database for knowledge management
- **nginx**: Reverse proxy and SSL termination (production only)

### Development Features
- Hot reload with `--reload` flag
- Live code mounting
- Debug logging enabled
- Single worker process

### Production Features
- Multi-worker processes (4 workers)
- Health checks
- Nginx reverse proxy with SSL
- Rate limiting
- Gzip compression
- Static asset optimization

## 🔧 Configuration Options

### Environment-specific overrides

Development (`docker-compose.dev.yml`):
```yaml
environment:
  - DEBUG=true
  - FASTAPI_RELOAD=true
  - API_WORKERS=1
  - LOG_LEVEL=DEBUG
```

Production (`docker-compose.yml`):
```yaml
environment:
  - DEBUG=false
  - FASTAPI_RELOAD=false
  - API_WORKERS=4
  - LOG_LEVEL=INFO
```

## 🔒 Security Configuration

### SSL/TLS Setup
```bash
# Place certificates in docker/nginx/ssl/
mkdir -p docker/nginx/ssl
cp your-cert.pem docker/nginx/ssl/
cp your-key.pem docker/nginx/ssl/
```

### Network Security
- Custom Docker network (172.20.0.0/16)
- Rate limiting zones
- Security headers
- SSL/TLS enforcement

## 📊 Monitoring & Logging

### Health Checks
```bash
# Application health endpoint
curl http://localhost:8000/health

# Container health status
docker ps
```

### Log Viewing
```bash
# All logs
./deploy.sh logs

# Specific service logs
./deploy.sh logs ai-app
./deploy.sh logs neo4j
```

## 🔧 Troubleshooting

### Common Issues

1. **Port Conflicts**
   ```bash
   # Check what's using ports
   netstat -tulpn | grep :8000
   netstat -tulpn | grep :6379
   netstat -tulpn | grep :7687
   ```

2. **Environment Issues**
   ```bash
   # Validate .env file
   ./deploy.sh health
   
   # Check specific variables
   docker-compose config
   ```

3. **Database Connection Issues**
   ```bash
   # Check Neo4j logs
   ./deploy.sh logs neo4j
   
   # Check Redis logs
   ./deploy.sh logs redis
   ```

4. **Permission Issues**
   ```bash
   # Fix permissions
   sudo chown -R $USER:$USER docker/
   chmod +x docker/deploy.sh
   ```

### Performance Optimization

1. **Development**: Use `--reload` for code changes
2. **Production**: Use multi-stage builds and Nginx
3. **Database**: Allocate sufficient memory to Neo4j
4. **Caching**: Configure Redis for session management

## 📝 Advanced Configuration

### Custom Networks
```yaml
networks:
  custom_network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.22.0.0/16
```

### Volume Management
```yaml
volumes:
  neo4j_data:
    driver: local
    driver_opts:
      type: none
      o: size=1G
```

### Resource Limits
```yaml
services:
  ai-app:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 2G
        reservations:
          cpus: '1.0'
          memory: 1G
```

## 🚀 Production Deployment Checklist

- [ ] Environment variables configured in `.env`
- [ ] SSL certificates in place
- [ ] Database credentials set
- [ ] LLM provider configured
- [ ] Firewall ports opened (80, 443, 8000)
- [ ] Backup strategy defined
- [ ] Monitoring setup
- [ ] Log rotation configured
- [ ] Health endpoints tested
- [ ] SSL certificates valid
- [ ] Resource limits appropriate

## 📞 Support

For deployment issues:

1. Check the deployment script logs
2. Verify `.env` configuration
3. Ensure Docker services are running
4. Check network connectivity
5. Validate LLM provider accessibility

Additional resources:
- [Application Documentation](../README.md)
- [API Documentation](http://localhost:8000/docs)
- [Health Status](http://localhost:8000/health)