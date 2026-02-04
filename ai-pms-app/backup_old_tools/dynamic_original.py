# app/api/routes/dynamic.py
"""
Dynamic API routes - Single entry point for all natural language requests.
Handles workflow creation, execution, and resumption for pending human input.
Supports both native hotel format and OpenAI-compatible /invoke endpoint.
All responses are in English for consistency.
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from models.api.dynamic import DynamicRequest, OpenAIRequest, OpenAIResponse, ResumeRequest
from typing import Optional, Dict, Any, List, Union
from uuid import uuid4
import time
import json
import re

from workflows.dynamic.graph import dynamic_app
from tools.tool_registry import tool_registry
from core.config import settings
# agent_manager removed - using Neo4j agent_manager
# from agents.agent_manager import agent_manager

router = APIRouter()


class DynamicRequest(BaseModel):
    """
    Request model for natural language input
    """
    request_text: str
    request_source: str = "client"  # "client" or "employee"
    thread_id: Optional[str] = None  # Provide to resume existing workflow
    guest_language: str = "vi"
    additional_params: Optional[Dict[str, Any]] = None


class ResumeRequest(BaseModel):
    """
    Request model for resuming a pending workflow with human input
    """
    human_input: Dict[str, Any]


# OpenAI-compatible request/response models
class OpenAIMessage(BaseModel):
    role: str
    content: str
    name: Optional[str] = None


class OpenAIRequest(BaseModel):
    """
    OpenAI-compatible chat completion request
    """
    model: Optional[str] = None
    messages: List[OpenAIMessage]
    temperature: Optional[float] = 0.1
    max_tokens: Optional[int] = 4000
    stream: Optional[bool] = False
    thread_id: Optional[str] = None  # Custom extension for workflow persistence
    tools: Optional[List[Dict[str, Any]]] = None
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None


class OpenAIChoice(BaseModel):
    index: int
    message: Dict[str, Any]
    finish_reason: str
    logprobs: Optional[Dict[str, Any]] = None


class OpenAIUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class OpenAIResponse(BaseModel):
    """
    OpenAI-compatible chat completion response
    """
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[OpenAIChoice]
    usage: Optional[OpenAIUsage] = None
    
    # Custom extensions for hotel context
    thread_id: Optional[str] = None
    hotel_metadata: Optional[Dict[str, Any]] = None


# Conversion functions for OpenAI compatibility
def detect_language(text: str) -> str:
    """Simple language detection based on content"""
    vietnamese_chars = re.findall(r'[àáạảãâầấẩậẫăằắẳặẵèéẹẻẽêềếểệễìíịỉĩòóọỏõôồốổộỗơờớởợỡùúụủũưừứửựỡỳýỷỹđ]', text.lower())
    return "vi" if vietnamese_chars else "en"


def estimate_tokens(text: str) -> int:
    """Rough token estimation (4 chars per token as approximation)"""
    return max(1, len(text) // 4)


def detect_property_type_from_messages(messages: List[OpenAIMessage]) -> str:
    """Detect if request is for hotel or apartment based on message content"""
    
    # Get the last user message for analysis
    user_message = ""
    for msg in reversed(messages):
        if msg.role == "user":
            user_message = msg.content.lower()
            break
    
    # Apartment keywords
    apartment_keywords = [
        "apartment", "unit", "rent", "lease", "tenant", 
        "rental", "studio", "bedroom", "move-in", "application",
        "maintenance request", "fix", "repair", "community", "amenities"
    ]
    
    # Hotel keywords
    hotel_keywords = [
        "hotel", "room", "check-in", "check-out", "reservation",
        "booking", "guest", "stay", "night", "suite"
    ]
    
    # Score-based detection
    apartment_score = sum(1 for kw in apartment_keywords if kw in user_message)
    hotel_score = sum(1 for kw in hotel_keywords if kw in user_message)
    
    return "apartment" if apartment_score > hotel_score else "hotel"


def convert_openai_to_hotel_request(openai_request: OpenAIRequest) -> DynamicRequest:
    """Convert OpenAI format to internal hotel workflow format"""
    
    # Extract the last user message
    user_message = ""
    for msg in reversed(openai_request.messages):
        if msg.role == "user":
            user_message = msg.content
            break
    
    # Detect property type from messages
    property_type = detect_property_type_from_messages(openai_request.messages)
    
    # Build conversation context for internal processing
    context_parts = []
    for msg in openai_request.messages:
        if msg.role == "system":
            context_parts.append(f"System: {msg.content}")
        elif msg.role == "user":
            context_parts.append(f"User: {msg.content}")
        elif msg.role == "assistant":
            context_parts.append(f"Assistant: {msg.content}")
    
    # Convert to internal format
    return DynamicRequest(
        request_text=user_message,
        request_source="client",
        thread_id=openai_request.thread_id,
        guest_language=detect_language(user_message),
        additional_params={
            "openai_messages": [msg.dict() for msg in openai_request.messages],
            "conversation_context": "\n".join(context_parts),
            "temperature": openai_request.temperature,
            "max_tokens": openai_request.max_tokens,
            "tools": openai_request.tools,
            "tool_choice": openai_request.tool_choice,
            "model": openai_request.model,
            "property_type": property_type
        }
    )


def convert_hotel_to_openai_response(
    hotel_response: Dict[str, Any], 
    openai_request: OpenAIRequest
) -> OpenAIResponse:
    """Convert hotel workflow response to OpenAI format"""
    
    result_message = hotel_response.get("result_message", "I apologize, but I couldn't process your request.")
    
    return OpenAIResponse(
        id=f"chatcmpl-{uuid4().hex[:8]}",
        created=int(time.time()),
        model=openai_request.model or settings.AI_MODEL_NAME,
        choices=[OpenAIChoice(
            index=0,
            message={
                "role": "assistant",
                "content": result_message,
                # Include hotel-specific metadata in message
                "hotel_context": {
                    "thread_id": hotel_response.get("thread_id"),
                    "assigned_agent": hotel_response.get("assigned_agent"),
                    "workflow_status": hotel_response.get("status"),
                    "executed_tasks": hotel_response.get("messages", [])[-5:]  # Last 5 messages
                }
            },
            finish_reason="stop"
        )],
        usage=OpenAIUsage(
            prompt_tokens=estimate_tokens(hotel_response.get("request_text", "")),
            completion_tokens=estimate_tokens(result_message),
            total_tokens=0
        ),
        thread_id=hotel_response.get("thread_id"),
        hotel_metadata={
            "workflow_status": hotel_response.get("status"),
            "assigned_agent": hotel_response.get("assigned_agent"),
            "executed_tasks": hotel_response.get("messages", [])[-5:]  # Last 5 messages
        }
    )


def hotel_and_apartment_tools_to_openai_functions():
    """Convert hotel and apartment business tools to OpenAI function calling format"""
    
    return [
        {
            "type": "function",
            "function": {
                "name": "create_reservation",
                "description": "Create a new hotel reservation",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "guest_name": {"type": "string", "description": "Full name of the guest"},
                        "guest_email": {"type": "string", "description": "Email address of the guest"},
                        "checkin_date": {"type": "string", "description": "Check-in date (YYYY-MM-DD format)"},
                        "checkout_date": {"type": "string", "description": "Check-out date (YYYY-MM-DD format)"},
                        "number_of_guests": {"type": "integer", "description": "Number of guests"},
                        "room_type": {"type": "string", "description": "Type of room (deluxe, standard, suite)"}
                    },
                    "required": ["guest_name", "guest_email", "checkin_date", "checkout_date", "number_of_guests"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "search_rooms",
                "description": "Search for available rooms",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "checkin_date": {"type": "string", "description": "Check-in date (YYYY-MM-DD format)"},
                        "checkout_date": {"type": "string", "description": "Check-out date (YYYY-MM-DD format)"},
                        "number_of_guests": {"type": "integer", "description": "Number of guests"},
                        "room_type": {"type": "string", "description": "Preferred room type"}
                    },
                    "required": ["checkin_date", "checkout_date", "number_of_guests"]
                }
            }
        },
        {
            "type": "function", 
            "function": {
                "name": "get_booking_details",
                "description": "Get details of an existing booking",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "booking_id": {"type": "string", "description": "Booking ID or confirmation number"},
                        "guest_email": {"type": "string", "description": "Email address associated with booking"}
                    },
                    "required": ["booking_id"]
                }
            }
        },
        # Apartment-specific functions
        {
            "type": "function",
            "function": {
                "name": "search_apartments",
                "description": "Search for available apartment units",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "bedrooms": {"type": "integer", "description": "Number of bedrooms"},
                        "max_rent": {"type": "number", "description": "Maximum monthly rent"},
                        "property_id": {"type": "string", "description": "Property ID to filter"},
                        "unit_type": {"type": "string", "description": "Unit type (studio, one_bedroom, two_bedroom, three_bedroom)"},
                        "move_in_date": {"type": "string", "description": "Preferred move-in date (YYYY-MM-DD format)"}
                    },
                    "required": []
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "apply_for_lease",
                "description": "Submit lease application for apartment",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "unit_id": {"type": "string", "description": "Apartment unit ID"},
                        "tenant_info": {
                            "type": "object",
                            "description": "Tenant personal and financial information",
                            "properties": {
                                "first_name": {"type": "string", "description": "First name"},
                                "last_name": {"type": "string", "description": "Last name"},
                                "email": {"type": "string", "description": "Email address"},
                                "phone": {"type": "string", "description": "Phone number"},
                                "annual_income": {"type": "number", "description": "Annual income"},
                                "employer": {"type": "string", "description": "Current employer"},
                                "date_of_birth": {"type": "string", "description": "Date of birth (YYYY-MM-DD)"},
                                "emergency_contact_name": {"type": "string", "description": "Emergency contact name"},
                                "emergency_contact_phone": {"type": "string", "description": "Emergency contact phone"}
                            },
                            "required": ["first_name", "last_name", "email", "phone", "annual_income"]
                        },
                        "lease_start": {"type": "string", "description": "Lease start date (YYYY-MM-DD)"},
                        "lease_term_months": {"type": "integer", "description": "Lease term in months (6, 12, or 24)"},
                        "monthly_rent": {"type": "number", "description": "Monthly rent amount"}
                    },
                    "required": ["unit_id", "tenant_info", "lease_start", "lease_term_months"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "request_maintenance",
                "description": "Submit maintenance request for apartment",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "unit_id": {"type": "string", "description": "Apartment unit ID"},
                        "issue_type": {"type": "string", "description": "Type of maintenance issue (plumbing, electrical, hvac, appliance, structural, pest)"},
                        "description": {"type": "string", "description": "Detailed description of the maintenance issue"},
                        "priority": {"type": "string", "description": "Priority level (low, medium, high, emergency)"},
                        "tenant_id": {"type": "string", "description": "Tenant ID (if available)"}
                    },
                    "required": ["unit_id", "issue_type", "description"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_lease_details",
                "description": "Get comprehensive lease agreement details",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lease_id": {"type": "string", "description": "Lease agreement ID"}
                    },
                    "required": ["lease_id"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "process_lease_renewal",
                "description": "Process lease renewal request",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lease_id": {"type": "string", "description": "Current lease ID"},
                        "renewal_term_months": {"type": "integer", "description": "New lease term in months (6, 12, or 24)"},
                        "renewal_option": {"type": "string", "description": "Renewal type (standard, extended, month_to_month)"}
                    },
                    "required": ["lease_id", "renewal_term_months"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_property_occupancy",
                "description": "Get property occupancy rate and statistics",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "property_id": {"type": "string", "description": "Property ID"}
                    },
                    "required": ["property_id"]
                }
            }
        }
    ]


@router.post("/dynamic/invoke")
async def openai_compatible_invoke(request: OpenAIRequest):
    """
    OpenAI-compatible chat completion endpoint that uses hotel workflow engine.
    Maintains all hotel-specific features while providing standard OpenAI API format.
    """
    
    # Convert OpenAI format to internal format
    hotel_request = convert_openai_to_hotel_request(request)
    
    # Generate thread_id if not provided
    thread_id = request.thread_id or str(uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    # Create initial state for hotel workflow
    initial_state = {
        "request_text": hotel_request.request_text,
        "request_source": hotel_request.request_source,
        "guest_language": hotel_request.guest_language,
        "action_params": hotel_request.additional_params or {},
        "messages": [f"OpenAI request received: {hotel_request.request_text}"],
        "workflow_status": "received",
        "thread_id": thread_id,
        # Store full OpenAI message history for context
        "openai_messages": [msg.dict() for msg in request.messages]
    }
    
    try:
        # Execute hotel workflow
        async for output in dynamic_app.astream(initial_state, config):
            pass  # Workflow processing happens in the graph
        
        final_state = dynamic_app.get_state(config).value
        
        # Convert to OpenAI format
        response = convert_hotel_to_openai_response({
            "thread_id": thread_id,
            "status": final_state.get("workflow_status", "unknown"),
            "result_message": final_state.get("result_message"),
            "assigned_agent": final_state.get("assigned_agent_name"),
            "messages": final_state.get("messages", []),
            "request_text": hotel_request.request_text
        }, request)
        
        return response
        
    except Exception as e:
        # Return OpenAI-compatible error response
        return OpenAIResponse(
            id=f"error-{uuid4().hex[:8]}",
            created=int(time.time()),
            model=request.model or settings.AI_MODEL_NAME,
            choices=[OpenAIChoice(
                index=0,
                message={
                    "role": "assistant", 
                    "content": f"I apologize, but I encountered an error while processing your request: {str(e)}. Please try again or contact support if the issue persists."
                },
                finish_reason="error"
            )],
            usage=None
        )


@router.post("/dynamic/chat/completions")
async def openai_chat_completions(request: OpenAIRequest):
    """
    Alternative OpenAI-compatible endpoint following standard /v1/chat/completions format.
    """
    return await openai_compatible_invoke(request)


@router.post("/dynamic/invoke/stream")
async def openai_compatible_stream(request: OpenAIRequest):
    """
    Streaming version of OpenAI-compatible endpoint.
    Returns responses in Server-Sent Events format compatible with OpenAI clients.
    """
    
    if not request.stream:
        # Non-streaming version
        return await openai_compatible_invoke(request)
    
    hotel_request = convert_openai_to_hotel_request(request)
    thread_id = request.thread_id or str(uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    async def generate_stream():
        """Generate streaming response in OpenAI format"""
        
        # Send initial chunk with metadata
        initial_chunk = {
            "id": f"chatcmpl-{uuid4().hex[:8]}",
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": request.model or settings.AI_MODEL_NAME,
            "choices": [{"index": 0, "delta": {"role": "assistant"}}]
        }
        yield f"data: {json.dumps(initial_chunk)}\n\n"
        
        # Stream workflow execution updates
        async for output in dynamic_app.astream({
            "request_text": hotel_request.request_text,
            "request_source": hotel_request.request_source,
            "guest_language": hotel_request.guest_language,
            "action_params": hotel_request.additional_params or {},
            "messages": [f"OpenAI streaming request: {hotel_request.request_text}"],
            "workflow_status": "received",
            "thread_id": thread_id,
            "openai_messages": [msg.dict() for msg in request.messages]
        }, config):
            
            for node_name, node_output in output.items():
                if node_output and isinstance(node_output, dict):
                    result_msg = node_output.get("result_message")
                    if result_msg and result_msg.strip():
                        # Send content chunk
                        content_chunk = {
                            "id": f"chatcmpl-{uuid4().hex[:8]}",
                            "object": "chat.completion.chunk", 
                            "created": int(time.time()),
                            "model": request.model or settings.AI_MODEL_NAME,
                            "choices": [{"index": 0, "delta": {"content": result_msg}}]
                        }
                        yield f"data: {json.dumps(content_chunk)}\n\n"
        
        # Final chunk with usage
        final_state = dynamic_app.get_state(config).value
        result_message = final_state.get("result_message", "")
        
        usage_chunk = {
            "id": f"chatcmpl-{uuid4().hex[:8]}",
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": request.model or settings.AI_MODEL_NAME,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            "usage": {
                "prompt_tokens": estimate_tokens(hotel_request.request_text),
                "completion_tokens": estimate_tokens(result_message),
                "total_tokens": estimate_tokens(hotel_request.request_text) + estimate_tokens(result_message)
            },
            "hotel_metadata": {
                "thread_id": thread_id,
                "workflow_status": final_state.get("workflow_status"),
                "assigned_agent": final_state.get("assigned_agent_name")
            }
        }
        yield f"data: {json.dumps(usage_chunk)}\n\n"
        
        # Signal end of stream
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate_stream(), 
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*"
        }
    )


@router.get("/dynamic/tools")
async def get_available_tools():
    """
    Get available hotel tools in OpenAI function calling format.
    """
    return {
        "tools": hotel_and_apartment_tools_to_openai_functions(),
        "model": settings.AI_MODEL_NAME,
        "description": "Hotel AI business tools for reservations, room management, and guest services"
    }


@router.post("/dynamic/request")
async def dynamic_request(request: DynamicRequest):
    """
    Main endpoint for processing natural language requests.
    Creates a new workflow thread or resumes an existing one.
    """
    # Generate new thread_id if not provided
    thread_id = request.thread_id or str(uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    # Initial state for new workflow
    initial_state = {
        "request_text": request.request_text,
        "request_source": request.request_source,
        "guest_language": request.guest_language,
        "action_params": request.additional_params or {},
        "messages": [f"Request received from {request.request_source}: {request.request_text}"],
        "workflow_status": "received",
        "thread_id": thread_id
    }

    try:
        # Stream the workflow execution
        async for output in dynamic_app.astream(initial_state, config):
            pass  # Processing happens in the graph

        # Get final state after execution
        final_state = dynamic_app.get_state(config).value

        response = {
            "thread_id": thread_id,
            "status": final_state.get("workflow_status", "unknown"),
            "result_message": final_state.get("result_message"),
            "assigned_agent": final_state.get("assigned_agent_name"),
            "messages": final_state.get("messages", [])
        }

        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")


@router.post("/dynamic/resume/{thread_id}")
async def resume_workflow(thread_id: str, request: ResumeRequest):
    """
    Resume a workflow that is in pending_human state.
    Provides human input to continue processing.
    """
    config = {"configurable": {"thread_id": thread_id}}

    # Check if thread exists
    current_state = dynamic_app.get_state(config)
    if not current_state.value:
        raise HTTPException(status_code=404, detail="Workflow thread not found")

    if current_state.value.get("workflow_status") != "pending_human":
        raise HTTPException(status_code=400, detail="Workflow is not pending human input")

    # Update state with human input
    updated_state = current_state.value.copy()
    updated_state.update(request.human_input)
    updated_state["pending_human"] = False
    updated_state["workflow_status"] = "resumed"
    updated_state["messages"].append(f"Human input received: {request.human_input}")

    # Update the checkpoint
    dynamic_app.update_state(config, updated_state)

    # Continue execution
    try:
        async for output in dynamic_app.astream(None, config):
            pass

        final_state = dynamic_app.get_state(config).value

        return {
            "thread_id": thread_id,
            "status": final_state.get("workflow_status"),
            "result_message": final_state.get("result_message"),
            "messages": final_state.get("messages", [])
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow resume failed: {str(e)}")


@router.get("/debug/thread/{thread_id}")
async def debug_thread(thread_id: str):
    """
    Debug endpoint - View current state of a workflow thread
    Only for development/testing
    """
    config = {"configurable": {"thread_id": thread_id}}
    state = dynamic_app.get_state(config)

    if not state.value:
        raise HTTPException(status_code=404, detail="Thread not found")

    return {
        "thread_id": thread_id,
        "state": state.value
    }


@router.get("/v1/models")
async def list_models():
    """
    List available models in OpenAI-compatible format.
    Returns the AM-Hotel model as configured.
    No authentication required.
    """
    return {
        "object": "list",
        "data": [
            {
                "id": settings.AI_MODEL_NAME,
                "object": "model",
                "created": int(time.time()),
                "owned_by": "hotel-ai-system"
            }
        ]
    }


@router.get("/v1/models/{model_id}")
async def get_model(model_id: str):
    """
    Get details of a specific model.
    No authentication required.
    """
    if model_id != settings.AI_MODEL_NAME:
        raise HTTPException(status_code=404, detail="Model not found")
    
    return {
        "id": settings.AI_MODEL_NAME,
        "object": "model", 
        "created": int(time.time()),
        "owned_by": "hotel-ai-system"
    }