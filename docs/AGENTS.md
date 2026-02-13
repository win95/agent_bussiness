# AGENTS.md - Hotel AI System Development Guide

This file contains essential information for agentic coding agents working in the Hotel AI repository.

## Project Overview

Hotel AI is a FastAPI + LangGraph dynamic workflow system for hotel operations. It features Neo4j-based agent management with event-driven architecture and provides AI-powered task automation, agent lifecycle management, and real-time workflow execution.

## Agent Architecture Overview

### Core Components
- **UnifiedAgentManager** (`agents/unified_agent_manager.py`): Central agent lifecycle management
- **AdminAgentController** (`agents/admin_agent_controller.py`): Agent CRUD operations and task assignment
- **AdminInitializer** (`agents/admin_initializer.py`): Agent initialization and setup
- **HybridGraphService** (`core/hybrid_graph_service.py`): Neo4j + OGM integration layer
- **Neo4j OGM** (`core/neo4j_ogm.py`): Object-Graph-Mapper for database operations
- **EventBus**: Agent state change notifications and task assignment events

### Admin System Components
- **AdvancedAdminAuth** (`core/advanced_admin_auth.py`): JWT authentication and authorization
- **AdminConfigManager** (`core/admin_config_manager.py`): Configuration management
- **AdminMonitoring** (`core/admin_monitoring.py`): System health and metrics

### Agent Data Model
```python
# Core Agent fields (Post-ERP cleanup)
- id: str (UUID-based, unique)
- name: str (display name)
- status: str (ready, busy, offline)
- group_names: List[str] (team memberships)
- permissions: List[str] (access control)
- current_task_id: Optional[str] (active assignment)
```

### Key Improvements
- **Removed ERP coupling**: Agents identified by internal UUID only
- **Simplified creation**: No ERP parameters needed
- **Cleaner queries**: Direct Neo4j OGM operations
- **Better performance**: Optimized indexes and caching

## Build & Development Commands

### Docker Development
```bash
# Start all services in development mode
docker-compose -f docker-compose-dev.yml up --build

# Start specific services
docker-compose up ai-app ai-db redis

# View logs
docker-compose logs -f ai-app
```

### Local Development
```bash
# Navigate to app directory
cd ai-pms-app

# Install dependencies
pip install -r requirements.txt

# Run FastAPI development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Database initialization (Neo4j)
# Neo4j handles schema automatically via Neo4jCheckpointSaver and Neo4jAgentManager
# No manual migrations needed
```

### Testing
```bash
# Run all tests
pytest ai-pms-app/tests/ -v

# Run specific test directories
pytest ai-pms-app/tests/integration/ -v
pytest ai-pms-app/tests/unit/ -v
pytest ai-pms-app/tests/security/ -v

# Run with coverage
pytest ai-pms-app/tests/ --cov=ai-pms-app --cov-report=html
```

### Linting & Code Quality
```bash
# Install linting tools
pip install ruff black isort mypy

# Run ruff (linter + formatter)
ruff check ai-pms-app/
ruff format ai-pms-app/

# Sort imports
isort ai-pms-app/

# Type checking
mypy ai-pms-app/ --ignore-missing-imports
```

## Code Architecture

### Core Structure
```
ai-pms-app/
├── main.py                      # FastAPI application entry point
├── core/
│   ├── config.py               # Pydantic settings management
│   ├── security.py             # Authentication utilities
│   ├── neo4j_ogm.py            # Neo4j OGM implementation
│   ├── redis_manager.py        # Redis caching & pub/sub
│   ├── event_bus.py            # Event-driven architecture
│   ├── admin_auth.py           # Basic admin authentication
│   ├── advanced_admin_auth.py  # JWT authentication
│   ├── admin_config_manager.py # Configuration management
│   ├── admin_monitoring.py     # System monitoring
│   ├── hybrid_graph_service.py # Neo4j integration layer
│   ├── api_key_manager.py      # API key management
│   ├── vault_client.py         # Secrets management
│   ├── audit.py                # Audit logging
│   ├── websocket_manager.py    # WebSocket connections
│   ├── graphiti_*.py           # Graphiti (RAG) components
│   ├── confirmation/           # Confirmation system
│   └── neo4j_db/               # Neo4j database layer
├── agents/
│   ├── unified_agent_manager.py   # Central agent management
│   ├── admin_agent_controller.py  # Agent CRUD operations
│   ├── admin_initializer.py       # Agent initialization
│   └── __init__.py
├── workflows/
│   ├── dynamic/
│   │   ├── graph.py            # Main LangGraph definition
│   │   ├── state.py            # TypedDict state definition
│   │   ├── dispatcher.py       # Request analysis & parallel execution
│   │   ├── execute_task.py     # Task execution logic
│   │   ├── nodes.py            # Workflow nodes
│   │   ├── validate.py         # Input validation
│   │   └── rules/              # Rule-based workflows
│   ├── neo4j_checkpointer.py   # LangGraph Neo4j checkpointer
│   └── knowledge_graph_workflow.py
├── api/
│   ├── v1/
│   │   ├── staff/             # Staff API endpoints
│   │   └── tools/              # Tools API endpoints
│   ├── chat/                  # Chat API endpoints
│   ├── admin/                 # Admin API endpoints
│   ├── tools/                 # Tools registry
│   ├── middleware/            # API middleware
│   └── streaming/             # SSE streaming
├── models/
│   ├── domain/
│   │   ├── agent.py           # Agent domain model
│   │   ├── staff_agent.py     # Staff agent model
│   │   └── admin_agent.py     # Admin agent model
│   ├── core/
│   │   ├── guest/             # Guest models
│   │   ├── room/              # Room models
│   │   └── staff/             # Staff models
│   ├── configuration/         # Configuration models
│   ├── workflow/              # Workflow models
│   └── analytics/             # Analytics models
├── services/
│   ├── reservations/           # Reservation services
│   ├── rooms/                 # Room management services
│   ├── pricing/               # Pricing services
│   ├── inventory/             # Inventory services
│   └── base/                  # Base service classes
├── repositories/              # Data access layer
├── shared/                    # Shared utilities
├── guest/                     # Guest journey & analytics
├── saga/                      # Saga pattern implementation
├── knowledge/                 # Knowledge base
├── knowledge_graph/           # Knowledge graph utilities
├── tests/
│   ├── integration/           # Integration tests
│   ├── unit/                  # Unit tests
│   ├── security/              # Security tests
│   ├── performance/           # Performance tests
│   └── chat/                  # Chat tests
└── templates/                 # YAML templates
```

## Code Style Guidelines

### Import Organization
```python
# Standard library imports first
import os
from datetime import datetime
from typing import List, Dict, Optional
from uuid import uuid4

# Third-party imports
from fastapi import FastAPI
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
from neo4j import AsyncGraphDatabase

# Local imports - use absolute imports from ai-pms-app root
from core.config import settings
from agents.unified_agent_manager import unified_agent_manager
from workflows.dynamic.state import DynamicWorkflowState
```

### Type Hints
- Use type hints consistently throughout the codebase
- Prefer `Optional[T]` over `Union[T, None]`
- Use `TypedDict` for state objects in LangGraph workflows
- Use `Annotated` for complex field types in state

```python
from typing import TypedDict, Annotated, Optional, List, Dict, Any
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

class DynamicWorkflowState(TypedDict):
    messages: Annotated[List[AnyMessage], add_messages]
    request_text: str
    assigned_agent_id: Optional[str]
```

### Naming Conventions
- **Classes**: PascalCase (e.g., `AgentManager`, `DynamicWorkflowState`)
- **Functions/Variables**: snake_case (e.g., `assign_agent_to_task`, `workflow_status`)
- **Constants**: UPPER_SNAKE_CASE (e.g., `NEO4J_URI`, `DEFAULT_TIMEOUT`)
- **Private methods**: prefix with underscore (e.g., `_validate_input`)
- **Database models**: PascalCase (e.g., `AIAgent`, `ChatHistory`)

### Error Handling
```python
# Use proper exception handling with logging
import logging

logger = logging.getLogger(__name__)

async def assign_agent(self, agent_id: str) -> bool:
    try:
        await self.set_agent_status(agent_id, "busy")
        return True
    except ValueError as e:
        logger.error(f"Invalid agent status: {e}")
        raise
    except Exception as e:
        logger.error(f"Failed to assign agent {agent_id}: {e}")
        return False
```

### Async/Await Patterns
- All database operations must be async
- Use `async with` for database sessions
- FastAPI endpoints should be async

```python
async def find_ready_agents(self, group: str, limit: int = 5) -> List[Dict]:
    async with neo4j_driver.session() as session:
        result = await session.run("""
            MATCH (a:Agent {status: 'ready'})
            WHERE $group IN a.group_names
            RETURN a LIMIT $limit
        """, group=group, limit=limit)
        return [dict(record) async for record in result]
```

### Configuration Management
- Use Pydantic BaseSettings for all configuration
- Environment variables should be UPPER_SNAKE_CASE
- Provide sensible defaults in settings class

```python
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    APP_NAME: str = "Hotel AI System"
    DEBUG: bool = False
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_DATABASE: str = "neo4j"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

## Database Patterns

### Neo4j OGM Usage
- Use OGM manager from `core.neo4j_ogm`
- Access through hybrid graph service for optimal performance

```python
from core.neo4j_ogm import neo4j_ogm_manager as neo4j_manager
from core.hybrid_graph_service import hybrid_graph_service

async def update_agent_status(agent_id: str, status: str):
    async with neo4j_manager.get_session() as session:
        await session.run("""
            MATCH (a:Agent {id: $agent_id})
            SET a.status = $status, a.updated_at = datetime()
        """, agent_id=agent_id, status=status)
```

### Node Models
```python
from typing import List, Optional
from pydantic import BaseModel

class Agent(BaseModel):
    id: str
    name: Optional[str] = None
    status: str = "ready"
    group_names: List[str] = []
    permissions: List[str] = []
    current_task_id: Optional[str] = None
    
    class Config:
        from_attributes = True
```

## LangGraph Workflow Patterns

### State Definition
- Use `TypedDict` for state objects
- Include `messages` field with `add_messages` annotation
- Add timestamps for audit trails

### Node Functions
- Accept state as parameter and return updated state
- Use descriptive function names
- Add proper logging

```python
async def execute_task(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Execute the assigned task and update state"""
    logger.info(f"Executing task for thread {state['thread_id']}")
    
    state["workflow_status"] = "executing"
    state["updated_at"] = datetime.utcnow().isoformat()
    
    return state
```

## API Patterns

### FastAPI Endpoints
- Use async endpoint functions
- Include proper error handling
- Return structured responses

```python
from fastapi import APIRouter, HTTPException
from typing import Dict, Any

router = APIRouter()

@router.post("/dynamic/request")
async def create_dynamic_request(request_data: Dict[str, Any]) -> Dict[str, Any]:
    try:
        result = await process_dynamic_request(request_data)
        return {"status": "success", "data": result}
    except Exception as e:
        logger.error(f"Dynamic request failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

## Environment Configuration

### Required Environment Variables
- `NEO4J_URI`: Neo4j connection URI (default: bolt://localhost:7687)
- `NEO4J_USERNAME`: Neo4j username (default: neo4j)
- `NEO4J_PASSWORD`: Neo4j password (must be set)
- `NEO4J_DATABASE`: Neo4j database name (default: neo4j)
- `REDIS_URL`: Redis connection string

### Optional Configuration
- `DEBUG`: Enable debug mode (default: False)
- `LLM_MODEL`: LLM model name (default: "llama3")
- `LLM_TEMPERATURE`: LLM temperature (default: 0.1)
- `LANGCHAIN_API_KEY`: LangSmith tracing key

## Development Workflow

### General Workflow
1. **Database Changes**: Update models in `models/`
2. **New Workflow Nodes**: Add to `workflows/dynamic/`, update graph.py
3. **API Endpoints**: Add to appropriate route file in `api/`
4. **Business Tools**: Register in `api/tools/registry.py`
5. **Agent Logic**: Update in `agents/`

### Adding New Features
1. Create domain model in `models/domain/`
2. Add repository methods in `repositories/`
3. Implement service logic in `services/`
4. Create API endpoints in `api/`
5. Add tests in `tests/`

## Key Dependencies

### Core Framework
- **FastAPI**: Web framework
- **LangGraph**: Workflow orchestration
- **Pydantic**: Data validation/settings
- **Neo4j**: Graph database for agents and workflows
- **Redis**: Caching/sessions

### AI/ML
- **LangChain**: LLM integration
- **LangChain OpenAI**: OpenAI API
- **LangChain Ollama**: Local LLM support

### Testing & Development
- **pytest**: Testing framework
- **pytest-asyncio**: Async test support
- **ruff**: Linting and formatting

## Security Notes

### General Security
- Never commit secrets or API keys
- Use environment variables for sensitive data
- Implement proper authentication in production
- Validate all user inputs

### Authentication
- Use JWT tokens via `core/advanced_admin_auth.py`
- Implement role-based access control
- Use API key management for service-to-service auth

### Data Protection
- Use Vault for secrets management
- Implement audit trails for sensitive operations
- Encrypt sensitive data at rest

## Performance Considerations

### Async/Await Patterns
- Use async/await throughout all components
- Implement proper async context managers for resource management
- Use `asyncio.gather()` for parallel operations

### Database & Caching
- Implement proper database indexing
- Use Redis for caching frequently accessed data
- Monitor query performance
- Use connection pooling for all database operations

### Monitoring & Observability
- Track API latency metrics
- Monitor agent status distribution
- Log workflow execution times
- Track memory usage
