# ai-pms-app/api/v1/staff/router.py
"""
Staff Agent Router
OpenAI v1 compatible API endpoints for staff agent operations
Provides staff coordination, department management, and agent lifecycle endpoints
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import StreamingResponse

from .models import (
    StaffAgentRequest, StaffAgentResponse, StaffAgentDefinition,
    DepartmentCoordinationRequest, StaffCoordinationResult
)
from agents.unified_agent_manager import UnifiedAgentManager as StaffAgentManager
from workflows.dynamic.staff_workflow_state import StaffWorkflowState, create_default_staff_state
from workflows.dynamic.staff_nodes import (
    staff_agent_detection_node, cross_department_coordination_node,
    authority_validation_node, multi_agent_execution_node
)
from workflows.dynamic.staff_workflow import create_staff_workflow_execution
from core.event_bus import event_bus
from core.config import settings
from uuid import uuid4

logger = logging.getLogger(__name__)

# Create router
staff_router = APIRouter(
    prefix="/v1/staff",
    tags=["Staff Management"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"},
        429: {"description": "Rate limit exceeded"}
    }
)

# Global staff agent manager instance
staff_agent_manager = StaffAgentManager()

@staff_router.post("/agents", 
                  summary="Create staff agent",
                  description="Create a new staff agent in the system")
async def create_staff_agent(request: StaffAgentRequest) -> StaffAgentResponse:
    """Create a new staff agent with the provided specification"""
    
    try:
        if not request.staff_agents or len(request.staff_agents) == 0:
            raise HTTPException(status_code=400, detail="At least one staff agent must be provided")
        
        created_agents = []
        for staff_def in request.staff_agents:
            agent_id = await staff_agent_manager.create_staff_agent(
                staff_reference=staff_def.staff_reference,
                department_code=staff_def.department_code,
                personal_info={
                    "full_name": staff_def.name,
                    "department": staff_def.department_code,
                    "job_title": f"Staff Agent - {staff_def.department_code.upper()}",
                    "employment_level": "staff"
                },
                skill_profile={
                    "core_competencies": staff_def.skills,
                    "authority_level": staff_def.authority_level,
                    "decision_authority": {
                        "authority_level": staff_def.authority_level,
                        "approved_actions": [
                            f"level_{staff_def.authority_level}_actions"
                        ]
                    }
                },
                initial_status="offline"  # Start offline, will be activated when ready
            )
            created_agents.append({
                "ontology_id": agent_id,
                "staff_reference": staff_def.staff_reference,
                "agent_def": staff_def.dict()
            })
        
        return StaffAgentResponse(
            id=f"staff_response_{uuid4().hex}",
            created=datetime.utcnow().timestamp(),
            model=request.model or "pms-agent",
            choices=[{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": f"Successfully created {len(created_agents)} staff agents"
                },
                "finish_reason": "staff_agents_created"
            }],
            usage={
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "total_tokens": 150
            },
            assigned_staff_agents=created_agents,
            hotel_metadata={
                "operation": "staff_agent_creation",
                "agents_created": len(created_agents),
                "departments_involved": list(set([agent["department_code"] for agent in created_agents])),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to create staff agents: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@staff_router.get("/agents", 
                summary="List staff agents",
                description="List all available staff agents, optionally filtered by department")
async def list_staff_agents(
    department: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50
) -> StaffAgentResponse:
    """List staff agents with optional filtering"""
    
    try:
        if department:
            agents = await staff_agent_manager.find_staff_by_department(department, limit=limit)
        else:
            # Get all agents with limit
            all_agents = []
            for dept_code in ["FD", "HK", "MT", "FB", "MG", "SEC", "SPA"]:
                dept_agents = await staff_agent_manager.find_staff_by_department(dept_code, limit=limit)
                all_agents.extend(dept_agents)
            
            # Remove duplicates and limit
            seen_ids = set()
            unique_agents = []
            for agent in all_agents:
                if agent["ontology_id"] not in seen_ids:
                    seen_ids.add(agent["ontology_id"])
                    unique_agents.append(agent)
                    if len(unique_agents) >= limit:
                        break
            
            agents = unique_agents[:limit]
        else:
            agents = await staff_agent_manager.find_staff_by_department(department, limit=limit)
        
        # Apply status filter if provided
        if status:
            agents = [agent for agent in agents if agent.get("status") == status]
        
        return StaffAgentResponse(
            id=f"staff_response_{uuid4().hex}",
            created=datetime.utcnow().timestamp(),
            model="pms-agent",
            choices=[{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": f"Found {len(agents)} staff agents"
                },
                "finish_reason": "staff_agents_listed"
            }],
            usage={
                "prompt_tokens": 50,
                "completion_tokens": 30,
                "total_tokens": 80
            },
            assigned_staff_agents=agents,
            hotel_metadata={
                "operation": "staff_agent_listing",
                "filter_department": department,
                "filter_status": status,
                "agents_returned": len(agents),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to list staff agents: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@staff_router.get("/agents/{ontology_id}", 
                  summary="Get staff agent details",
                  description="Get detailed information about a specific staff agent")
async def get_staff_agent(ontology_id: str) -> StaffAgentResponse:
    """Get detailed information about a specific staff agent"""
    
    try:
        agent_details = await staff_agent_manager.get_agent_details(ontology_id)
        
        if not agent_details:
            raise HTTPException(status_code=404, detail=f"Staff agent {ontology_id} not found")
        
        return StaffAgentResponse(
            id=f"staff_response_{uuid4().hex}",
            created=datetime.utcnow().timestamp(),
            model="pms-agent",
            choices=[{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": f"Retrieved details for staff agent {ontology_id}"
                },
                "finish_reason": "agent_details_retrieved"
            }],
            usage={
                "prompt_tokens": 30,
                "completion_tokens": 100,
                "total_tokens": 130
            },
            assigned_staff_agents=[agent_details],
            hotel_metadata={
                "operation": "staff_agent_details",
                "agent_id": ontology_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to get staff agent details: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@staff_router.post("/agents/{ontology_id}/status", 
                  summary="Update staff agent status",
                  description="Update the status of a specific staff agent")
async def update_agent_status(
    ontology_id: str, 
    status: str,
    current_task_id: Optional[str] = None
) -> StaffAgentResponse:
    """Update staff agent status and optionally assign current task"""
    
    try:
        success = await staff_agent_manager.update_agent_status(
            ontology_id, 
            status,  # Will be mapped to StaffAgentStatus enum
            current_task_id
        )
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to update agent status")
        
        return StaffAgentResponse(
            id=f"staff_response_{uuid4().hex}",
            created=datetime.utcnow().timestamp(),
            model="pms-agent",
            choices=[{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": f"Updated staff agent {ontology_id} status to {status}"
                },
                "finish_reason": "agent_status_updated"
            }],
            usage={
                "prompt_tokens": 40,
                "completion_tokens": 20,
                "total_tokens": 60
            },
            hotel_metadata={
                "operation": "agent_status_update",
                "agent_id": ontology_id,
                "new_status": status,
                "current_task_id": current_task_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to update agent status: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@staff_router.post("/departments/{department_code}/coordinate", 
                  summary="Coordinate department staff",
                  description="Coordinate staff within a specific department for complex tasks")
async def coordinate_department_staff(
    department_code: str,
    coordination_request: DepartmentCoordinationRequest
) -> StaffAgentResponse:
    """Coordinate staff within a department for complex task execution"""
    
    try:
        result = await staff_agent_manager.coordinate_staff_department(
            department_code,
            coordination_request.dict()
        )
        
        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "Coordination failed"))
        
        return StaffAgentResponse(
            id=f"staff_response_{uuid4().hex}",
            created=datetime.utcnow().timestamp(),
            model="pms-agent",
            choices=[{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": f"Successfully coordinated {len(result.get('assigned_agents', []))} staff agents in {department_code}"
                },
                "finish_reason": "department_coordination_completed"
            }],
            usage={
                "prompt_tokens": 150,
                "completion_tokens": 80,
                "total_tokens": 230
            },
            assigned_staff_agents=result.get("assigned_agents", []),
            staff_coordination_metadata={
                "coordination_id": result.get("coordination_id"),
                "execution_plan": result.get("execution_plan"),
                "errors": result.get("errors", []),
                "metadata": result.get("metadata", {})
            },
            hotel_metadata={
                "operation": "department_coordination",
                "department_code": department_code,
                "coordination_type": coordination_request.coordination_type,
                "agents_coordinated": len(result.get("assigned_agents", [])),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to coordinate department staff: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@staff_router.post("/chat/completions", 
                  summary="Staff agent chat completions",
                  description="OpenAI v1 compatible chat completion with staff agent coordination")
async def staff_chat_completions(request: StaffAgentRequest) -> StaffAgentResponse:
    """
    Process chat completion request using staff agent system instead of tools.
    Maintains full OpenAI v1 compatibility while enabling staff coordination.
    """
    
    try:
        # Create staff workflow state
        thread_id = f"staff_thread_{uuid4().hex}"
        
        staff_state = create_default_staff_state(
            request_text=_extract_user_message(request.messages),
            request_source=request.request_source,
            guest_language=_detect_language(_extract_user_message(request.messages)),
            thread_id=thread_id
        )
        
        # Add staff agent context if provided
        if request.staff_agents:
            staff_state["staff_coordination"] = {
                "available_agents": len(request.staff_agents),
                "agent_definitions": [agent.dict() for agent in request.staff_agents]
            }
        
        # Execute staff workflow
        final_state = await create_staff_workflow_execution(staff_state)
        
        # Convert to response format
        result_message = final_state.get("result_message", "I've processed your request with staff assistance.")
        assigned_agents = final_state.get("assigned_staff_agents", [])
        coordination_metadata = final_state.get("staff_coordination_results", {})
        
        return StaffAgentResponse(
            id=f"chatcmpl-{uuid4().hex}",
            created=datetime.utcnow().timestamp(),
            model=request.model or "pms-agent",
            choices=[{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": result_message
                },
                "finish_reason": "staff_coordination_complete" if assigned_agents else "completed"
            }],
            usage={
                "prompt_tokens": len(_extract_user_message(request.messages)) * 4,
                "completion_tokens": len(result_message) * 4,
                "total_tokens": (len(_extract_user_message(request.messages)) + len(result_message)) * 4
            },
            assigned_staff_agents=assigned_agents,
            staff_coordination_metadata=coordination_metadata,
            thread_id=thread_id,
            hotel_metadata={
                "operation": "staff_chat_completion",
                "workflow_status": final_state.get("workflow_status"),
                "staff_agents_used": len(assigned_agents),
                "coordination_protocol": final_state.get("coordination_protocol"),
                "processing_time": final_state.get("processing_time_seconds", 0),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to process staff chat completion: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@staff_router.get("/workload", 
                summary="Get staff workload",
                description="Get current workload distribution across all staff agents")
async def get_staff_workload() -> StaffAgentResponse:
    """Get current workload and availability across all staff agents"""
    
    try:
        # This would need to be implemented in StaffAgentManager
        workloads = {}  # Placeholder
        
        return StaffAgentResponse(
            id=f"staff_response_{uuid4().hex}",
            created=datetime.utcnow().timestamp(),
            model="pms-agent",
            choices=[{
                "index": 0,
                "message": {
                    "role": "assistant", 
                    "content": f"Retrieved workload data for staff agents"
                },
                "finish_reason": "workload_data_retrieved"
            }],
            usage={
                "prompt_tokens": 20,
                "completion_tokens": 100,
                "total_tokens": 120
            },
            hotel_metadata={
                "operation": "staff_workload_query",
                "workload_data": workloads,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to get staff workload: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Helper functions
def _extract_user_message(messages: List) -> str:
    """Extract the last user message from the message list"""
    for message in reversed(messages):
        if hasattr(message, 'role') and message.role == "user":
            return getattr(message, 'content', "")
    return ""

def _detect_language(text: str) -> str:
    """Simple language detection based on character patterns"""
    vietnamese_chars = [
        'à', 'á', 'ạ', 'ả', 'ã', 'â', 'ầ', 'ấ', 'ẩ', 'ậ', 'ẫ', 'ă', 'ằ', 'ắ', 'ẳ', 'ặ', 'ẵ',
        'è', 'é', 'ẹ', 'ẻ', 'ẽ', 'ê', 'ề', 'ế', 'ể', 'ễ', 'ì', 'í', 'ị', 'ỉ', 'ĩ', 'ò', 'ó', 'ọ', 'ỏ', 'õ', 'ô', 'ồ', 'ố', 'ộ', 'ỗ', 'ơ', 'ờ', 'ớ', 'ở', 'ợ', 'ỡ', 'ù', 'ú', 'ụ', 'ủ', 'ũ', 'ưừ', 'ứ', 'ử', 'ự', 'ỡ', 'ỳ', 'ý', 'ỷ', 'ỹ', 'đ'
    ]
    
    if any(char in text.lower() for char in vietnamese_chars):
        return "vi"
    return "en"