# AGENTS.md - Hotel AI System Development Guide

This file contains essential information for agentic coding agents working in the Hotel AI repository.

## Project Overview

Hotel AI is a FastAPI + LangGraph dynamic workflow system for hotel operations. It features Neo4j-based agent management with event-driven architecture and provides AI-powered task automation, agent lifecycle management, and real-time workflow execution.

## Agent Architecture Overview

### Core Components
- **AgentManager** (`agents/agent_manager.py`): OGM-based agent lifecycle management
- **Hybrid Graph Service** (`core/hybrid_graph_service.py`): Neo4j + OGM integration layer
- **Neo4j OGM** (`core/neo4j_ogm.py`): Object-Graph-Mapper for database operations
- **Event Bus**: Agent state change notifications and task assignment events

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
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Database initialization (Neo4j)
# Neo4j handles schema automatically via Neo4jCheckpointSaver and Neo4jAgentManager
# No manual migrations needed
```

### Testing
```bash
# Run Phase 3 Adaptive Reasoning Tests
python test_phase3_final.py

# Run Redis cache integration tests
python test_cache_integration.py

# Run Graphiti knowledge graph tests  
python run_graphiti_tests.py

# Run multi-source data tests
python run_multi_source_tests.py

# Run specific tests when implemented:
pytest tests/ -v
pytest tests/test_phase3.py::test_uncertainty -v  # Single test
pytest tests/test_adaptive_reasoning.py::test_ensemble -v
```

### Linting & Formatting
```bash
# Phase 3 Adaptive Reasoning System Linting
# Install required packages first
pip install black isort flake8 mypy pylint

# Check Python syntax and imports
python -m py_compile app/shared/reasoning/*.py

# Format code with black
black app/shared/reasoning/ app/analytics/ensemble_manager.py

# Sort imports with isort
isort app/shared/reasoning/ app/analytics/ --profile black

# Run type checking
mypy app/shared/reasoning/ --ignore-missing-imports
mypy app/analytics/ensemble_manager.py --ignore-missing-imports

# Run comprehensive linting
flake8 app/shared/reasoning/ --max-line-length=100
pylint app/shared/reasoning/ --disable=R0801,C0114,C0115

# Check for security issues
bandit -r app/shared/reasoning/ app/analytics/

# Test imports specifically
python -c "
import sys; sys.path.insert(0, 'ai-pms-app')
try:
    from app.shared.reasoning.uncertainty_quantifier import UncertaintyQuantifier
    from app.analytics.ensemble_manager import AdaptiveEnsembleManager  
    print('✅ All imports working')
except ImportError as e:
    print(f'❌ Import error: {e}')
"
```

### Single Test Commands
```bash
# Run individual Phase 3 component tests
python -c "
import sys; sys.path.insert(0, 'ai-pms-app')
from app.shared.reasoning.uncertainty_quantifier import UncertaintyQuantifier
print('✅ Uncertainty quantifier imports working')
"

# Test ensemble manager only
python -c "
import sys; sys.path.insert(0, 'ai-pms-app')
from app.analytics.ensemble_manager import AdaptiveEnsembleManager
print('✅ Ensemble manager imports working')
"

# Test production reasoning engine
python -c "
import sys; sys.path.insert(0, 'ai-pms-app')
from app.shared.reasoning.production_reasoning_engine import get_production_reasoning_engine
print('✅ Production reasoning engine imports working')
"

# Run adaptive reasoning system validation
python test_phase3_final.py 2>&1 | grep -E "(✅|❌|PHASE 3)"
```

## Code Architecture

### Core Structure
```
ai-pms-app/app/
├── main.py                 # FastAPI app entry point
├── core/
│   ├── config.py          # Pydantic settings management
│   ├── security.py        # Authentication/security utilities
│   └── neo4j_db.py        # Neo4j graph database connection
├── agents/
│   └── neo4j_agent_manager.py   # Neo4j-based agent management
├── workflows/
│   ├── neo4j_checkpointer.py  # LangGraph Neo4j checkpointer
│   └── dynamic/           # Dynamic workflow system
│       ├── graph.py       # Main LangGraph definition
│       ├── state.py       # TypedDict state definition
│       ├── dispatcher.py  # Request analysis & parallel execution
│       ├── execute_task.py # Task execution logic
│       └── validate.py    # Input validation
├── api/routes/
│   ├── router.py          # Main API router
│   └── dynamic.py         # Dynamic workflow endpoints
├── tools/
│   └── tool_registry.py   # Business tool registration
└── templates/
    ├── loader.py          # YAML template loading system
    └── data/              # YAML files for prompts, tasks, messages
```

## Code Style Guidelines

### Import Organization
```python
# Standard library imports first
import os
from datetime import datetime
from typing import List, Dict, Optional

# Third-party imports
from fastapi import FastAPI
from sqlalchemy import Column, Integer, String
from langgraph.graph import StateGraph, START, END

# Local imports - use absolute imports from app root
from app.core.config import settings
from app.agents.database import AIAgent
from app.workflows.dynamic.state import DynamicWorkflowState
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
        # Business logic here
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
    async with AsyncSessionLocal() as session:
        stmt = select(AIAgent).where(AIAgent.status == "ready")
        result = await session.execute(stmt)
        return result.scalars().all()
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
    # PostgreSQL URL removed - using Neo4j exclusively
    # AI_POSTGRES_URL: str = Field(
    #     "postgresql+asyncpg://postgres:postgres@localhost:5432/hotel_ai_db"
    # )
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

## Database Patterns

### SQLAlchemy Models
- Use `AsyncAttrs` and `DeclarativeBase` for async models
- Include proper column types and constraints
- Add `__repr__` methods for debugging

```python
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, DateTime, JSON

class Base(AsyncAttrs, DeclarativeBase):
    pass

class Agent(NodeModel):
    """Neo4j-based Agent node with OGM"""
    
    id: str = Field(index=True, unique=True, description="Unique agent identifier")
    name: Optional[str] = Field(None, description="Agent display name")
    status: str = Field(index=True, description="Agent status: ready, busy, offline")
    group_names: List[str] = Field(default_factory=list, index=True, description="List of group memberships")
    permissions: List[str] = Field(default_factory=list, description="Agent permissions list")
    current_task_id: Optional[str] = Field(None, index=True, description="Currently assigned task ID")
    
    def __repr__(self):
        return f"<Agent {self.name} ({self.status})>"
```

### Database Sessions
- Use OGM manager from `agents.agent_manager`
- Access through hybrid graph service for optimal performance

```python
from agents.agent_manager import agent_manager
from core.hybrid_graph_service import hybrid_graph_service

async def update_agent_status(agent_id: str, status: str):
    async with neo4j_manager.get_session() as session:
        # Neo4j operations here
        await session.run("""
            MATCH (a:Agent {id: $agent_id})
            SET a.status = $status, a.updated_at = datetime()
        """, agent_id=agent_id, status=status)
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
    
    # Task execution logic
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
        # Process request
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
- `LANGCHAIN_API_KEY`: LangSmith tracing key
- `REDIS_URL`: Redis connection string

### Optional Configuration
- `NEO4J_OGM_ENABLED`: Enable OGM optimizations (default: true)
- `HYBRID_GRAPH_SERVICE`: Enable hybrid service layer (default: true)

### Optional Variables
- `DEBUG`: Enable debug mode (default: False)
- `LLM_MODEL`: LLM model name (default: "llama3")
- `LLM_TEMPERATURE`: LLM temperature (default: 0.1)

## Development Workflow

### Phase 3 Adaptive Reasoning System Development
1. **Uncertainty Components**: Add to `app/shared/reasoning/uncertainty_quantifier.py`
2. **Explanation System**: Update `app/shared/reasoning/explanation_generator.py`
3. **Ensemble Methods**: Enhance `app/analytics/ensemble_manager.py`
4. **Production Engine**: Extend `app/shared/reasoning/production_reasoning_engine.py`

### Phase 4 Integration (Next Steps)
1. **WebSocket Management**: Create `app/infrastructure/websocket_manager.py`
2. **Admin Interface**: Build `app/admin/` dashboard for monitoring
3. **Security Implementation**: Add authentication and authorization
4. **Real-time APIs**: Extend `app/api/` with WebSocket endpoints

### General Workflow
1. **Database Changes**: Update models, run migrations
2. **New Workflow Nodes**: Add to `workflows/dynamic/`, update graph.py
3. **API Endpoints**: Add to appropriate route file
4. **Business Tools**: Register in `tool_registry.py`
5. **Templates**: Add YAML files to `templates/data/`

## Key Dependencies

### Core Framework
- **FastAPI**: Web framework
- **LangGraph**: Workflow orchestration
- **Pydantic**: Data validation/settings
- **Neo4j**: Graph database for agents and workflows
- **Redis**: Caching/sessions

### Phase 3 Adaptive Reasoning Dependencies
- **scikit-learn**: Machine learning models and uncertainty quantification
- **joblib**: Model persistence and parallel processing
- **graphiti-core**: Knowledge graph integration and semantic processing
- **numpy/pandas**: Data manipulation and analysis
- **asyncio**: Asynchronous processing coordination

### Phase 4 Dependencies (Next Phase)
- **websockets**: Real-time WebSocket communication
- **psutil**: System monitoring and performance metrics
- **pytest**: Testing framework
- **black/isort/flake8**: Code quality and formatting tools

## Security Notes

### General Security
- Never commit secrets or API keys
- Use environment variables for sensitive data
- Implement proper authentication in production
- Validate all user inputs

### Phase 3 Adaptive Reasoning Security
- **Uncertainty Estimates**: Validate confidence intervals before exposing to users
- **Model Explainability**: Ensure explanations don't reveal sensitive training data
- **Ensemble Predictions**: Sanitize model outputs before returning to clients
- **Production Reasoning**: Add request rate limiting and input validation
- **Knowledge Graph**: Implement proper access controls for Graphiti integration

### Data Protection
- Encrypt sensitive ML model weights at rest
- Use secure model storage for production deployments
- Implement audit trails for reasoning engine decisions
- Validate all explanation outputs for data leakage prevention

## Performance Considerations

### Async/Await Patterns
- Use async/await throughout all Phase 3 reasoning components
- Implement proper async context managers for resource management
- Use asyncio.gather() for parallel uncertainty calculations

### Phase 3 Specific Optimizations
- **Uncertainty Quantification**: Cache model predictions for Monte Carlo sampling
- **Ensemble Methods**: Pre-compute model weights and update incrementally
- **Explanation Generation**: Cache feature importance calculations
- **Production Reasoning Engine**: Use request batching for improved throughput

### Database & Caching
- Implement proper database indexing for faster ML model retrieval
- Use Redis for caching uncertainty estimates and explanations
- Monitor reasoning engine performance metrics
- Use connection pooling for all database operations

### Monitoring & Observability
- Track prediction latency vs. accuracy trade-offs
- Monitor ensemble weight convergence over time
- Log explanation generation performance
- Track memory usage during uncertainty quantification