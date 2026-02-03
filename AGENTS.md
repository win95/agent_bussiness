# AGENTS.md - Multi-Property AI System Development Guide

This file contains essential information for agentic coding agents working in the Hotel AI repository.

## Project Overview

Hotel AI is a **multi-property intelligent operations platform** that combines FastAPI + LangGraph dynamic workflows for hotel, apartment, and extended stay management. It integrates with ERP systems (Tryton/ERPNext) and provides AI-powered task automation, agent management, and real-time workflow execution across multiple property types.

## Build & Development Commands

### Docker Development
```bash
# Start all services in development mode
docker-compose up --build

# Start specific services
docker-compose up ai-app neo4j redis

# View logs
docker-compose logs -f ai-app

# Stop all services
docker-compose down
```

### Local Development
```bash
# Navigate to app directory
cd ai-pms-app

# Install dependencies
pip install -r requirements.txt

# Run FastAPI development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Testing
```bash
# Run all tests
pytest tests/ -v

# Run single test file
pytest tests/test_api_endpoints.py -v

# Run specific test function
pytest tests/test_api_endpoints.py::TestAPIEndpoints::test_dynamic_request -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html
```

### Linting & Formatting
```bash
# Format code
black ai-pms-app/ tests/

# Sort imports
isort ai-pms-app/ tests/

# Lint code
flake8 ai-pms-app/ tests/

# Type checking
mypy ai-pms-app/

# Run all checks together
black ai-pms-app/ && isort ai-pms-app/ && flake8 ai-pms-app/ && mypy ai-pms-app/
```

## Code Architecture

### Core Structure
```
ai-pms-app/
├── main.py                 # FastAPI app entry point
├── core/                   # Configuration, security, Neo4j DB
├── agents/                 # Neo4j-based agent management
├── workflows/              # LangGraph workflows + multi-property routing
│   ├── dynamic/
│   │   ├── graph.py       # Integrated hotel + apartment workflow graph
│   │   ├── dispatcher.py  # Multi-property request analysis
│   │   ├── apartment_nodes.py # Apartment-specific workflow nodes
│   │   └── state.py      # Enhanced state for cross-property operations
├── api/routes/             # FastAPI routes with OpenAI compatibility
├── business_tools/         # Business logic tools
│   ├── apartment_tool.py # Comprehensive apartment management
│   └── enhanced_reservation_tool.py # Multi-property booking tools
├── models/core/room/      # Enhanced room models
│   └── room.py         # Extended stay room types & configurations
├── services/pricing/        # Dynamic pricing with extended stay tiers
│   └── pricing_service.py # Multi-property pricing engine
├── templates/              # YAML template loading system
└── tests/                  # Test suite with fixtures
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
from langgraph.graph import StateGraph, START, END

# Local imports - use absolute imports from app root
from app.core.config import settings
from app.agents.database import AIAgent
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

class Settings(BaseSettings):
    APP_NAME: str = "Hotel AI System"
    DEBUG: bool = False
    NEO4J_URI: str = "neo4j://neo4j:7687"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

## Database Patterns

### Neo4j Integration
- Use Neo4j for agent management and workflow state
- Use async context managers for sessions
- Include proper error handling and logging

```python
from app.core.neo4j_db import neo4j_manager

async def update_agent_status(agent_id: str, status: str):
    async with neo4j_manager.get_session() as session:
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
- Support multi-property fields: `property_type`, `extended_stay`, `stay_duration`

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

### Multi-Property Workflow Integration (NEW!)
```python
# Property type routing function
def route_by_property_type(state: DynamicWorkflowState) -> str:
    """Route to hotel vs apartment workflow"""
    property_type = state.get("property_type", "hotel")
    
    if property_type == "apartment":
        workflow_status = state.get("workflow_status")
        if workflow_status == "apartment_search":
            return "apartment_search"
        elif workflow_status == "lease_application":
            return "lease_application"
        else:
            return "apartment_search"  # Default
    else:
        return "validate"  # Continue with hotel flow

# Apartment-specific workflow nodes
async def apartment_search_node(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Handle apartment search requests with advanced filtering"""
    apartment_tool = ApartmentTool()
    search_results = await apartment_tool.search_available_units(
        state.get("action_params", {})
    )
    state["search_results"] = search_results
    state["workflow_status"] = "search_complete"
    return state

async def lease_application_node(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Process lease application with tenant screening"""
    apartment_tool = ApartmentTool()
    application_result = await apartment_tool.apply_for_lease(
        state.get("action_params", {})
    )
    state["application_result"] = application_result
    state["workflow_status"] = "application_processed"
    return state

# Extended stay pricing integration
async def calculate_extended_stay_price(
    room_type: str, 
    checkin_date: str, 
    checkout_date: str,
    stay_type: str = "auto"
) -> Dict[str, Any]:
    """Calculate pricing for extended stays with tiered discounts"""
    pricing_service = PricingService()
    return await pricing_service.calculate_extended_stay_price(
        room_type, checkin_date, checkout_date, stay_type="auto"
    )
```

## API Patterns

### FastAPI Endpoints
- Use async endpoint functions
- Include proper error handling
- Return structured responses

```python
from fastapi import APIRouter, HTTPException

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

### OpenAI-Compatible Endpoints
The system supports both native hotel format and OpenAI-compatible `/invoke` endpoints:

**Primary OpenAI Endpoint:**
```python
@router.post("/dynamic/invoke")
async def openai_compatible_invoke(request: OpenAIRequest):
    """OpenAI-compatible chat completion using hotel workflow engine"""
    hotel_request = convert_openai_to_hotel_request(request)
    # ... process through hotel workflow
    return convert_hotel_to_openai_response(result, request)
```

**Request Format:**
```python
class OpenAIRequest(BaseModel):
    model: Optional[str] = "hotel-ai"
    messages: List[OpenAIMessage]          # [{"role": "user", "content": "..."}]
    temperature: Optional[float] = 0.1
    max_tokens: Optional[int] = 4000
    stream: Optional[bool] = False
    thread_id: Optional[str] = None         # Custom for workflow persistence
    tools: Optional[List[Dict]] = None        # Function calling support
```

**Response Format:**
```python
class OpenAIResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[OpenAIChoice]
    usage: Optional[OpenAIUsage] = None
    thread_id: Optional[str] = None         # Hotel-specific extensions
    hotel_metadata: Optional[Dict[str, Any]] = None
```

**Key Features:**
- ✅ **Multi-Property Compatibility**: Hotel + apartment + extended stay workflows
- ✅ **Function Calling**: All property tools available as OpenAI functions (`GET /dynamic/tools`)
- ✅ **Streaming Support**: Real-time responses (`/dynamic/invoke/stream`)
- ✅ **Thread Persistence**: Continue conversations via `thread_id`
- ✅ **Property Type Detection**: Automatic hotel vs apartment routing
- ✅ **Extended Stay Pricing**: Tiered discounts for 14+ night stays
- ✅ **Hybrid Search**: Compare extended stay hotels vs apartments
- ✅ **Language Detection**: Automatic Vietnamese/English based on content

**Usage Examples:**
```bash
# Standard OpenAI format
curl -X POST "/dynamic/invoke" \
  -d '{
    "messages": [{"role": "user", "content": "Book a room for 2 guests"}],
    "temperature": 0.1
  }'

# With function calling
curl -X POST "/dynamic/invoke" \
  -d '{
    "messages": [{"role": "user", "content": "Create reservation"}],
    "tools": [{"type": "function", "function": {"name": "create_reservation"}}],
    "tool_choice": "auto"
  }'

# Streaming
curl -X POST "/dynamic/invoke/stream" \
  -d '{
    "messages": [{"role": "user", "content": "Tell me about amenities"}],
    "stream": true
  }'
```

**Backward Compatibility:** Existing `/dynamic/request` endpoints continue working unchanged.

## Environment Configuration

### Required Environment Variables
- `NEO4J_URI`: Neo4j connection URI (default: neo4j://neo4j:7687)
- `NEO4J_USERNAME`: Neo4j username (default: neo4j)
- `NEO4J_PASSWORD`: Neo4j password (must be set)
- `ERP_TYPE`: "tryton" or "erpnext"
- `LANGCHAIN_API_KEY`: LangSmith tracing key
- `REDIS_URL`: Redis connection string

### Optional Variables
- `DEBUG`: Enable debug mode (default: False)
- `LLM_MODEL`: LLM model name (default: "llama3")
- `LLM_TEMPERATURE`: LLM temperature (default: 0.1)

## Development Workflow

1. **Database Changes**: Update models, run migrations
2. **New Workflow Nodes**: Add to `workflows/dynamic/`, update graph.py
3. **API Endpoints**: Add to appropriate route file
4. **Business Tools**: Register in `tool_registry.py`
5. **Templates**: Add YAML files to `templates/data/`

### **Multi-Property Development (NEW!)**
1. **Property Type Testing**: Verify detection accuracy with diverse requests
2. **Extended Stay Pricing**: Test tiered discounts across duration ranges
3. **Apartment Workflows**: Verify lease application and maintenance flows
4. **Cross-Property Routing**: Test automatic hotel vs apartment routing
5. **Hybrid Search**: Validate accommodation comparison and recommendations

### **Test Coverage Requirements**
```bash
# Multi-property test suite
pytest tests/multi_property/ -v

# Specific test areas
- Property type detection accuracy (>95%)
- Extended stay pricing calculations (all tiers)
- Apartment workflow integration
- Cross-property conversion flows
- Neo4j schema validation
- OpenAI tool function registration
```

## Key Dependencies

- **FastAPI**: Web framework
- **LangGraph**: Workflow orchestration
- **Pydantic**: Data validation/settings
- **Neo4j**: Graph database for agents and workflows
- **Redis**: Caching/sessions

## Security Notes

- Never commit secrets or API keys
- Use environment variables for sensitive data
- Implement proper authentication in production
- Validate all user inputs

## Performance Considerations

- Use async/await throughout
- Implement proper database indexing
- Use Redis for caching frequently accessed data
- Monitor agent assignment performance
- Use connection pooling for database operations