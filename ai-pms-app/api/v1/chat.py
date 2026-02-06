# ai-pms-app/api/v1/chat.py (Updated for Staff Agent Integration)
"""
OpenAI v1 Chat Completions Endpoint - Staff Agent Enhanced
Enhanced with staff agent coordination system while maintaining full OpenAI v1 compatibility
Integrates with new staff agent manager and workflow execution engine
"""

import asyncio
import logging
import time
import json
import re
from typing import Dict, Any, List, Optional, Union

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from models.api.openai_v1 import (
    ChatCompletionRequest, ChatCompletionResponse, ChatMessage,
    validate_chat_request, OpenAIErrorException, ToolCall
    # StaffAgentRequest, StaffAgentResponse  # Not available - commented out
)
try:
    from workflows.dynamic.graph import dynamic_app
    DYNAMIC_APP_AVAILABLE = True
except ImportError:
    DYNAMIC_APP_AVAILABLE = False
    dynamic_app = None
    print("Warning: Dynamic app not available in chat.py")
from workflows.dynamic.staff_workflow import (
    create_staff_workflow_execution, convert_to_legacy_state
)
from workflows.dynamic.state import DynamicWorkflowState
from core.config import settings
from uuid import uuid4

logger = logging.getLogger(__name__)

# Create router (preserving existing)
chat_router = APIRouter(tags=["OpenAI v1 Staff Chat"])

# Utility Functions (preserve existing)
def detect_language(text: str) -> str:
    """Detect language from text content"""
    vietnamese_chars = re.findall(r'[àáạảãâầấẩậẫăằắẳặẵèéẹẻẽêềếểễìíịỉĩòóọỏõôồốộỗơờớởợỡùúụủũưừứửựỡỳýỷỹđ]', text.lower())
    return "vi" if vietnamese_chars else "en"

def estimate_tokens(text: str) -> int:
    """Rough token estimation (4 chars per token as approximation)"""
    if not text:
        return 0
    return max(1, len(text) // 4)

# Enhanced conversion functions for staff agent integration
def convert_openai_to_hotel_request_with_staff(request: ChatCompletionRequest) -> DynamicWorkflowState:
    """
    Convert OpenAI v1 format to staff-enhanced hotel workflow format.
    Handles both traditional tool requests and new staff agent requests.
    """
    
    # Extract the last user message as the primary request
    user_message = ""
    for msg in reversed(request.messages):
        if msg.role == "user":
            user_message = msg.content or ""
            break
    
    # Detect language
    guest_language = detect_language(user_message)
    
    # Convert staff agents to legacy tool format if needed
    hotel_tools = None
    if request.staff_agents:
        hotel_tools = []
        for staff_def in request.staff_agents:
            hotel_tools.append({
                "name": f"staff_agent_{staff_def.staff_reference}",
                "description": f"Staff agent for {staff_def.name} ({staff_def.department_code})",
                "parameters": {
                    "agent_id": staff_def.agent_id,
                    "skills": staff_def.skills,
                    "authority_level": staff_def.authority_level
                }
            })
    
    return DynamicWorkflowState(
        request_text=user_message,
        request_source=request.request_source,
        thread_id=request.thread_id,
        guest_language=guest_language,
        additional_params={
            "openai_v1_request": request.dict(),
            "temperature": request.temperature,
            "max_tokens": request.max_tokens or request.max_completion_tokens,
            "top_p": request.top_p,
            "frequency_penalty": request.frequency_penalty,
            "presence_penalty": request.presence_penalty,
            "tools": hotel_tools,
            "tool_choice": request.tool_choice,
            "stream": request.stream,
            "model": request.model,
            "n": request.n,
            "stop": request.stop,
            "service_tier": request.service_tier,
            "reasoning_effort": request.reasoning_effort,
            "verbosity": request.verbosity,
            "response_format": request.response_format and request.response_format.dict() if request.response_format else None,
            "seed": request.seed,
            "user": request.user,
            "metadata": request.metadata,
            "store": request.store,
            "parallel_tool_calls": request.parallel_tool_calls,
            
            # NEW: Staff agent specific parameters
            "staff_agents": [staff_def.dict() for staff_def in request.staff_agents] if request.staff_agents else [],
            "staff_agent_choice": request.staff_agent_choice,
            "staff_assignment_required": request.staff_assignment_required
        }
    )

def convert_staff_to_openai_response(
    staff_response: StaffAgentResponse, 
    original_request: ChatCompletionRequest,
    thread_id: str
) -> ChatCompletionResponse:
    """
    Convert staff agent response to OpenAI v1 format with enhanced metadata.
    """
    
    result_message = staff_response.result_message or "I apologize, but I couldn't process your request."
    final_state = staff_response.dict()
    
    # Calculate usage (preserve existing logic)
    prompt_text = original_request.messages[-1].content if original_request.messages else ""
    prompt_tokens = estimate_tokens(prompt_text)
    completion_tokens = estimate_tokens(result_message)
    total_tokens = prompt_tokens + completion_tokens
    
    # Create choice (preserve existing structure)
    choice = {
        "index": 0,
        "message": {
            "role": "assistant", 
            "content": result_message
        },
        "finish_reason": "staff_coordination_complete" if staff_response.assigned_staff_agents else "stop"
    }
    
    # Add staff agent calls if present
    staff_agent_calls = None
    if staff_response.assigned_staff_agents:
        staff_agent_calls = []
        for agent in staff_response.assigned_staff_agents:
            staff_call = {
                "id": f"staff_call_{uuid4().hex[:8]}",
                "type": "function",
                "function": {
                    "name": f"execute_staff_agent_{agent['agent_id']}",
                    "description": f"Execute staff agent task: {agent.get('task_description', 'Unknown')}",
                    "parameters": json.dumps({
                        "agent_id": agent["agent_id"],
                        "task_type": agent.get("task_type", "general"),
                        "execution_result": agent.get("execution_result", {})
                    })
                }
            }
            staff_agent_calls.append(staff_call)
        choice["message"]["tool_calls"] = staff_agent_calls
        choice["finish_reason"] = "tool_calls" if staff_agent_calls else "stop"
    
    # Build response (preserve existing structure, enhance with staff metadata)
    response = ChatCompletionResponse(
        id=f"chatcmpl-{uuid4().hex}",
        object="chat.completion",
        created=int(time.time()),
        model=original_request.model or "pms-agent",
        choices=[choice],
        usage={
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        },
        system_fingerprint=f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
        service_tier=original_request.service_tier
    )
    
    # Add thread ID for continuity
    response.thread_id = thread_id
    
    # Enhanced hotel metadata with staff agent information
    response.hotel_metadata = {
        "thread_id": thread_id,
        "assigned_agent": final_state.get("primary_agent_id"),
        "workflow_status": final_state.get("workflow_status"),
        "executed_tasks": final_state.get("executed_tasks", []),
        "staff_agents_used": len(staff_response.assigned_staff_agents),
        "staff_coordination_metadata": staff_response.staff_coordination_metadata,
        "department_context": staff_response.department_context,
        "skill_matching_results": staff_response.skill_matching_results,
        "conversion_funnel": final_state.get("conversion_funnel", {}),
        "processing_time": final_state.get("processing_time_seconds", 0),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    }
    
    # Add staff agent specific metadata
    if staff_response.assigned_staff_agents:
        response.hotel_metadata.update({
            "staff_operation": "staff_coordination",
            "primary_agent_id": final_state.get("primary_agent_id"),
            "supporting_agents": [agent["agent_id"] for agent in staff_response.assigned_staff_agents],
            "coordination_protocol": final_state.get("coordination_protocol"),
            "departments_involved": final_state.get("involved_departments", [])
        })
    
    return response

async def execute_hotel_workflow_with_staff_agents(
    request: ChatCompletionRequest,
    thread_id: str
) -> Dict[str, Any]:
    """
    Execute hotel workflow with staff agent integration.
    This function chooses between traditional tool execution and staff agent execution.
    """
    
    try:
        # Convert request to staff workflow state
        hotel_request = convert_openai_to_hotel_request_with_staff(request, thread_id)
        
        # Determine execution path
        should_use_staff_agents = (
            request.staff_agents is not None and len(request.staff_agents) > 0 or
            request.staff_assignment_required
        )
        
        logger.info(f"Staff agent decision: {should_use_staff_agents} (agents: {len(request.staff_agents or [])})")
        
        if should_use_staff_agents:
            # Execute staff workflow
            final_state = await create_staff_workflow_execution(hotel_request)
        else:
            # Execute traditional workflow with tool conversion
            # Convert staff agents back to tools for compatibility
            if request.staff_agents:
                request.tools = convert_staff_agents_to_tools(request.staff_agents)
            
            final_state = await dynamic_app.ainvoke(
                hotel_request,
                config={"configurable": {"thread_id": thread_id}}
            )
        
        # Convert to response format
        response = convert_staff_to_openai_response(
            StaffAgentResponse(**final_state),
            request,
            thread_id
        )
        
        return {
            "result_message": response.choices[0]["message"]["content"],
            "assigned_staff_agents": response.assigned_staff_agents,
            "final_state": final_state,
            "staff_coordination_metadata": response.staff_coordination_metadata,
            "function_calling_metadata": {
                "enabled": should_use_staff_agents,
                "type": "staff_coordination" if should_use_staff_agents else "traditional_tools",
                "agents_executed": len(response.assigned_staff_agents or []),
                "execution_metadata": response.hotel_metadata
            }
        }
        
    except Exception as e:
        logger.error(f"Workflow execution failed: {e}")
        return {
            "result_message": "I encountered an error processing your request. Please try again.",
            "assigned_staff_agents": None,
            "final_state": {"error": str(e)},
            "staff_coordination_metadata": {"error": str(e)},
            "function_calling_metadata": {
                "enabled": False,
                "error": str(e)
            }
        }

def convert_staff_agents_to_tools(staff_agents: List) -> List[Dict[str, Any]]:
    """
    Convert staff agents to tool format for backward compatibility.
    """
    
    tools = []
    for agent_def in staff_agents:
        tool = {
            "type": "function",
            "function": {
                "name": agent_def["agent_id"],
                "description": f"Execute task using {agent_def['name']} staff agent",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "agent_id": {
                            "type": "string",
                            "description": f"Staff agent ID: {agent_def['agent_id']}"
                        },
                        "task_description": {
                            "type": "string", 
                            "description": "Description of the task to execute"
                        },
                        "required_parameters": {
                            "type": "object",
                            "description": "Parameters required for the task"
                        }
                    },
                    "required": ["agent_id", "task_description"]
                }
            }
        }
        tools.append(tool)
    
    return tools

async def stream_chat_completion_with_staff(
    request: ChatCompletionRequest,
    thread_id: str
) -> StreamingResponse:
    """
    Handle streaming chat completion with staff agent integration.
    """
    
    try:
        # For now, implement as non-streaming (can be enhanced later)
        result = await execute_hotel_workflow_with_staff_agents(request, thread_id)
        
        # Create streaming response
        response_content = result["result_message"]
        
        return StreamingResponse(
            media_type="text/plain",
            content=response_content
        )
        
    except Exception as e:
        logger.error(f"Streaming failed: {e}")
        # Return error as simple text
        return StreamingResponse(
            media_type="text/plain",
            content=f"Error: {str(e)}"
        )

# Preserve existing endpoint signature
async def execute_hotel_workflow_with_function_calling(
    request: ChatCompletionRequest,
    thread_id: str
) -> Dict[str, Any]:
    """
    Legacy function for backward compatibility.
    Now delegates to staff agent enhanced execution.
    """
    
    return await execute_hotel_workflow_with_staff_agents(request, thread_id)

async def execute_hotel_workflow_without_function_calling(
    request: ChatCompletionRequest,
    thread_id: str
) -> Dict[str, Any]:
    """
    Legacy function for backward compatibility.
    Now delegates to staff agent enhanced execution.
    """
    
    return await execute_hotel_workflow_with_staff_agents(request, thread_id)

# Preserve existing endpoint signatures
async def stream_chat_completion(
    request: ChatCompletionRequest,
    thread_id: str
) -> StreamingResponse:
    """
    Handle streaming chat completions - enhanced with staff agent support.
    """
    
    try:
        # Check if staff agents are involved
        if request.staff_agents and len(request.staff_agents) > 0:
            return await stream_chat_completion_with_staff(request, thread_id)
        
        # Default to existing streaming logic
        return await stream_chat_completion_with_staff(request, thread_id)
        
    except Exception as e:
        logger.error(f"Streaming failed: {e}")
        return StreamingResponse(
            media_type="text/plain", 
            content=f"Error: {str(e)}"
        )

# Enhanced main completion endpoint
@chat_router.post("/completions", 
                summary="OpenAI v1 Compatible Chat Completions with Staff Agents",
                description="Process chat requests using enhanced staff agent coordination system")
async def chat_completions(request: ChatCompletionRequest) -> ChatCompletionResponse:
    """
    Enhanced chat completions endpoint that supports both traditional tools and staff agents.
    Maintains full OpenAI v1 compatibility while enabling sophisticated staff coordination.
    """
    
    try:
        # Validate request
        validated_request = validate_chat_request(request)
        
        # Generate or get thread_id
        thread_id = request.thread_id or str(uuid4())
        
        # Determine if this should be treated as a staff agent request
        is_staff_agent_request = (
            hasattr(validated_request, 'staff_agents') and 
            validated_request.staff_agents is not None and 
            len(validated_request.staff_agents) > 0
        )
        
        # Route to appropriate execution path
        if is_staff_agent_request:
            result = await execute_hotel_workflow_with_staff_agents(validated_request, thread_id)
        else:
            result = await execute_hotel_workflow_with_function_calling(validated_request, thread_id)
        
        # Convert to ChatCompletionResponse
        response = convert_staff_to_openai_response(
            StaffAgentResponse(**result),
            validated_request,
            thread_id
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Chat completion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Preserve all existing endpoints with enhanced capabilities
@chat_router.post("/completions/stream", 
                summary="OpenAI v1 Compatible Streaming Chat Completions",
                description="Streaming chat completions with staff agent support")
async def chat_completions_stream(request: ChatCompletionRequest) -> StreamingResponse:
    """
    Streaming chat completions endpoint with enhanced staff agent coordination.
    """
    
    try:
        validated_request = validate_chat_request(request)
        
        # Use enhanced streaming for staff agent support
        return await stream_chat_completion(validated_request, request.thread_id)
        
    except Exception as e:
        logger.error(f"Streaming completion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Backward compatibility endpoints
@chat_router.post("/completions/legacy", 
                summary="Legacy Chat Completions with Staff Agent Fallback",
                description="Legacy endpoint that routes requests to enhanced staff system")
async def chat_completions_legacy(request: ChatCompletionRequest) -> ChatCompletionResponse:
    """
    Legacy endpoint that always routes through the enhanced staff agent system.
    Ensures backward compatibility for clients using old tool-based approach.
    """
    
    try:
        # Force staff agent execution for legacy requests
        if not hasattr(request, 'staff_agents') or not request.staff_agents:
            # Auto-detect appropriate staff agents for legacy requests
            request.staff_agents = [
                {
                    "agent_id": "ONTO-FD-120012",
                    "staff_reference": "FD-0012",
                    "name": "Front Desk Staff Agent",
                    "department_code": "FD",
                    "authority_level": 2,
                    "skills": ["guest_communication", "reservation_management"]
                }
            ]
            logger.info("Auto-assigned front desk staff agent for legacy request")
        
        result = await execute_hotel_workflow_with_staff_agents(request, request.thread_id)
        
        return convert_staff_to_openai_response(
            StaffAgentResponse(**result),
            request,
            request.thread_id
        )
        
    except Exception as e:
        logger.error(f"Legacy completion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")