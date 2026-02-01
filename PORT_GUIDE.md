# Hotel AI - Port Exposition Guide

## Internal Network Services (Docker Network: ai_pms_network)

### Main Services
| Service | Internal Ports | External Ports | Network Aliases | Purpose |
|---------|---------------|---------------|-----------------|---------|
| **AI App** | 8000, 5678 | 8000, 5678 | ai-app, api.hotel-ai.local | FastAPI + Debug |
| **Neo4j** | 7474, 7687 | 7474, 7687 | neo4j, db.hotel-ai.local | Web UI + Bolt |
| **Redis** | 6379 | 6379 | redis, cache.hotel-ai.local | Cache/Queue |

### Development Services  
| Service | External Port | Purpose |
|---------|---------------|---------|
| Redis Commander | 8081 | Redis GUI |
| Frontend Dev | 3000 | React Dev Server |

## Access URLs

### Internal (Docker Network)
```bash
# AI App API
http://ai-app:8000
http://api.hotel-ai.local:8000

# Neo4j Database
neo4j://neo4j:7687
http://db.hotel-ai.local:7474

# Redis Cache
redis://redis:6379
redis://cache.hotel-ai.local:6379
```

### External (Host Machine)
```bash
# AI Application
http://localhost:8000          # FastAPI Docs
http://localhost:8000/docs      # Interactive API
http://localhost:5678          # Debug Port (dev)

# Neo4j Database  
http://localhost:7474          # Web Interface
neo4j://localhost:7687       # Bolt Protocol

# Redis
redis://localhost:6379         # CLI/Client
http://localhost:8081          # Redis Commander GUI

# Frontend Development
http://localhost:3000          # React Dev Server
```

## Network Configuration
- **Network Name**: ai_pms_network  
- **Subnet**: 172.20.0.0/16
- **Gateway**: 172.20.0.1
- **Driver**: bridge

## Service Discovery
Services can communicate using:
- Container names (ai-app, neo4j, redis)
- Network aliases (api.hotel-ai.local, db.hotel-ai.local, cache.hotel-ai.local)
- IP addresses in 172.20.0.0/16 range

## Health Checks
All services include health checks:
- **AI App**: HTTP GET /health
- **Neo4j**: Cypher query test
- **Redis**: PING command