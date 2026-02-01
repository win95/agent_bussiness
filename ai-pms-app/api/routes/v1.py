"""
OpenAI API v1 Compatible Routes
Full specification compliance for frontend integration
Maintains dual interface with existing hotel functionality
"""

import asyncio
import logging
import json
import time
from uuid import uuid4
from typing import Dict, Any, List, Optional, Union

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from models.api.openai_v1 import (
    ChatCompletionRequest, ChatCompletionResponse, ChatCompletionChunk,
    ModelList, ModelInfo, ErrorResponse, OpenAIError,
    validate_chat_request, OpenAIErrorException, ChatMessage, ToolCall
)
from models.api.dynamic import DynamicRequest
from workflows.dynamic.graph import dynamic_app
from workflows.dynamic.function_calling_nodes import (
    analyze_function_calling_request, execute_hotel_function_calls,
    generate_function_calling_response, route_to_function_calling_flow,
    validate_function_calling_request
)
from core.config import settings
from tools.tool_registry import tool_registry
from api.handlers.function_calling import FunctionCallingHandler
from api.handlers.tool_execution import ToolExecutionEngine
from api.handlers.result_processing import ConversationManager
from api.streaming.chat_chunks import StreamingManager

logger = logging.getLogger(__name__)

# Create router with /v1 prefix
v1_router = APIRouter(prefix="/v1", tags=["OpenAI v1 API"])


# Utility Functions
def estimate_tokens(text: str) -> int:
    """Rough token estimation (4 chars per token as approximation)"""
    if not text:
        return 0
    return max(1, len(text) // 4)


def convert_openai_v1_to_hotel_request(request: ChatCompletionRequest) -> DynamicRequest:
    """Convert OpenAI v1 format to internal hotel workflow format"""
    
    # Extract the last user message as the primary request
    user_message = ""
    for msg in reversed(request.messages):
        if msg.role == "user":
            user_message = msg.content or ""
            break
    
    # Build conversation context for internal processing
    context_parts = []
    for msg in request.messages:
        if msg.role == "system":
            context_parts.append(f"System: {msg.content or ''}")
        elif msg.role == "user":
            context_parts.append(f"User: {msg.content or ''}")
        elif msg.role == "assistant":
            if msg.content:
                context_parts.append(f"Assistant: {msg.content}")
            if msg.tool_calls:
                tool_descriptions = [f"Called {tc.function.name}" for tc in msg.tool_calls]
                context_parts.append(f"Assistant Tools: {', '.join(tool_descriptions)}")
    
    # Detect language from content
    def detect_language(text: str) -> str:
        import re
        vietnamese_chars = re.findall(r'[àáạảãâầấẩậẫăằắẳặẵèéẹẻẽêềếểệễìíịỉĩòóọỏõôồốổộỗơờớởợỡùúụủũưừứửựỡỳýỷỹđ]', text.lower())
        return "vi" if vietnamese_chars else "en"
    
    # Convert tools to hotel format if present
    hotel_tools = None
    if request.tools:
        hotel_tools = []
        for tool in request.tools:
            if tool.function:
                hotel_tools.append({
                    "name": tool.function.name,
                    "description": tool.function.description,
                    "parameters": tool.function.parameters.dict() if tool.function.parameters else {}
                })
    
    return DynamicRequest(
        request_text=user_message,
        request_source="client",  # Assume client for OpenAI API
        thread_id=request.thread_id,  # Custom extension
        guest_language=detect_language(user_message),
        additional_params={
            "openai_v1_request": request.dict(),
            "conversation_context": "\n".join(context_parts),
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
            "response_format": request.response_format.dict() if request.response_format else None,
            "seed": request.seed,
            "user": request.user,
            "metadata": request.metadata,
            "store": request.store,
            "parallel_tool_calls": request.parallel_tool_calls
        }
    )


def convert_hotel_to_openai_v1_response(
    hotel_response: Dict[str, Any], 
    request: ChatCompletionRequest,
    thread_id: str
) -> ChatCompletionResponse:
    """Convert hotel workflow response to OpenAI v1 format"""
    
    result_message = hotel_response.get("result_message", "I apologize, but I couldn't process your request.")
    final_state = hotel_response.get("final_state", {})
    
    # Calculate usage
    prompt_text = request.messages[-1].content if request.messages else ""
    prompt_tokens = estimate_tokens(prompt_text)
    completion_tokens = estimate_tokens(result_message)
    total_tokens = prompt_tokens + completion_tokens
    
    # Create choice
    choice = {
        "index": 0,
        "message": {
            "role": "assistant",
            "content": result_message
        },
        "finish_reason": "stop"
    }
    
    # Add tool calls if present
    tool_calls = hotel_response.get("tool_calls")
    if tool_calls:
        choice["tool_calls"] = tool_calls
        choice["finish_reason"] = "tool_calls"
    
    # Build response
    response_data = {
        "id": f"chatcmpl-{uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": request.model or "hotel-ai",
        "choices": [choice],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        },
        "system_fingerprint": f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
        "service_tier": request.service_tier
    }
    
    # Add hotel metadata for extended functionality
    hotel_metadata = {
        "thread_id": thread_id,
        "assigned_agent": hotel_response.get("assigned_agent"),
        "workflow_status": hotel_response.get("status"),
        "executed_tasks": hotel_response.get("messages", [])[-5:],  # Last 5 messages
        "property_type": final_state.get("property_type"),
        "conversion_funnel": final_state.get("conversion_funnel"),
        "processing_time": final_state.get("processing_time")
    }
    response_data["hotel_metadata"] = hotel_metadata
    
    return ChatCompletionResponse(**response_data)


# Core Endpoints

@v1_router.post("/chat/completions", 
                response_model=Union[ChatCompletionResponse, ErrorResponse],
                responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
async def chat_completions_v1(request: ChatCompletionRequest, http_request: Request):
    """
    OpenAI v1 compatible chat completions endpoint.
    Full specification compliance with complete function calling pipeline.
    Hotel workflow integration with agent assignment and tracking.
    """
    
    try:
        # Validate request
        validate_chat_request(request)
        
        # Generate thread_id if not provided
        thread_id = request.thread_id or str(uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        
        # Create enhanced initial state for function calling
        user_content = request.messages[-1].content if request.messages else ""
        initial_state = {
            "request_text": user_content,
            "request_source": "client", 
            "guest_language": detect_language(user_content),
            "action_params": {
                "openai_v1_request": request.dict(),
                "temperature": request.temperature,
                "max_tokens": request.max_tokens or request.max_completion_tokens,
                "tools": request.tools,
                "tool_choice": request.tool_choice,
                "parallel_tool_calls": request.parallel_tool_calls
            },
            "messages": [f"OpenAI v1 function calling request received"],
            "workflow_status": "function_calling_routing",
            "thread_id": thread_id,
            "openai_v1_request": request.dict()
        }
        
        # Route to function calling flow
        routed_state = await route_to_function_calling_flow(initial_state)
        
        # Handle streaming vs non-streaming
        if request.stream:
            return await stream_function_calling_v1(request, routed_state, thread_id, config)
        
        # Execute function calling workflow (non-streaming)
        start_time = time.time()
        
        # Route to function calling analysis
        analyzed_state = await analyze_function_calling_request(routed_state)
        
        if analyzed_state.get('function_calling_enabled'):
            # Execute function calls
            executed_state = await execute_hotel_function_calls(analyzed_state)
        else:
            # Use standard hotel workflow
            executed_state = await execute_standard_hotel_workflow(analyzed_state)
        
        # Generate final response
        final_state = await generate_function_calling_response(executed_state)
        processing_time = time.time() - start_time
        
        # Create final OpenAI v1 response
        response_data = {
            "result_message": final_state.get("result_message", {}).get('content') if final_state.get("result_message") else "I've processed your request.",
            "assigned_agent": final_state.get("assigned_agent"),
            "function_calling_metadata": final_state.get("function_calling_metadata", {}),
            "usage_metadata": final_state.get("usage_metadata", {}),
            "workflow_status": final_state.get("workflow_status", "completed"),
            "processing_time": processing_time,
            "final_conversation": final_state.get("final_conversation", [])
        }
        
        response = convert_hotel_to_openai_v1_function_response(response_data, request, thread_id)
        return response
        
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": f"Invalid request: {str(e)}",
                    "type": "invalid_request_error"
                }
            }
        )
    except OpenAIErrorException as e:
        logger.error(f"OpenAI API error: {e.message}")
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": e.message,
                    "type": e.type,
                    "param": e.param,
                    "code": e.code
                }
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": "Internal server error",
                    "type": "internal_server_error"
                }
            }
        )
    except OpenAIErrorException as e:
        logger.error(f"OpenAI API error: {e.message}")
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": e.message,
                    "type": e.type,
                    "param": e.param,
                    "code": e.code
                }
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in chat completions: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": "Internal server error",
                    "type": "internal_server_error"
                }
            }
        )


async def stream_chat_completions_v1(
    request: ChatCompletionRequest, 
    hotel_request: DynamicRequest, 
    thread_id: str, 
    config: Dict[str, Any]
) -> StreamingResponse:
    """Handle streaming chat completions with OpenAI v1 format"""
    
    async def generate_stream():
        """Generate streaming response in OpenAI v1 format"""
        
        # Send initial chunk with role
        initial_chunk = ChatCompletionChunk(
            id=f"chatcmpl-{uuid4().hex}",
            created=int(time.time()),
            model=request.model or "hotel-ai",
            choices=[{
                "index": 0,
                "delta": {"role": "assistant"},
                "finish_reason": None
            }],
            system_fingerprint=f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
            service_tier=request.service_tier
        )
        yield f"data: {initial_chunk.model_dump_json()}\n\n"
        
        # Execute hotel workflow and stream updates
        start_time = time.time()
        full_content = ""
        
        async for output in dynamic_app.astream({
            "request_text": hotel_request.request_text,
            "request_source": hotel_request.request_source,
            "guest_language": hotel_request.guest_language,
            "action_params": hotel_request.additional_params or {},
            "messages": [f"OpenAI v1 streaming request: {hotel_request.request_text}"],
            "workflow_status": "received",
            "thread_id": thread_id,
            "openai_v1_request": request.dict()
        }, config):
            
            for node_name, node_output in output.items():
                if node_output and isinstance(node_output, dict):
                    result_msg = node_output.get("result_message")
                    if result_msg and result_msg.strip():
                        # Send content chunk
                        content_chunk = ChatCompletionChunk(
                            id=f"chatcmpl-{uuid4().hex}",
                            created=int(time.time()),
                            model=request.model or "hotel-ai",
                            choices=[{
                                "index": 0,
                                "delta": {"content": result_msg},
                                "finish_reason": None
                            }],
                            system_fingerprint=f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
                            service_tier=request.service_tier
                        )
                        yield f"data: {content_chunk.model_dump_json()}\n\n"
                        full_content += result_msg
        
        processing_time = time.time() - start_time
        final_state = dynamic_app.get_state(config).value
        
        # Final chunk with usage and finish_reason
        prompt_text = request.messages[-1].content if request.messages else ""
        prompt_tokens = estimate_tokens(prompt_text)
        completion_tokens = estimate_tokens(full_content)
        total_tokens = prompt_tokens + completion_tokens
        
        final_chunk = ChatCompletionChunk(
            id=f"chatcmpl-{uuid4().hex}",
            created=int(time.time()),
            model=request.model or "hotel-ai",
            choices=[{
                "index": 0,
                "delta": {},
                "finish_reason": "stop"
            }],
            usage={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens
            },
            system_fingerprint=f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
            service_tier=request.service_tier
        )
        
        # Add hotel metadata to final chunk
        if request.stream_options and request.stream_options.include_usage:
            final_chunk_dict = final_chunk.model_dump()
            final_chunk_dict["hotel_metadata"] = {
                "thread_id": thread_id,
                "assigned_agent": final_state.get("assigned_agent_name"),
                "workflow_status": final_state.get("workflow_status"),
                "processing_time": processing_time
            }
            yield f"data: {json.dumps(final_chunk_dict)}\n\n"
        else:
            yield f"data: {final_chunk.model_dump_json()}\n\n"
        
        # Signal end of stream
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate_stream(), 
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Content-Type": "text/plain; charset=utf-8"
        }
    )


# Model Management Endpoints

@v1_router.get("/models", response_model=ModelList)
async def list_models():
    """
    List available models in OpenAI v1 format.
    Returns hotel-ai model with appropriate metadata.
    """
    return ModelList(
        data=[
            ModelInfo(
                id="hotel-ai",
                object="model",
                created=int(time.time()),
                owned_by="hotel-ai-system"
            )
        ]
    )


# Helper functions for function calling workflow
async def execute_standard_hotel_workflow(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Execute standard hotel workflow when function calling is not used"""
    # Use existing hotel workflow
    async for output in dynamic_app.astream(state, {"configurable": {"thread_id": state.get("thread_id")}}):
        pass
    
    final_state = dynamic_app.get_state({"configurable": {"thread_id": state.get("thread_id")}}).value
    return final_state


async def stream_function_calling_v1(request: ChatCompletionRequest, state: DynamicWorkflowState, thread_id: str, config: Dict[str, Any]):
    """Handle streaming function calls"""
    from api.streaming.chat_chunks import StreamingManager
    streaming_manager = StreamingManager()
    
    async def generate_chunks():
        # Stream tool calls if any
        tool_calls = state.get('pending_tool_calls', [])
        if tool_calls:
            async for chunk in streaming_manager.stream_function_calling_response(
                tool_calls, thread_id, request.model
            ):
                yield chunk
        
        # Stream final response
        final_state = await generate_function_calling_response(state)
        usage = final_state.get('usage_metadata')
        
        final_chunk = {
            "id": f"chatcmpl-{uuid4().hex}",
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": request.model,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            "usage": usage
        }
        yield f"data: {json.dumps(final_chunk)}\n\n"
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate_chunks(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*"
        }
    )


def convert_hotel_to_openai_v1_function_response(
    response_data: Dict[str, Any], 
    request: ChatCompletionRequest,
    thread_id: str
) -> ChatCompletionResponse:
    """Convert hotel function calling response to OpenAI v1 format"""
    
    result_message = response_data.get("result_message", "I've processed your request.")
    tool_calls = []
    final_conversation = response_data.get("final_conversation", [])
    
    # Extract tool calls from conversation
    for msg in final_conversation:
        if msg.role == "assistant" and hasattr(msg, 'tool_calls') and msg.tool_calls:
            tool_calls = msg.tool_calls
            break
    
    return ChatCompletionResponse(
        id=f"chatcmpl-{uuid4().hex}",
        created=int(time.time()),
        model=request.model or "hotel-ai",
        choices=[{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": result_message,
                "tool_calls": [tc.dict() for tc in tool_calls] if tool_calls else None
            },
            "finish_reason": "stop"
        }],
        usage=response_data.get("usage_metadata"),
        system_fingerprint=f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
        service_tier=request.service_tier or "default",
        thread_id=thread_id,
        hotel_metadata={
            "workflow_status": response_data.get("workflow_status"),
            "assigned_agent": response_data.get("assigned_agent"),
            "function_calling_metadata": response_data.get("function_calling_metadata"),
            "processing_time": response_data.get("processing_time")
        }
    )


@v1_router.get("/models/{model_id}", 
               response_model=ModelInfo,
               responses={404: {"model": ErrorResponse}})
async def get_model(model_id: str):
    """
    Get details of a specific model.
    Returns model information for hotel-ai system.
    """
    available_models = ["hotel-ai"]
    
    if model_id not in available_models:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "message": f"Model '{model_id}' not found",
                    "type": "model_not_found",
                    "param": "model_id"
                }
            }
        )
    
    return ModelInfo(
        id=model_id,
        object="model",
        created=int(time.time()),
        owned_by="hotel-ai-system"
    )


# Tools Endpoint for Function Calling

@v1_router.get("/tools")
async def get_available_tools():
    """
    Get available tools in OpenAI function calling format.
    Returns hotel business tools as OpenAI functions.
    """
    try:
        # Get tools from registry and convert to OpenAI format
        tools_from_registry = tool_registry.get_all_tools()
        openai_tools = []
        
        for tool_name, tool_instance in tools_from_registry.items():
            if hasattr(tool_instance, 'get_openai_schema'):
                schema = tool_instance.get_openai_schema()
                openai_tools.append(schema)
        
        return {
            "object": "list",
            "data": openai_tools,
            "model": "hotel-ai",
            "description": "Hotel AI business tools for reservations, room management, and guest services"
        }
        
    except Exception as e:
        logger.error(f"Error getting tools: {e}")
        return {
            "object": "list", 
            "data": [],
            "model": "hotel-ai",
            "description": "Tools temporarily unavailable"
        }