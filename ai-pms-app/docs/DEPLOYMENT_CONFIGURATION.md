# AI-PMS-App Deployment & Configuration Specification

## Overview
This document provides comprehensive deployment guidelines, configuration specifications, and operational procedures for the Advanced Reservation Management Tool.

---

## 1. System Requirements

### 1.1 Hardware Requirements

**Minimum Configuration (Development/Testing)**:
- **CPU**: 4 cores
- **RAM**: 8 GB
- **Storage**: 20 GB SSD
- **Network**: 100 Mbps

**Production Configuration (Small Hotel)**:
- **CPU**: 8 cores
- **RAM**: 16 GB
- **Storage**: 100 GB SSD
- **Network**: 1 Gbps

**Enterprise Configuration (Large Hotel/Chain)**:
- **CPU**: 16+ cores
- **RAM**: 32+ GB
- **Storage**: 500 GB+ SSD (NVMe preferred)
- **Network**: 10 Gbps

---

### 1.2 Software Requirements

**Operating System**:
- Ubuntu 20.04 LTS or later
- Debian 11 or later
- RHEL 8 or later
- macOS 12+ (development only)

**Runtime Dependencies**:
- Python 3.10 or later
- Node.js 18+ (for frontend, if applicable)
- Docker 20.10+ (for containerized deployment)
- Kubernetes 1.24+ (for orchestrated deployment)

**Database Systems**:
- Neo4j 5.0+ (knowledge graph, workflow state)
- SQLite 3.35+ (development) OR PostgreSQL 14+ (production)
- Redis 7.0+ (caching layer)

---

## 2. Installation

### 2.1 Local Development Setup

**Step 1: Clone Repository**
```bash
git clone https://github.com/your-org/ai-pms-app.git
cd ai-pms-app
```

**Step 2: Create Virtual Environment**
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

**Step 3: Install Dependencies**
```bash
pip install -r requirements.txt
```

**Step 4: Configure Environment**
```bash
cp .env.example .env
# Edit .env file with your configuration
```

**Step 5: Initialize Database**
```bash
python scripts/init_database.py
```

**Step 6: Run Application**
```bash
python main.py
```

---

### 2.2 Docker Deployment

**Step 1: Build Docker Image**
```bash
docker build -t ai-pms-app:latest .
```

**Step 2: Run with Docker Compose**
```bash
docker-compose up -d
```

**Docker Compose Configuration**:
```yaml
version: '3.8'

services:
  app:
    image: ai-pms-app:latest
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/aipms
      - REDIS_URL=redis://redis:6379/0
      - NEO4J_URI=bolt://neo4j:7687
    depends_on:
      - db
      - redis
      - neo4j
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs

  db:
    image: postgres:14-alpine
    environment:
      - POSTGRES_DB=aipms
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

  neo4j:
    image: neo4j:5-community
    environment:
      - NEO4J_AUTH=neo4j/password
    ports:
      - "7474:7474"
      - "7687:7687"
    volumes:
      - neo4j_data:/data

volumes:
  postgres_data:
  redis_data:
  neo4j_data:
```

---

### 2.3 Kubernetes Deployment

**Deployment Manifest** (`k8s/deployment.yaml`):
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-pms-app
  namespace: hotel-management
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-pms-app
  template:
    metadata:
      labels:
        app: ai-pms-app
    spec:
      containers:
      - name: app
        image: ai-pms-app:v1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: url
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

**Service Manifest** (`k8s/service.yaml`):
```yaml
apiVersion: v1
kind: Service
metadata:
  name: ai-pms-app-service
  namespace: hotel-management
spec:
  selector:
    app: ai-pms-app
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

---

## 3. Configuration

### 3.1 Environment Variables

**Core Configuration**:
```bash
# Application
APP_ENV=production
APP_DEBUG=false
APP_PORT=8000
APP_HOST=0.0.0.0

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/aipms
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis Cache
REDIS_URL=redis://localhost:6379/0
REDIS_CACHE_TTL=300

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# ERP Integration
ERP_SYSTEM=tryton  # or erpnext
ERP_URL=http://erp.example.com
ERP_API_KEY=your_api_key
ERP_DATABASE=hotel_db

# Security
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
JWT_EXPIRATION=3600

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/var/log/ai-pms-app/app.log

# Performance
ASYNC_POOL_SIZE=100
REQUEST_TIMEOUT=30
ENABLE_CACHING=true

# Features
ENABLE_ANALYTICS=true
ENABLE_PREDICTIVE_INSIGHTS=true
ENABLE_DYNAMIC_PRICING=true
```

---

### 3.2 Service Configuration Files

**Group Reservation Service** (`config/group_reservation.yaml`):
```yaml
service:
  name: group_reservation
  cache_ttl: 300
  max_block_size: 500
  default_release_days: 30

block_policies:
  corporate:
    minimum_rooms: 10
    maximum_rooms: 500
    default_commission: 10.0
    payment_terms: ["direct_bill", "credit_card"]
  
  conference:
    minimum_rooms: 20
    maximum_rooms: 1000
    default_commission: 15.0
    payment_terms: ["direct_bill", "deposit"]

  wedding:
    minimum_rooms: 5
    maximum_rooms: 100
    default_commission: 0.0
    payment_terms: ["deposit", "full_payment"]

validation:
  require_contact_email: true
  require_contact_phone: true
  min_lead_time_days: 7
  max_advance_booking_days: 365
```

---

**Inventory Control Service** (`config/inventory_control.yaml`):
```yaml
service:
  name: inventory_control
  cache_ttl: 300
  sync_interval: 900  # 15 minutes

overbooking:
  default_strategy: percentage
  percentage_limit: 10.0
  fixed_limit: 2
  no_show_baseline: 5.0
  enable_dynamic: true

room_types:
  standard:
    total_rooms: 100
    minimum_sellable: 5
    stop_sell_threshold: 2
    overbooking_limit: 10
  
  deluxe:
    total_rooms: 50
    minimum_sellable: 3
    stop_sell_threshold: 1
    overbooking_limit: 5
  
  suite:
    total_rooms: 20
    minimum_sellable: 2
    stop_sell_threshold: 0
    overbooking_limit: 2

channels:
  ota:
    allocation_percentage: 40
    priority: 2
  
  gds:
    allocation_percentage: 30
    priority: 3
  
  direct:
    allocation_percentage: 30
    priority: 1
```

---

### 3.3 Workflow Configuration

**Workflow Tasks** (`workflows/workflow_tasks.yaml`):
See [Workflow Integration Specification](./WORKFLOW_INTEGRATION.md) for complete task definitions.

---

## 4. Security Configuration

### 4.1 Authentication

**JWT Configuration**:
```python
# config/security.py
JWT_CONFIG = {
    "secret_key": os.getenv("JWT_SECRET_KEY"),
    "algorithm": "HS256",
    "expiration_seconds": 3600,
    "refresh_token_expiration_days": 30
}
```

**API Key Management**:
```python
API_KEYS = {
    "service_to_service": "api_key_hash_here",
    "external_integration": "api_key_hash_here"
}
```

---

### 4.2 Authorization (RBAC)

**Role Definitions**:
```yaml
roles:
  admin:
    permissions:
      - "*"  # All permissions
  
  reservation_manager:
    permissions:
      - "reservations:read"
      - "reservations:write"
      - "blocks:read"
      - "blocks:write"
      - "inventory:read"
  
  front_desk:
    permissions:
      - "reservations:read"
      - "reservations:write"
      - "checkin:write"
      - "checkout:write"
      - "rooms:assign"
  
  analytics_viewer:
    permissions:
      - "analytics:read"
      - "reports:read"
```

---

### 4.3 Data Encryption

**At Rest**:
- Database encryption using PostgreSQL encryption
- File storage encryption (if applicable)
- Secrets stored in encrypted vault (HashiCorp Vault, AWS Secrets Manager)

**In Transit**:
- TLS 1.3 for all API communications
- Certificate management with Let's Encrypt
- Internal service mesh encryption (mTLS)

---

## 5. Performance Tuning

### 5.1 Database Optimization

**PostgreSQL Configuration**:
```sql
-- Connection pooling
max_connections = 200
shared_buffers = 4GB
effective_cache_size = 12GB
work_mem = 64MB
maintenance_work_mem = 512MB

-- Query optimization
random_page_cost = 1.1
effective_io_concurrency = 200
```

**Indexing Strategy**:
```sql
-- Critical indexes for performance
CREATE INDEX idx_reservations_dates ON reservations(checkin_date, checkout_date);
CREATE INDEX idx_blocks_dates ON business_blocks(checkin_date, checkout_date);
CREATE INDEX idx_inventory_room_type ON inventory_controls(room_type);
CREATE INDEX idx_rooming_list_block ON rooming_list(block_id);
```

---

### 5.2 Caching Strategy

**Redis Configuration**:
```conf
# Memory
maxmemory 2gb
maxmemory-policy allkeys-lru

# Persistence
save 900 1
save 300 10
save 60 10000

# Performance
tcp-backlog 511
timeout 0
tcp-keepalive 300
```

**Cache Keys Pattern**:
```python
CACHE_KEYS = {
    "inventory": "inv:{room_type}:{date_range}",
    "block": "block:{block_id}",
    "availability": "avail:{room_type}:{checkin}:{checkout}",
    "analytics": "analytics:{type}:{filters_hash}"
}
```

---

### 5.3 Application Tuning

**Async Pool Configuration**:
```python
# config/performance.py
ASYNC_CONFIG = {
    "pool_size": 100,
    "max_overflow": 20,
    "pool_timeout": 30,
    "pool_recycle": 3600
}
```

**Request Optimization**:
```python
# Enable response compression
ENABLE_GZIP = True
GZIP_MINIMUM_SIZE = 1024

# Rate limiting
RATE_LIMIT = {
    "default": "1000/hour",
    "burst": "100/minute"
}
```

---

## 6. Monitoring & Observability

### 6.1 Health Checks

**Endpoints**:
```python
# Health check endpoint
GET /health
Response: {
    "status": "healthy",
    "version": "1.0.0",
    "uptime_seconds": 12345
}

# Readiness check endpoint
GET /ready
Response: {
    "ready": true,
    "services": {
        "database": "connected",
        "redis": "connected",
        "neo4j": "connected"
    }
}
```

---

### 6.2 Metrics Collection

**Prometheus Metrics**:
```python
# Application metrics
http_requests_total
http_request_duration_seconds
workflow_executions_total
workflow_duration_seconds
cache_hits_total
cache_misses_total
inventory_sync_duration_seconds
block_creation_total
```

**Metrics Endpoint**:
```
GET /metrics
```

---

### 6.3 Logging

**Log Configuration** (`config/logging.yaml`):
```yaml
version: 1
formatters:
  json:
    format: '{"time":"%(asctime)s","level":"%(levelname)s","service":"%(name)s","message":"%(message)s"}'
  
handlers:
  console:
    class: logging.StreamHandler
    formatter: json
    stream: ext://sys.stdout
  
  file:
    class: logging.handlers.RotatingFileHandler
    formatter: json
    filename: /var/log/ai-pms-app/app.log
    maxBytes: 10485760  # 10MB
    backupCount: 10

loggers:
  group_reservation:
    level: INFO
    handlers: [console, file]
  
  inventory_control:
    level: INFO
    handlers: [console, file]

root:
  level: INFO
  handlers: [console, file]
```

---

### 6.4 Alerting

**Alert Rules** (Prometheus AlertManager):
```yaml
groups:
- name: ai-pms-app
  rules:
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
    for: 5m
    annotations:
      summary: "High error rate detected"
  
  - alert: DatabaseConnectionFailure
    expr: up{service="database"} == 0
    for: 1m
    annotations:
      summary: "Database connection lost"
  
  - alert: InventorySyncFailure
    expr: rate(inventory_sync_failures_total[10m]) > 0.1
    for: 5m
    annotations:
      summary: "Inventory sync failing"
```

---

## 7. Backup & Recovery

### 7.1 Backup Strategy

**Database Backups**:
```bash
# Daily full backup
0 2 * * * /usr/bin/pg_dump -U postgres aipms | gzip > /backups/aipms_$(date +\%Y\%m\%d).sql.gz

# Hourly incremental backup (WAL archiving)
archive_mode = on
archive_command = 'cp %p /backups/wal_archive/%f'
```

**Neo4j Backups**:
```bash
# Daily Neo4j backup
0 3 * * * neo4j-admin backup --backup-dir=/backups/neo4j --name=daily_backup
```

---

### 7.2 Disaster Recovery

**Recovery Time Objective (RTO)**: 1 hour
**Recovery Point Objective (RPO)**: 15 minutes

**Recovery Procedures**:
1. Restore database from latest backup
2. Apply WAL files for point-in-time recovery
3. Restore Redis cache (will rebuild automatically)
4. Restore Neo4j from backup
5. Verify data integrity
6. Resume operations

---

## 8. Scaling Strategies

### 8.1 Horizontal Scaling

**Load Balancer Configuration** (Nginx):
```nginx
upstream ai_pms_backend {
    least_conn;
    server app1.example.com:8000;
    server app2.example.com:8000;
    server app3.example.com:8000;
}

server {
    listen 80;
    server_name api.hotel.com;
    
    location / {
        proxy_pass http://ai_pms_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

### 8.2 Database Scaling

**Read Replicas**:
```python
# Database configuration with read replicas
DATABASES = {
    "write": {
        "url": "postgresql://write-master:5432/aipms"
    },
    "read": [
        {"url": "postgresql://read-replica-1:5432/aipms"},
        {"url": "postgresql://read-replica-2:5432/aipms"}
    ]
}
```

---

## 9. Maintenance Procedures

### 9.1 Regular Maintenance

**Daily**:
- Review application logs for errors
- Check system resource utilization
- Verify backup completion

**Weekly**:
- Review performance metrics
- Update dependencies (security patches)
- Clean old logs and temporary files

**Monthly**:
- Database maintenance (VACUUM, ANALYZE)
- Review and optimize slow queries
- Security audit and updates

---

### 9.2 Update Procedures

**Zero-Downtime Deployment**:
```bash
# 1. Deploy new version to subset of servers
kubectl set image deployment/ai-pms-app app=ai-pms-app:v1.1.0

# 2. Monitor health and errors
kubectl rollout status deployment/ai-pms-app

# 3. Rollback if issues detected
kubectl rollout undo deployment/ai-pms-app
```

---

## 10. Troubleshooting

### 10.1 Common Issues

**High Memory Usage**:
- Check for memory leaks in long-running processes
- Review cache size limits
- Verify database connection pooling

**Slow Response Times**:
- Check database query performance
- Verify cache hit rates
- Review network latency

**Integration Failures**:
- Verify ERP system connectivity
- Check API credentials
- Review rate limiting settings

---

### 10.2 Debug Mode

**Enable Debug Logging**:
```bash
export LOG_LEVEL=DEBUG
python main.py
```

**Database Query Logging**:
```python
# config/database.py
SQLALCHEMY_ECHO = True  # Logs all SQL queries
```

---

*Last Updated: 2026-02-06*
