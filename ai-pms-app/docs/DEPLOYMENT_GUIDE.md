# Deployment Guide

## Overview

This guide provides comprehensive instructions for deploying the Hotel AI Management System with admin controller functionality in production environments.

## System Requirements

### Hardware Requirements
- **CPU**: 4+ cores (8+ recommended for production)
- **Memory**: 8GB RAM minimum (16GB+ recommended)
- **Storage**: 50GB SSD minimum (100GB+ recommended)
- **Network**: 1Gbps+ connection for optimal performance

### Software Requirements
- **Operating System**: Ubuntu 20.04+ / CentOS 8+ / RHEL 8+
- **Python**: 3.9+ (3.11+ recommended)
- **Database**: FalkorDB (Redis-based graph database)
- **Cache**: Redis 7.0+
- **Container**: Docker 20.10+ (optional)

### External Dependencies
- **FalkorDB Database**: Graph database for agent and workflow data
- **Redis Server**: Caching and session storage
- **SMTP Server**: For email notifications (optional)
- **SSL Certificate**: For HTTPS termination

## Environment Configuration

### Production Environment Variables

Create a `.env.production` file:

```bash
# Application Configuration
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
APP_VERSION=2.0.0

# Database Configuration (FalkorDB)
FALKORDB_HOST=localhost
FALKORDB_PORT=6379
FALKORDB_DATABASE=hotel_ai
FALKORDB_PASSWORD=

# Redis Configuration
REDIS_URL=redis://localhost:6379/0
REDIS_PASSWORD=redis-password
REDIS_DB=0

# Admin API Configuration
ADMIN_API_KEY=prod-admin-key-CHANGE-THIS
ADMIN_RATE_LIMIT_PER_MINUTE=100
ADMIN_BULK_OPERATION_LIMIT=50
ENABLE_ADMIN_AUDIT_LOGGING=true
ADMIN_SESSION_TIMEOUT_MINUTES=60

# Security Configuration
SECRET_KEY=your-super-secret-key-change-this-in-production
JWT_SECRET_KEY=jwt-secret-key-change-this-in-production
ENABLE_HTTPS=true
ALLOWED_HOSTS=api.hotel-ai-system.com,admin.hotel-ai-system.com

# Chat API Configuration
CHAT_RATE_LIMIT_PER_MINUTE=50
CHAT_SESSION_TIMEOUT_MINUTES=30
ENABLE_CHAT_HISTORY_PERSISTENCE=true

# Tools API Configuration
TOOLS_RATE_LIMIT_PER_MINUTE=200
ENABLE_TOOL_VALIDATION=true
TOOL_CACHE_TTL_SECONDS=300

# Monitoring Configuration
ENABLE_METRICS_COLLECTION=true
METRICS_RETENTION_DAYS=90
HEALTH_CHECK_INTERVAL_SECONDS=30

# Notification Configuration
SMTP_HOST=smtp.hotel-ai-system.com
SMTP_PORT=587
SMTP_USER=notifications@hotel-ai-system.com
SMTP_PASSWORD=smtp-password
SMTP_TLS=true
```

### Development Environment Variables

Create a `.env.development` file:

```bash
# Application Configuration
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

# Database Configuration (Development)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=dev-password
NEO4J_DATABASE=hotel_ai_dev

# Redis Configuration (Development)
REDIS_URL=redis://localhost:6379/0
REDIS_DB=0

# Admin API Configuration (Development)
ADMIN_API_KEY=admin-key-12345
ADMIN_RATE_LIMIT_PER_MINUTE=1000
ENABLE_ADMIN_AUDIT_LOGGING=true

# Security Configuration (Development)
SECRET_KEY=dev-secret-key
ENABLE_HTTPS=false
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
```

## Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app
USER app

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Start application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose for Production

Create `docker-compose.production.yml`:

```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
      - NEO4J_URI=bolt://neo4j:${NEO4J_PASSWORD}@neo4j:7687
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - neo4j
      - redis
    restart: unless-stopped
    volumes:
      - ./logs:/app/logs
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '1.0'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 1G

  neo4j:
    image: neo4j:5.15-community
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=neo4j/${NEO4J_PASSWORD}
      - NEO4J_PLUGINS=["apoc"]
      - NEO4J_dbms_security_procedures_unrestricted=apoc.*
    volumes:
      - neo4j_data:/data
      - neo4j_logs:/logs
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G

  redis:
    image: redis:7.2-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - app
    restart: unless-stopped

volumes:
  neo4j_data:
  neo4j_logs:
  redis_data:
  ssl:
  logs:
```

### Docker Compose Development

Create `docker-compose.development.yml`:

```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=development
      - DEBUG=true
      - NEO4J_URI=bolt://neo4j:dev-password@neo4j:7687
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - neo4j
      - redis
    volumes:
      - .:/app
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

  neo4j:
    image: neo4j:5.15-community
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=neo4j/dev-password
    volumes:
      - neo4j_dev_data:/data

  redis:
    image: redis:7.2-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_dev_data:/data

volumes:
  neo4j_dev_data:
  redis_dev_data:
```

## Kubernetes Deployment

### Kubernetes Deployment Manifest

Create `k8s/deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hotel-ai-system
  labels:
    app: hotel-ai-system
spec:
  replicas: 3
  selector:
    matchLabels:
      app: hotel-ai-system
  template:
    metadata:
      labels:
        app: hotel-ai-system
    spec:
      containers:
      - name: app
        image: hotel-ai-system:2.0.0
        ports:
        - containerPort: 8000
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: NEO4J_URI
          valueFrom:
            secretKeyRef:
              name: neo4j-secret
              key: uri
        - name: ADMIN_API_KEY
          valueFrom:
            secretKeyRef:
              name: admin-secret
              key: api-key
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 2000m
            memory: 4Gi
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: hotel-ai-system-service
spec:
  selector:
    app: hotel-ai-system
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

### Kubernetes Secrets

Create `k8s/secrets.yaml`:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: neo4j-secret
type: Opaque
data:
  uri: Ym9sdDovL25vam5OnNlb3JwYXNzd29yZC05Yjc4NTc3ODI3YjhkNjU4ZDE4  # base64 encoded
---
apiVersion: v1
kind: Secret
metadata:
  name: admin-secret
type: Opaque
data:
  api-key: cHJvZC1hZG1taW5leS1RleS1LXRlc3JhZC1R5LWNoYW5nZS1M= # base64 encoded
```

## Deployment Steps

### Step 1: Environment Setup

1. **Clone Repository**
```bash
git clone https://github.com/your-org/hotel-ai-system.git
cd hotel-ai-system
```

2. **Configure Environment**
```bash
# Copy environment template
cp .env.production.example .env.production

# Edit production configuration
nano .env.production
```

3. **Install Dependencies**
```bash
# Python dependencies
pip install -r requirements.txt

# System dependencies (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install -y python3-dev python3-pip redis-tools
```

### Step 2: Database Setup

1. **Install Neo4j**
```bash
# Ubuntu/Debian
wget -O - https://debian.neo4j.com/neotechnology/neolabs/5.15/n/neolabs-5.15.deb
sudo dpkg -i neolabs-5.15.deb

# Start Neo4j
sudo systemctl start neo4j
sudo systemctl enable neo4j
```

2. **Configure Neo4j**
```bash
# Edit configuration
sudo nano /etc/neo4j/neo4j.conf

# Key settings to verify
dbms.default_database=hotel_ai_db
dbms.security.procedures.unrestricted=apoc.*
dbms.memory.heap.initial_size=512m
dbms.memory.heap.max_size=2G
```

3. **Create Database**
```bash
# Connect to Neo4j and create database
cypher-shell -u neo4j -p password
CREATE DATABASE hotel_ai_db;
:exit
```

### Step 3: Redis Setup

1. **Install Redis**
```bash
# Ubuntu/Debian
sudo apt-get install redis-server

# Start Redis
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

2. **Configure Redis**
```bash
# Edit configuration
sudo nano /etc/redis/redis.conf

# Key settings to verify
maxmemory 512mb
save 900 1 300 10 60 10000
```

### Step 4: Application Deployment

#### Option A: Docker Deployment (Recommended)

1. **Build and Start**
```bash
# Build image
docker build -t hotel-ai-system:2.0.0 .

# Start with docker compose (production)
docker-compose -f docker-compose.production.yml up -d

# Verify deployment
docker-compose -f docker-compose.production.yml ps
docker-compose -f docker-compose.production.yml logs app
```

2. **Verify Services**
```bash
# Check application health
curl http://localhost:8000/health

# Check admin API
curl -H "X-Admin-API-Key: $ADMIN_API_KEY" http://localhost:8000/admin/agents/health

# Check database connection
docker exec -it hotel-ai-system_neo4j_1 cypher-shell -u neo4j -p $NEO4J_PASSWORD "MATCH (n) RETURN count(n)"
```

#### Option B: Direct Python Deployment

1. **Install Application**
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

2. **Configure Application**
```bash
# Set environment variables
export ENVIRONMENT=production
export ADMIN_API_KEY=$ADMIN_API_KEY
export NEO4J_URI=$NEO4J_URI
export REDIS_URL=$REDIS_URL
```

3. **Start Application**
```bash
# Start with gunicorn (production)
pip install gunicorn
gunicorn main:app --bind 0.0.0.0:8000 --workers 4 --worker-class uvicorn.workers.UvicornWorker
```

#### Option C: Kubernetes Deployment

1. **Apply Kubernetes Manifests**
```bash
# Create namespace
kubectl create namespace hotel-ai-system

# Apply secrets
kubectl apply -f k8s/secrets.yaml -n hotel-ai-system

# Apply deployment
kubectl apply -f k8s/deployment.yaml -n hotel-ai-system

# Expose service
kubectl expose deployment hotel-ai-system --type=LoadBalancer --port=80 --target-port=8000 -n hotel-ai-system
```

2. **Verify Deployment**
```bash
# Check pods
kubectl get pods -n hotel-ai-system

# Check services
kubectl get services -n hotel-ai-system

# Check logs
kubectl logs -f deployment/hotel-ai-system -n hotel-ai-system
```

### Step 5: SSL/TLS Configuration

#### Option A: Let's Encrypt (Recommended)

1. **Install Certbot**
```bash
sudo apt-get install certbot python3-certbot-nginx
```

2. **Generate Certificate**
```bash
sudo certbot --nginx -d api.hotel-ai-system.com --email admin@hotel-ai-system.com --agree-tos --non-interactive
```

3. **Configure Nginx with SSL**
```bash
# Update nginx configuration to use SSL certificates
sudo nano /etc/nginx/sites-available/hotel-ai-system
```

#### Option B: Self-Signed Certificate

1. **Generate Certificate**
```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout server.key -out server.crt
```

2. **Configure Application**
```bash
# Update environment
export SSL_CERT_PATH=/path/to/server.crt
export SSL_KEY_PATH=/path/to/server.key
```

## Monitoring & Logging

### Application Logging

Configure production logging:

```python
# In main.py
import logging
from logging.handlers import RotatingFileHandler

# Production logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler('logs/app.log', maxBytes=10485760, backupCount=5),
        logging.StreamHandler()
    ]
)
```

### Health Checks

Implement comprehensive health monitoring:

```python
# In api/monitoring/health.py
async def comprehensive_health_check():
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {},
        "metrics": {}
    }
    
    # Check database
    try:
        await neo4j_manager.get_session().run("RETURN 1")
        health_status["services"]["database"] = "healthy"
    except Exception as e:
        health_status["services"]["database"] = f"unhealthy: {e}"
    
    # Check Redis
    try:
        await redis_manager.ping()
        health_status["services"]["redis"] = "healthy"
    except Exception as e:
        health_status["services"]["redis"] = f"unhealthy: {e}"
    
    return health_status
```

### Performance Monitoring

Set up metrics collection:

```python
# Application metrics
from prometheus_client import Counter, Histogram, generate_latest

REQUEST_COUNT = Counter('hotel_ai_requests_total', 'Total requests', ['method', 'endpoint'])
REQUEST_DURATION = Histogram('hotel_ai_request_duration_seconds', 'Request duration')
ACTIVE_AGENTS = Gauge('hotel_ai_active_agents', 'Currently active agents')

# In API endpoints
REQUEST_COUNT.labels(method='POST', endpoint='/admin/agents/').inc()
REQUEST_DURATION.observe(response_time)
```

## Security Configuration

### Production Security Checklist

- [ ] Change default admin API key
- [ ] Enable HTTPS with valid SSL certificate
- [ ] Configure firewall rules
- [ ] Set up intrusion detection
- [ ] Enable audit logging
- [ ] Configure rate limiting
- [ ] Set up log monitoring and alerts
- [ ] Regular security updates
- [ ] Backup and recovery procedures

### Security Headers

Configure Nginx with security headers:

```nginx
server {
    listen 443 ssl;
    server_name api.hotel-ai-system.com;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains";
    add_header Content-Security-Policy "default-src 'self'";
    
    # SSL configuration
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
}
```

## Backup & Recovery

### Database Backup

Set up automated Neo4j backups:

```bash
# Create backup script
cat > backup-neo4j.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/neo4j"
mkdir -p $BACKUP_DIR

# Create backup
neo4j-admin dump --database=hotel_ai_db --to=$BACKUP_DIR/backup_$DATE

# Compress backup
gzip $BACKUP_DIR/backup_$DATE

# Cleanup old backups (keep last 7 days)
find $BACKUP_DIR -name "backup_*.gz" -mtime +7 -delete
EOF

chmod +x backup-neo4j.sh
```

### Application Backup

Set up configuration and data backup:

```bash
# Create application backup script
cat > backup-application.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/application"
mkdir -p $BACKUP_DIR

# Backup environment files
cp .env.production $BACKUP_DIR/env_$DATE
cp -r logs $BACKUP_DIR/logs_$DATE

# Backup application data
tar -czf $BACKUP_DIR/app_data_$DATE.tar.gz logs/
EOF

chmod +x backup-application.sh
```

### Recovery Procedures

Document recovery steps:

```markdown
## System Recovery Guide

### Database Recovery
1. Stop application services
2. Restore Neo4j backup
3. Verify data integrity
4. Restart services
5. Validate functionality

### Application Recovery
1. Restore configuration files
2. Deploy application code
3. Restore logs
4. Restart services
5. Monitor for issues

### Emergency Procedures
1. Switch to backup system
2. Notify stakeholders
3. Document incident
4. Investigate root cause
5. Implement preventive measures
```

## Troubleshooting

### Common Deployment Issues

#### Database Connection Issues
```bash
# Check Neo4j status
sudo systemctl status neo4j

# Check network connectivity
telnet localhost 7687

# Check logs
sudo journalctl -u neo4j -f
```

#### Application Startup Issues
```bash
# Check Python dependencies
pip list | grep hotel-ai

# Check environment variables
env | grep HOTEL_AI

# Check application logs
tail -f logs/app.log
```

#### Performance Issues
```bash
# Check system resources
top
htop
df -h

# Check database performance
docker stats neo4j_container

# Check Redis performance
redis-cli info stats
```

### Port Configuration

Ensure required ports are open:

```bash
# Firewall configuration
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw allow 7687/tcp # Neo4j Bolt
sudo ufw allow 7474/tcp # Neo4j HTTP
sudo ufw allow 6379/tcp # Redis
sudo ufw enable
```

## Scaling & Load Balancing

### Horizontal Scaling

Deploy multiple application instances:

```yaml
# docker-compose.production.yml scaling
services:
  app:
    build: .
    deploy:
      replicas: 5  # Scale to 5 instances
    environment:
      - ENVIRONMENT=production
```

### Load Balancer Configuration

Configure HAProxy or Nginx load balancer:

```nginx
upstream hotel_ai_backend {
    server app1:8000;
    server app2:8000;
    server app3:8000;
}

server {
    listen 80;
    server_name api.hotel-ai-system.com;
    
    location / {
        proxy_pass http://hotel_ai_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Verification & Testing

### Pre-Production Checklist

- [ ] All environment variables configured
- [ ] Database connectivity verified
- [ ] Redis connectivity verified
- [ ] SSL certificates installed and valid
- [ ] Health checks passing
- [ ] Load testing completed
- [ ] Security testing completed
- [ ] Backup procedures tested
- [ ] Monitoring configured
- [ ] Documentation updated

### Post-Deployment Verification

```bash
# Health check
curl https://api.hotel-ai-system.com/health

# Admin API test
curl -H "X-Admin-API-Key: $ADMIN_API_KEY" \
     https://api.hotel-ai-system.com/admin/agents/health

# Load test
ab -n 1000 -c 10 https://api.hotel-ai-system.com/admin/agents/
```

---

*This deployment guide provides comprehensive instructions for deploying the Hotel AI Management System with admin controller functionality in production environments.*