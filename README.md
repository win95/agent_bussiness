# Hotel AI System

A comprehensive AI-powered hotel management system built with FastAPI, LangGraph, and Neo4j graph database. Features intelligent agent management, dynamic workflow execution, and real-time decision-making capabilities.

---

## Overview

The Hotel AI System has been refactored to use FalkorDB (a high-performance, OpenCypher-compatible graph database built on Redis) instead of Neo4j. The system now uses:

- **FalkorDB Graph Database**: OpenCypher-compatible graph store built on Redis
- **Agent Management**: UUID-based agent lifecycle management with fallback to in-memory simulation
- **Dynamic Workflows**: LangGraph-powered workflow orchestration for hotel operations
- **Real-time Processing**: Async operations with Redis caching (when available)
- **Graceful Degradation**: Fallback managers provide mock functionality when primary services unavailable

### Why FalkorDB?
- **Lower latency**: Built on Redis protocol, significantly faster for many workloads
- **Memory efficient**: More efficient memory usage than Neo4j  
- **OpenCypher compatible**: Most Cypher queries work with minimal changes
- **Simpler deployment**: Single container, no JVM dependencies

---

## Architecture

### Core Components
```
┌─────────────────────────────────────────────────────────────┐
│                 FastAPI Application Layer                    │
├─────────────────────────────────────────────────────────────┤
│  API Routes  │  Workflows  │  Unified Agent Manager  │     │
├─────────────────────────────────────────────────────────────┤
│        FalkorDB Manager (OpenCypher + Fallback)            │
├─────────────────────────────────────────────────────────────┤
│    FalkorDB (Redis-based)    │    In-Memory Fallback      │
└─────────────────────────────────────────────────────────────┘
```

### Key Features
- **Intelligent Agents**: AI-powered agents with capabilities and permissions
- **Dynamic Workflows**: Automated hotel operation workflows (reservations, check-in/out, etc.)
- **Graph Database**: Neo4j for complex relationship queries (optional)
- **Graceful Degradation**: Fallback to in-memory simulation when DB unavailable
- **Performance**: Redis caching, connection pooling, and query optimization
- **Security**: JWT authentication, role-based access control
- **Monitoring**: Real-time system health and performance metrics

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.12+ (backend)

### Setup Steps
```bash
# 1. Clone the repository
git clone https://github.com/your-org/hotel-ai-system.git
cd hotel-ai-system

# 2. Start all services
docker-compose -f docker-compose-dev.yml up --build

# 3. Wait for services to initialize (≈30 seconds)
# 4. Access the application
# API: http://localhost:8000
# Neo4j Browser: http://localhost:7474
```

### Verify Setup
```bash
# Check service health
curl http://localhost:8000/health

# View API documentation
open http://localhost:8000/docs

# Check Neo4j connection
curl http://localhost:8000/health/neo4j
```

---

## Documentation

### Core Documentation
- **[Agent Development Guide](docs/AGENTS.md)**: Complete agent system overview and development
- **[Agent Architecture](docs/AGENT_ARCHITECTURE.md)**: Detailed system architecture and component documentation
- **[Docker Setup](docs/DOCKER_SETUP.md)**: Development environment configuration
- **[Getting Started](docs/GETTING_STARTED.md)**: Quick start guide for new developers

### API Documentation
- **OpenAPI Documentation**: http://localhost:8000/docs (interactive)
- **ReDoc**: http://localhost:8000/redoc (alternative format)
- **Integration API**: `/api/integration/` endpoints for system integration

---

## Development

### Project Structure
```
hotel-ai-system/
├── ai-pms-app/                    # Main FastAPI application
│   ├── main.py                    # Application entry point
│   ├── core/                      # Core services
│   │   ├── config.py              # Configuration management
│   │   ├── neo4j_ogm.py          # Neo4j OGM implementation
│   │   ├── redis_manager.py       # Redis caching
│   │   ├── event_bus.py           # Event-driven architecture
│   │   ├── advanced_admin_auth.py # JWT authentication
│   │   ├── admin_config_manager.py# Configuration management
│   │   └── admin_monitoring.py    # System monitoring
│   ├── agents/                    # Agent management system
│   │   ├── unified_agent_manager.py  # Unified agent manager
│   │   ├── admin_agent_controller.py
│   │   └── admin_initializer.py
│   ├── workflows/                 # LangGraph workflow definitions
│   │   ├── dynamic/               # Dynamic workflow system
│   │   └── neo4j_checkpointer.py
│   ├── api/                       # API endpoints
│   │   ├── v1/                    # API v1 routes
│   │   ├── chat/                  # Chat API
│   │   ├── admin/                 # Admin API
│   │   └── tools/                 # Tools registry
│   ├── models/                    # Data models
│   ├── services/                  # Business logic services
│   ├── repositories/              # Data access layer
│   ├── tests/                     # Test suite
│   └── requirements.txt           # Python dependencies
├── docs/                          # Documentation
└── docker/                        # Docker configuration
```

### Key Technologies
- **Backend**: FastAPI, LangGraph, Neo4j, Redis, Pydantic
- **Database**: Neo4j 5.x with custom OGM
- **Infrastructure**: Docker, Docker Compose, Python 3.12

### Agent Management
```python
from agents.unified_agent_manager import unified_agent_manager

# Create a new agent
agent_id = await unified_agent_manager.create_agent(
    name="Housekeeping Agent",
    group_names=["housekeeping"],
    permissions=["room:read", "room:update"]
)

# Find available agents
agents = await unified_agent_manager.find_ready_agents(
    group="housekeeping", 
    limit=5
)
```

### Workflow Integration
```python
from workflows.dynamic.graph import dynamic_app

# Execute dynamic workflow
result = await dynamic_app.ainvoke(
    {
        "messages": [{"role": "user", "content": "Create reservation for guest John"}],
        "request_text": "Create reservation for guest John"
    }
)
```

---

## System Features

### Agent Capabilities
- **Multi-skill Support**: Agents can have multiple skills and permissions
- **Dynamic Assignment**: Real-time task assignment and status tracking
- **Team Organization**: Group-based agent management
- **Performance Monitoring**: Task completion metrics and efficiency tracking

### Workflow Types
- **Reservation Management**: Create, modify, cancel hotel reservations
- **Guest Services**: Check-in/out, room service requests
- **Housekeeping Coordination**: Room cleaning, maintenance scheduling
- **Inventory Management**: Supply tracking and automated reordering

### Integration Points
- **REST APIs**: Full OpenAI-compatible chat completion API
- **WebSockets**: Real-time status updates and notifications
- **Event Bus**: Async event publishing for system-wide coordination
- **Monitoring**: Comprehensive health checks and performance metrics

---

## Performance & Monitoring

### System Health
```bash
# Overall system health
curl http://localhost:8000/health

# Component-specific health
curl http://localhost:8000/health/detailed
```

### Metrics Available
- Agent status distribution and trends
- Workflow execution success rates
- Database query performance
- Redis cache hit rates
- API response times and error rates

### Monitoring Dashboard
Access the API endpoints for:
- Real-time agent status via `/api/agents/status`
- Workflow execution monitoring via `/api/workflows`
- System performance metrics via `/api/analytics`
- Service health indicators via `/health`

---

## Security

### Authentication
- JWT token-based authentication
- Role-based access control (RBAC)
- API key management for external integrations
- Secure session management with Redis

### Data Protection
- Neo4j authentication with username/password
- Environment-based configuration management
- Input validation and sanitization
- Audit logging for all sensitive operations

---

## Configuration

### Environment Variables
Key configuration options in `.env`:
```bash
# Database Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=hotel_ai_password_2024

# Performance Settings
REDIS_URL=redis://localhost:6379/0
NEO4J_OGM_ENABLED=true
HYBRID_GRAPH_SERVICE=true

# Application Settings
DEBUG=true
LOG_LEVEL=INFO
```

### Development vs Production
- **Development**: Hot reload, debug logs, local database
- **Production**: Optimized builds, structured logging, external database

---

## Testing

### Test Suite
```bash
# Run all tests
pytest ai-pms-app/tests/ -v

# Run specific test categories
pytest ai-pms-app/tests/integration/ -v       # Integration tests
pytest ai-pms-app/tests/unit/ -v              # Unit tests
pytest ai-pms-app/tests/security/ -v          # Security tests

# Run with coverage
pytest ai-pms-app/tests/ --cov=ai-pms-app --cov-report=html
```

### Test Coverage
- Agent lifecycle management
- Workflow execution paths
- Database operations and queries
- API endpoint functionality
- Error handling and edge cases

---

## Deployment

### Development Environment
```bash
# Start development stack
docker-compose -f docker-compose-dev.yml up --build

# Access services
# API: http://localhost:8000
# Neo4j Browser: http://localhost:7474
# Redis Commander: http://localhost:8081
```

### Production Considerations
- Use production Docker Compose configuration
- Configure external Neo4j cluster
- Set up Redis clustering for high availability
- Configure reverse proxy (nginx) with SSL
- Implement monitoring and alerting

---

## Migration Notes

### Recent Changes (v2.0)
- **ERP Removal**: Complete elimination of ERP system dependencies
- **Agent Simplification**: UUID-based identification with OGM
- **Architecture Update**: Modern graph-based agent management
- **Performance Improvements**: Optimized queries and caching strategy

### Upgrade Path
1. **Backup existing data** (if applicable)
2. **Update environment variables** for new configuration
3. **Run database migrations** (automatic with OGM)
4. **Update integration code** to use new agent manager
5. **Test and validate** all functionality

---

## Contributing

### Development Workflow
1. Fork the repository
2. Create feature branch (`git checkout -b feature-name`)
3. Implement and test changes
4. Ensure all tests pass
5. Submit pull request with description

### Code Quality Standards
- Follow existing code style and conventions
- Add appropriate tests for new functionality
- Update documentation for API changes
- Ensure type hints and proper error handling

### Getting Help
- **Documentation**: Check [docs/](docs/) for detailed guides
- **Issues**: Report bugs and feature requests in GitHub Issues
- **Discussions**: Use GitHub Discussions for questions and ideas

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Related Resources

- **[Agent Architecture](docs/AGENT_ARCHITECTURE.md)**: Detailed system documentation
- **[Database Schema](docs/DATABASE_SCHEMA.md)**: Neo4j graph structure and queries
- **[Docker Setup](docs/DOCKER_SETUP.md)**: Development environment configuration
- **[API Documentation](http://localhost:8000/docs)**: Interactive OpenAPI reference

---

**Version**: 2.0.0 (Post-ERP Architecture)  
**Last Updated**: February 2026  
**Status**: Production Ready
