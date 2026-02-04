"""
OpenAI v1 Chat Completions Endpoint
Clean implementation with full specification compliance
Replaces the old dynamic API with standard OpenAI v1 interface
"""

import asyncio
import logging
import time
import json
import re
from uuid import uuid4
from typing import Dict, Any, List, Optional, Union, AsyncGenerator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from models.api.openai_v1 import (
    ChatCompletionRequest, ChatCompletionResponse, ChatCompletionChunk,
    ErrorResponse, validate_chat_request, OpenAIErrorException, ChatMessage, ToolCall
)
from models.api.dynamic import DynamicRequest
from workflows.dynamic.graph import dynamic_app
from api.handlers.function_calling import FunctionCallingHandler
from api.handlers.tool_execution import ToolExecutionEngine
from api.handlers.result_processing import ConversationManager
# from tools.tool_registry import tool_registry  # Temporarily disabled
from core.config import settings

logger = logging.getLogger(__name__)

# Create router
chat_router = APIRouter(tags=["OpenAI v1 Chat"])


# Utility Functions
def detect_language(text: str) -> str:
    """Detect language from text content"""
    vietnamese_chars = re.findall(r'[àáạảãâầấẩậẫăằắẳặẵèéẹẻẽêềếểệễìíịỉĩòóọỏõôồốổộỗơờớởợỡùúụủũưừứửựỡỳýỷỹđ]', text.lower())
    return "vi" if vietnamese_chars else "en"


def estimate_tokens(text: str) -> int:
    """Rough token estimation (4 chars per token as approximation)"""
    if not text:
        return 0
    return max(1, len(text) // 4)


def convert_openai_to_hotel_request(request: ChatCompletionRequest) -> DynamicRequest:
    """Convert OpenAI v1 format to internal hotel workflow format"""
    
    # Extract the last user message as the primary request
    user_message = ""
    for msg in reversed(request.messages):
        if msg.role == "user":
            user_message = msg.content or ""
            break
    
    # Detect language
    guest_language = detect_language(user_message)
    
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
        request_source="client",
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
            "response_format": request.response_format.dict() if request.response_format else None,
            "seed": request.seed,
            "user": request.user,
            "metadata": request.metadata,
            "store": request.store,
            "parallel_tool_calls": request.parallel_tool_calls
        }
    )


def convert_hotel_to_openai_response(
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
        choice["message"]["tool_calls"] = tool_calls
        choice["finish_reason"] = "tool_calls"
    
    # Build response
    response = ChatCompletionResponse(
        id=f"chatcmpl-{uuid4().hex}",
        object="chat.completion",
        created=int(time.time()),
        model=request.model or "hotel-ai",
        choices=[choice],
        usage={
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        },
        system_fingerprint=f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
        service_tier=request.service_tier
    )
    
    # Add hotel metadata for extended functionality
    response.thread_id = thread_id
    response.hotel_metadata = {
        "thread_id": thread_id,
        "assigned_agent": hotel_response.get("assigned_agent"),
        "workflow_status": hotel_response.get("status"),
        "executed_tasks": hotel_response.get("messages", [])[-5:],
        "property_type": final_state.get("property_type"),
        "conversion_funnel": final_state.get("conversion_funnel"),
        "processing_time": final_state.get("processing_time")
    }
    
    return response


async def execute_hotel_workflow_with_function_calling(
    request: ChatCompletionRequest,
    thread_id: str
) -> Dict[str, Any]:
    """Execute hotel workflow with integrated function calling"""
    
    try:
        # Initialize function calling components
        function_handler = FunctionCallingHandler()
        tool_engine = ToolExecutionEngine()
        conversation_manager = ConversationManager()
        
        # Convert to hotel format
        hotel_request = convert_openai_to_hotel_request(request)
        
        # Determine if function calling should be used
        should_use_tools, confidence, reasoning = await function_handler.should_use_function_calling(
            request, request.messages
        )
        
        logger.info(f"Function calling decision: {should_use_tools} (confidence: {confidence:.2f}) - {reasoning}")
        
        if should_use_tools and request.tools:
            # Generate tool calls
            tool_calls = await function_handler.generate_tool_calls(
                request, request.messages
            )
            
            if tool_calls:
                # Execute tools
                tool_result_messages, execution_metadata = await tool_engine.execute_tool_calls(
                    tool_calls,
                    parallel=request.parallel_tool_calls,
                    thread_id=thread_id
                )
                
                # Prepare conversation context
                conversation = request.messages.copy()
                
                # Add assistant message with tool calls
                assistant_message = ChatMessage(
                    role="assistant",
                    content=None,
                    tool_calls=tool_calls
                )
                conversation.append(assistant_message)
                
                # Add tool result messages
                for tool_result in tool_result_messages:
                    conversation.append(tool_result)
                
                # Generate final response using hotel workflow
                workflow_state = {
                    "request_text": hotel_request.request_text,
                    "request_source": hotel_request.request_source,
                    "guest_language": hotel_request.guest_language,
                    "action_params": hotel_request.additional_params or {},
                    "messages": [msg.content for msg in conversation if msg.content],
                    "workflow_status": "function_calling_complete",
                    "thread_id": thread_id,
                    "tool_calls": [tc.dict() for tc in tool_calls],
                    "tool_results": [tr.dict() for tr in tool_result_messages],
                    "execution_metadata": execution_metadata
                }
                
                # Execute standard workflow to generate natural language response
                final_state = await dynamic_app.ainvoke(
                    workflow_state,
                    config={"configurable": {"thread_id": thread_id}}
                )
                
                return {
                    "result_message": final_state.get("result_message", "I've completed your request."),
                    "assigned_agent": execution_metadata.get("assigned_agent"),
                    "tool_calls": [tc.dict() for tc in tool_calls],
                    "final_state": final_state,
                    "function_calling_metadata": {
                        "enabled": True,
                        "confidence": confidence,
                        "tool_calls_executed": len(tool_calls),
                        "execution_metadata": execution_metadata
                    }
                }
        
        # No function calling - use standard hotel workflow
        workflow_state = {
            "request_text": hotel_request.request_text,
            "request_source": hotel_request.request_source,
            "guest_language": hotel_request.guest_language,
            "action_params": hotel_request.additional_params or {},
            "messages": [hotel_request.request_text],
            "workflow_status": "processing",
            "thread_id": thread_id
        }
        
        final_state = await dynamic_app.ainvoke(
            workflow_state,
            config={"configurable": {"thread_id": thread_id}}
        )
        
        return {
            "result_message": final_state.get("result_message", "I've processed your request."),
            "assigned_agent": final_state.get("assigned_agent"),
            "tool_calls": None,
            "final_state": final_state,
            "function_calling_metadata": {
                "enabled": False,
                "confidence": confidence,
                "reasoning": reasoning
            }
        }
        
    except Exception as e:
        logger.error(f"Workflow execution failed: {e}")
        return {
            "result_message": "I encountered an error processing your request. Please try again.",
            "assigned_agent": None,
            "tool_calls": None,
            "final_state": {"error": str(e)},
            "function_calling_metadata": {
                "enabled": False,
                "error": str(e)
            }
        }


async def stream_chat_completion(
    request: ChatCompletionRequest,
    thread_id: str
) -> StreamingResponse:
    """Handle streaming chat completions"""
    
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
        
        # Execute workflow (non-streaming for now, but we stream the result)
        result = await execute_hotel_workflow_with_function_calling(request, thread_id)
        result_message = result.get("result_message", "")
        
        # Stream response content
        if result_message:
            content_chunk = ChatCompletionChunk(
                id=f"chatcmpl-{uuid4().hex}",
                created=int(time.time()),
                model=request.model or "hotel-ai",
                choices=[{
                    "index": 0,
                    "delta": {"content": result_message},
                    "finish_reason": None
                }],
                system_fingerprint=f"fp_hotel_ai_{settings.ENVIRONMENT or 'dev'}",
                service_tier=request.service_tier
            )
            yield f"data: {content_chunk.model_dump_json()}\n\n"
        
        # Final chunk with usage and finish_reason
        prompt_text = request.messages[-1].content if request.messages else ""
        prompt_tokens = estimate_tokens(prompt_text)
        completion_tokens = estimate_tokens(result_message)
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
        
        # Add hotel metadata if stream_options include usage
        if request.stream_options and request.stream_options.include_usage:
            chunk_dict = final_chunk.model_dump()
            chunk_dict["hotel_metadata"] = {
                "thread_id": thread_id,
                "assigned_agent": result.get("assigned_agent"),
                "function_calling_metadata": result.get("function_calling_metadata")
            }
            yield f"data: {json.dumps(chunk_dict)}\n\n"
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


# Main Endpoint
@chat_router.post("/chat/completions",
                  response_model=Union[ChatCompletionResponse, ErrorResponse],
                  responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
async def chat_completions(request: ChatCompletionRequest, http_request: Request):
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
        
        # Handle streaming vs non-streaming
        if request.stream:
            return await stream_chat_completion(request, thread_id)
        
        # Execute workflow (non-streaming)
        start_time = time.time()
        result = await execute_hotel_workflow_with_function_calling(request, thread_id)
        processing_time = time.time() - start_time
        
        # Create OpenAI v1 response
        response = convert_hotel_to_openai_response(result, request, thread_id)
        
        # Add processing time to metadata
        if response.hotel_metadata:
            response.hotel_metadata["processing_time"] = processing_time
        
        logger.info(f"Chat completion processed in {processing_time:.2f}s for thread {thread_id}")
        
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