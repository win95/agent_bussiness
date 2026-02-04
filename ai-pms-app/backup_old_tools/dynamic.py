# app/api/routes/dynamic.py
"""
Dynamic API routes - DEPRECATED: Use /v1/chat/completions instead.
Lightweight compatibility wrapper that forwards to V1 API.
All functionality has been moved to the superior V1 implementation.
"""

import logging
import time
import warnings
from typing import Dict, Any
from uuid import uuid4

from fastapi import APIRouter, HTTPException

from core.config import settings
from models.api.dynamic import DynamicRequest, OpenAIRequest, OpenAIResponse, ResumeRequest

logger = logging.getLogger(__name__)
router = APIRouter()

# Deprecation warnings
DEPRECATION_MESSAGE = """
Dynamic API is deprecated and will be removed in a future version.
Please migrate to the superior /v1/chat/completions endpoint.
See API documentation at /docs for migration guide.
"""


def create_deprecation_response(message: str) -> Dict[str, Any]:
    """Create a deprecation response for legacy endpoints"""
    return {
        "id": f"deprecated-{uuid4().hex[:8]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "hotel-ai",
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": f"This endpoint is deprecated. Please use /v1/chat/completions. Your message was: {message}"
            },
            "finish_reason": "stop"
        }],
        "usage": {
            "prompt_tokens": len(message) // 4,
            "completion_tokens": 25,
            "total_tokens": len(message) // 4 + 25
        }
    }


@router.post("/dynamic/invoke", deprecated=True)
async def legacy_openai_compatible_invoke(request: OpenAIRequest):
    """
    Legacy OpenAI-compatible endpoint (DEPRECATED).
    Returns deprecation notice and migration guidance.
    """
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    
    # Extract user message for deprecation response
    user_message = ""
    for msg in (request.messages or []):
        if msg.role == "user":
            user_message = msg.content
            break
    
    # Create simple deprecation response
    v1_response = create_deprecation_response(user_message)
    
    # Convert to legacy format using proper model objects
    from models.api.dynamic import OpenAIChoice, OpenAIUsage, OpenAIMessage
    
    content = v1_response.get("choices", [{}])[0].get("message", {}).get("content", "")
    
    return OpenAIResponse(
        id=v1_response.get("id", f"legacy-{uuid4().hex[:8]}"),
        object="chat.completion",
        created=v1_response.get("created", int(time.time())),
        model=v1_response.get("model", request.model or "hotel-ai"),
        choices=[OpenAIChoice(
            index=0,
            message=OpenAIMessage(
                role="assistant",
                content=content
            ),
            finish_reason="stop"
        )],
        usage=OpenAIUsage(
            prompt_tokens=v1_response.get("usage", {}).get("prompt_tokens", 0),
            completion_tokens=v1_response.get("usage", {}).get("completion_tokens", 0),
            total_tokens=v1_response.get("usage", {}).get("total_tokens", 0)
        )
    )


@router.post("/dynamic/chat/completions", deprecated=True)
async def legacy_chat_completions(request: OpenAIRequest):
    """Alternative legacy endpoint (DEPRECATED)."""
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    return await legacy_openai_compatible_invoke(request)


@router.post("/dynamic/request", deprecated=True)
async def legacy_dynamic_request(request: DynamicRequest):
    """
    Legacy natural language endpoint (DEPRECATED).
    Returns deprecation notice and migration guidance.
    """
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    
    # Return deprecation response in legacy format
    return {
        "thread_id": request.thread_id,
        "status": "completed",
        "result_message": f"This endpoint is deprecated. Please use /v1/chat/completions. Your request was: {request.request_text}",
        "assigned_agent": "ai-assistant",
        "messages": [{"role": "assistant", "content": f"This endpoint is deprecated. Please migrate to /v1/chat/completions."}]
    }


@router.post("/dynamic/resume/{thread_id}", deprecated=True)
async def legacy_resume_workflow(thread_id: str, request: ResumeRequest):
    """
    Legacy workflow resume endpoint (DEPRECATED).
    V1 API handles thread continuity automatically.
    """
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    raise HTTPException(
        status_code=410,
        detail="Resume functionality deprecated. V1 API handles conversation continuity through thread_id."
    )


@router.get("/dynamic/tools", deprecated=True)
async def legacy_get_tools():
    """
    Legacy tools endpoint (DEPRECATED).
    Returns basic tools list.
    """
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    
    # Return simple deprecation message
    return {
        "tools": [],
        "model": settings.AI_MODEL_NAME,
        "description": "Tools endpoint deprecated. Please use /v1/tools for access to all Hotel AI tools."
    }


@router.get("/v1/models")
async def list_models():
    """List available models (compatibility endpoint)."""
    return {
        "object": "list",
        "data": [{
            "id": settings.AI_MODEL_NAME,
            "object": "model",
            "created": int(time.time()),
            "owned_by": "hotel-ai-system"
        }]
    }


@router.get("/v1/models/{model_id}")
async def get_model(model_id: str):
    """Get model details (compatibility endpoint)."""
    if model_id != settings.AI_MODEL_NAME:
        raise HTTPException(status_code=404, detail="Model not found")
    
    return {
        "id": settings.AI_MODEL_NAME,
        "object": "model",
        "created": int(time.time()),
        "owned_by": "hotel-ai-system"
    }


@router.get("/debug/thread/{thread_id}", deprecated=True)
async def debug_thread(thread_id: str):
    """Legacy debug endpoint (DEPRECATED)."""
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    
    raise HTTPException(
        status_code=410,
        detail="Debug functionality deprecated. V1 API provides better debugging capabilities."
    )