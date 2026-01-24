# AGENTS.md - Hotel AI System Development Guide

This file contains essential information for agentic coding agents working in the Hotel AI repository.

## Project Overview

Hotel AI is a FastAPI + LangGraph dynamic workflow system for hotel operations. It integrates with ERP systems (Tryton/ERPNext) and provides AI-powered task automation, agent management, and real-time workflow execution.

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
# No formal test suite currently exists
# To run tests when implemented:
pytest tests/ -v
pytest tests/test_specific.py::test_function -v  # Single test
```

### Linting & Formatting
```bash
# No formal linting configuration currently exists
# Recommended tools to add:
# black .           # Code formatting
# isort .           # Import sorting
# flake8 .          # Linting
# mypy .            # Type checking
```

## Code Architecture

### Core Structure
```
ai-pms-app/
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

## 4. Booking Tools

### 4.1 ReservationTool

The `ReservationTool` class provides complete booking functionality with AI integration.

**Location**: `infrastructure/business_tools/reservation_tool.py`

**Key Methods**:

```python
class ReservationTool(BaseBusinessTool):
    async def search_available_rooms(self, params: Dict) -> Dict:
        """Search available rooms with analytics integration"""
        # Parameters: checkin_date, checkout_date, number_of_guests, room_type
        # Returns: List of available rooms with occupancy forecasts
        
    async def calculate_room_pricing(self, params: Dict) -> Dict:
        """Calculate dynamic pricing with analytics factors"""
        # Parameters: room_id, checkin_date, checkout_date, number_of_guests
        # Returns: Detailed pricing breakdown with dynamic adjustments
        
    async def create_complete_booking(self, params: Dict) -> Dict:
        """Create complete booking with validation and analytics"""
        # Parameters: Full booking details including guest info and payment
        # Returns: Complete booking confirmation and analytics tracking
        
    async def modify_existing_booking(self, params: Dict) -> Dict:
        """Modify existing booking with pricing adjustment"""
        # Parameters: booking_id, modifications (dates, room, guests)
        # Returns: Updated booking with price difference calculation
        
    async def cancel_existing_booking(self, params: Dict) -> Dict:
        """Cancel booking with refund calculation"""
        # Parameters: booking_id, reason
        # Returns: Cancellation confirmation with refund amount
```

**Usage Pattern**:
```python
from app.tools.tool_registry import tool_registry

# Initialize booking tool
booking_tool = await tool_registry.get_tool("reservation")

# Check availability
availability = await booking_tool.search_available_rooms({
    "checkin_date": "2026-02-01",
    "checkout_date": "2026-02-03", 
    "number_of_guests": 2,
    "room_type": "deluxe"
})

# Calculate pricing
pricing = await booking_tool.calculate_room_pricing({
    "room_id": "room_002",
    "checkin_date": "2026-02-01",
    "checkout_date": "2026-02-03",
    "number_of_guests": 2
})

# Create booking
booking = await booking_tool.create_complete_booking({
    "guest_name": "John Doe",
    "guest_email": "john@example.com",
    "room_id": "room_002",
    "checkin_date": "2026-02-01",
    "checkout_date": "2026-02-03",
    "number_of_guests": 2,
    "total_amount": 632.50
})
```

### 4.2 Availability Checking

The availability system uses analytics to provide intelligent room recommendations.

**Features**:
- Real-time inventory checking
- Occupancy forecast integration
- Demand-based recommendations
- Multi-criteria filtering

**Implementation**:
```python
async def _get_room_availability(self, params: Dict) -> List[Dict]:
    """Get room availability with analytics insights"""
    rooms = await self._query_room_inventory(params)
    
    # Add analytics insights
    for room in rooms:
        room["occupancy_forecast"] = await self._get_occupancy_forecast(
            room['room_type'], checkin_date
        )
        room["demand_level"] = await self._get_demand_level(
            room['room_type'], checkin_date
        )
        room["recommended"] = room.get('occupancy_rate', 0) < 0.8
    
    return rooms
```

### 4.3 Dynamic Pricing

Pricing system integrates multiple factors for optimal revenue generation.

**Pricing Factors**:
- Base room rates
- Weekend/weekday multipliers
- Seasonal adjustments
- Demand-based pricing
- Length-of-stay discounts

**Implementation**:
```python
async def _get_dynamic_pricing_factors(self, room_id: str, 
                                  checkin_date: date, 
                                  checkout_date: date) -> Dict:
    """Calculate dynamic pricing with multiple factors"""
    
    # Weekend adjustment
    weekend_multiplier = self._calculate_weekend_factor(checkin_date, checkout_date)
    
    # Seasonal adjustment
    seasonal_multiplier = self._calculate_seasonal_factor(checkin_date)
    
    # Demand adjustment
    demand_multiplier = await self._get_demand_multiplier(room_id, checkin_date)
    
    # Combined multiplier
    rate_multiplier = weekend_multiplier * seasonal_multiplier * demand_multiplier
    
    return {
        "weekday_multiplier": weekend_multiplier,
        "seasonal_multiplier": seasonal_multiplier,
        "demand_multiplier": demand_multiplier,
        "rate_multiplier": rate_multiplier,
        "confidence": self._calculate_confidence()
    }
```

### 4.4 Analytics Integration

Booking analytics provide real-time insights for optimization.

**Metrics Tracked**:
- Conversion funnel performance
- Revenue impact tracking
- User behavior analysis
- System performance metrics

**Implementation**:
```python
from app.analytics.booking_analytics import booking_analytics

# Track conversion
await booking_analytics.track_booking_conversion({
    "thread_id": thread_id,
    "request_text": request_text,
    "conversion_funnel": {
        "availability_checked": True,
        "pricing_viewed": True,
        "booking_completed": booking_success,
        "completion_time": elapsed_time
    },
    "revenue_generated": total_amount,
    "analytics_applied": {
        "occupancy_forecast_used": True,
        "dynamic_pricing_applied": True
    }
})
```

### 4.5 Error Handling Patterns

Consistent error handling ensures system reliability.

**Validation Pattern**:
```python
async def validate_booking_params(self, params: Dict) -> Dict:
    """Comprehensive parameter validation"""
    errors = []
    
    # Required fields validation
    required_fields = ['guest_name', 'guest_email', 'checkin_date', 'checkout_date']
    for field in required_fields:
        if not params.get(field):
            errors.append(f"Missing required field: {field}")
    
    # Business rule validation
    checkin = self._parse_date(params.get('checkin_date'))
    checkout = self._parse_date(params.get('checkout_date'))
    
    if checkin and checkout:
        if checkin >= checkout:
            errors.append("Check-out date must be after check-in date")
        if checkin < date.today():
            errors.append("Check-in date cannot be in the past")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors
    }
```

**Error Recovery Pattern**:
```python
try:
    result = await self.adapter.create_hotel_reservation(reservation_data)
except ERPConnectionError:
    logger.error("ERP connection failed, using fallback mode")
    result = await self._create_fallback_booking(reservation_data)
except ValidationError as e:
    logger.error(f"Validation error: {e}")
    return {"success": False, "error": str(e)}
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    return {"success": False, "error": "System error, please try again"}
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

class AIAgent(Base):
    __tablename__ = "ai_agent"
    
    id = Column(Integer, primary_key=True, index=True)
    erp_agent_id = Column(String(100), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    status = Column(String(20), default="offline")
    
    def __repr__(self):
        return f"<AIAgent {self.name} ({self.status})>"
```

### Database Sessions
- Use the session factory from `app.core.ai_db`
- Always use async context managers

```python
from app.core.neo4j_db import neo4j_manager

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