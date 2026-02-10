"""
Chat API Router
RESTful endpoints for department-aware chat system
Integrates with lean chat service and agent management
"""

import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from typing import Optional

from .models import (
    ChatRequest, ChatResponse, ChatError, DepartmentAgentsResponse,
    ThreadHistoryResponse, EscalationResponse
)
from .department_codes import (
    map_department_code, get_department_name, is_valid_department_code,
    get_all_department_codes
)
from .chat_service import lean_chat_service
from agents import get_agent_manager

logger = logging.getLogger(__name__)

# Create router
chat_router = APIRouter(prefix="/api/chat", tags=["Lean Chat"])


@chat_router.post("/message", response_model=ChatResponse, summary="Send chat message")
async def send_chat_message(
    request: ChatRequest,
    background_tasks: BackgroundTasks
) -> ChatResponse:
    """
    Send message to department-aware AI agent system
    
    ## Process:
    1. Department hint resolution (FD, HK, MT, etc.)
    2. Intelligent agent selection and assignment
    3. Dynamic workflow execution (if enabled)
    4. Response generation with confidence scoring
    
    ## Example Request:
    ```json
    {
        "message": "I need help with a broken air conditioner in room 302",
        "department_hint": "HK",
        "user_id": "guest123",
        "thread_id": "thread_456",
        "language": "en",
        "priority": "3",
        "additional_context": {
            "room_number": "302",
            "issue_type": "hvac_maintenance"
        },
        "enable_workflow_execution": true
    }
    ```
    
    ## Features:
    - Department code hints (FD, HK, MT, FB, etc.)
    - Intelligent agent selection based on skills and workload
    - Dynamic workflow integration
    - Priority-based routing
    - Thread continuity
    """
    
    try:
        # Validate department hint if provided
        if request.department_hint and not is_valid_department_code(request.department_hint):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid department code: {request.department_hint}. Valid codes: {list(get_all_department_codes().keys())}"
            )
        
        # Process through lean chat service
        response = await lean_chat_service.process_chat_message(request)
        
        # Log interaction for analytics
        background_tasks.add_task(
            log_chat_interaction, 
            request, response
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat message processing failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal processing error: {str(e)}"
        )


@chat_router.get("/agents/available/{department}", response_model=DepartmentAgentsResponse, summary="Get available agents")
async def get_available_agents(
    department: str,
    status: Optional[str] = Query("ready", description="Filter by agent status")
) -> DepartmentAgentsResponse:
    """
    Get available agents by department code
    
    ## Supported Department Codes:
    - **FD**: Front Desk
    - **HK**: Housekeeping
    - **MT**: Maintenance  
    - **FB**: Food & Beverage
    - **SEC**: Security
    - **MG**: Management
    - **HR**: Human Resources
    - **FN**: Finance
    - **MK**: Marketing
    - **IT**: Information Technology
    - **CONC**: Concierge/Reservations
    - **RES**: Reservations
    
    ## Example:
    GET /api/chat/agents/available/HK?status=ready
    
    ## Returns:
    List of available agents with their current status, skills, and workload
    """
    
    try:
        # Validate department code
        if not is_valid_department_code(department):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid department code: {department}. Valid codes: {list(get_all_department_codes().keys())}"
            )
        
        # Map to department type
        dept_type = map_department_code(department)
        if not dept_type:
            raise HTTPException(
                status_code=400,
                detail=f"Could not map department code: {department}"
            )
        
        # Get agents through unified manager
        agent_manager = get_agent_manager()
        agents = await agent_manager.find_ready_agents(
            group_names=[dept_type.value],
            limit=20
        )
        
        return DepartmentAgentsResponse(
            department=department.upper(),
            department_name=get_department_name(department),
            available_agents=agents,
            count=len(agents),
            timestamp=datetime.utcnow()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get available agents: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve agents: {str(e)}"
        )


@chat_router.get("/threads/{thread_id}/history", response_model=ThreadHistoryResponse, summary="Get conversation history")
async def get_thread_history(
    thread_id: str,
    limit: int = Query(50, ge=1, le=200, description="Maximum messages to return"),
    offset: int = Query(0, ge=0, description="Number of messages to skip")
) -> ThreadHistoryResponse:
    """
    Get conversation history for a specific thread
    
    ## Features:
    - Paginated message retrieval
    - Thread continuity support
    - Message metadata preservation
    - Performance optimized queries
    
    ## Example:
    GET /api/chat/threads/thread_123/history?limit=20&offset=40
    """
    
    try:
        # Get thread history (mock implementation for now)
        messages = await get_thread_messages(thread_id, limit, offset)
        total_count = await get_thread_message_count(thread_id)
        
        return ThreadHistoryResponse(
            thread_id=thread_id,
            messages=messages,
            total_count=total_count,
            limit=limit,
            has_more=offset + limit < total_count,
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"Failed to get thread history: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve thread history: {str(e)}"
        )


@chat_router.post("/threads/{thread_id}/escalate", response_model=EscalationResponse, summary="Escalate to human")
async def escalate_thread(
    thread_id: str,
    reason: str,
    priority: int = Query(3, ge=1, le=5, description="Escalation priority level")
) -> EscalationResponse:
    """
    Escalate thread to human agent
    
    ## Use Cases:
    - When AI agent cannot resolve the issue
    - User explicitly requests human assistance
    - Emergency situations requiring human judgment
    - Complex requests beyond AI capabilities
    
    ## Priority Levels:
    - 1: Emergency
    - 2: High
    - 3: Normal (default)
    - 4: Low
    - 5: Informational
    
    ## Example:
    POST /api/chat/threads/thread_456/escalate?priority=2
    ```json
    {
        "reason": "Guest is requesting room change due to noise issue"
    }
    ```
    """
    
    try:
        # Create escalation record
        escalation_id = await create_escalation(
            thread_id=thread_id,
            reason=reason,
            priority=priority
        )
        
        # Notify human agents (mock implementation)
        await notify_human_agents(thread_id, reason, priority)
        
        # Estimate response time based on priority
        response_time = get_human_response_estimate(priority)
        
        return EscalationResponse(
            thread_id=thread_id,
            escalation_id=escalation_id,
            status="escalated",
            reason=reason,
            priority=priority,
            estimated_response_time=response_time,
            assigned_to=None,  # Will be assigned by human supervisor
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"Failed to escalate thread: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to escalate thread: {str(e)}"
        )


@chat_router.get("/departments", summary="List all departments")
async def list_departments() -> dict:
    """
    Get list of all available departments with their codes and names
    
    ## Returns:
    Complete list of supported departments with:
    - 2-letter codes (FD, HK, MT, etc.)
    - Full department names
    - Department types
    - Priority levels
    """
    
    try:
        return {
            "departments": get_all_department_codes(),
            "count": len(get_all_department_codes()),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to list departments: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve departments: {str(e)}"
        )


@chat_router.get("/health", summary="Chat service health check")
async def health_check() -> dict:
    """
    Health check for chat service
    
    ## Checks:
    - Agent manager availability
    - Skills manager connectivity
    - Workflow system status
    - Department mapping functionality
    """
    
    try:
        health_status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "agent_manager": await check_agent_manager_health(),
                "skills_manager": await check_skills_manager_health(),
                "workflow_system": await check_workflow_system_health(),
                "department_mapping": await check_department_mapping_health()
            },
            "metrics": {
                "active_threads": await get_active_thread_count(),
                "available_agents": await get_total_available_agents(),
                "average_response_time_ms": await get_average_response_time()
            }
        }
        
        # Determine overall health
        component_health = health_status["components"]
        if any(status == "unhealthy" for status in component_health.values()):
            health_status["status"] = "degraded"
        
        return health_status
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


# Helper functions (mock implementations for now)

async def log_chat_interaction(request: ChatRequest, response: ChatResponse):
    """Log chat interaction for analytics"""
    logger.info(f"Chat interaction logged - Thread: {response.thread_id}, Department: {request.department_hint}")
    # In real implementation, this would store in database/analytics system


async def get_thread_messages(thread_id: str, limit: int, offset: int) -> list:
    """Get thread messages (mock implementation)"""
    # Mock implementation - in real system, this would query a message store
    return [
        {
            "message_id": f"msg_{i}",
            "content": f"Sample message {i}",
            "timestamp": datetime.utcnow().isoformat(),
            "sender_type": "user" if i % 2 == 0 else "agent"
        }
        for i in range(limit)
    ]


async def get_thread_message_count(thread_id: str) -> int:
    """Get total message count for thread (mock)"""
    return 100  # Mock count


async def create_escalation(thread_id: str, reason: str, priority: int) -> str:
    """Create escalation record (mock implementation)"""
    escalation_id = f"esc_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    logger.info(f"Created escalation {escalation_id} for thread {thread_id}")
    return escalation_id


async def notify_human_agents(thread_id: str, reason: str, priority: int):
    """Notify human agents of escalation (mock implementation)"""
    logger.info(f"Notified human agents of escalation for thread {thread_id}, priority {priority}")


def get_human_response_estimate(priority: int) -> str:
    """Get estimated human response time based on priority"""
    estimates = {
        1: "1-2 minutes",  # Emergency
        2: "5-10 minutes",  # High
        3: "10-15 minutes", # Normal
        4: "30-60 minutes", # Low
        5: "2-4 hours"      # Informational
    }
    return estimates.get(priority, "10-15 minutes")


async def check_agent_manager_health() -> str:
    """Check agent manager health"""
    try:
        agent_manager = get_agent_manager()
        agents = await agent_manager.find_ready_agents(limit=1)
        return "healthy" if agents is not None else "degraded"
    except:
        return "unhealthy"


async def check_skills_manager_health() -> str:
    """Check skills manager health"""
    try:
        from agent_skills import agent_skills_manager
        return "healthy" if agent_skills_manager else "unhealthy"
    except:
        return "unhealthy"


async def check_workflow_system_health() -> str:
    """Check workflow system health"""
    try:
        from workflows.dynamic.graph import dynamic_app
        return "healthy" if dynamic_app else "unhealthy"
    except:
        return "unhealthy"


async def check_department_mapping_health() -> str:
    """Check department mapping health"""
    try:
        codes = get_all_department_codes()
        return "healthy" if len(codes) > 0 else "unhealthy"
    except:
        return "unhealthy"


async def get_active_thread_count() -> int:
    """Get count of active threads (mock)"""
    return 25  # Mock value


async def get_total_available_agents() -> int:
    """Get total available agents across all departments (mock)"""
    return 12  # Mock value


async def get_average_response_time() -> int:
    """Get average response time in milliseconds (mock)"""
    return 2500  # Mock value