# ai-pms-app/main.py
"""
Main entry point for the AI PMS FastAPI application.
Consolidated version that includes all functionality from multiple entry points.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any, List, Union, Literal
from uuid import uuid4
import time
import json
import re

from fastapi import FastAPI, HTTPException, Request
from pydantic import ValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Core imports
from core.config import settings
from core.neo4j_db import neo4j_manager
from core.redis_manager import redis_manager
from core.event_bus import event_bus
from core.api_key_manager import api_key_manager

# Models
from models.api.dynamic import DynamicRequest, OpenAIRequest, OpenAIResponse, ResumeRequest
from models.api.openai_v1 import (
    ChatCompletionRequest, ChatCompletionResponse, ChatCompletionChunk,
    ModelList, ModelInfo, ErrorResponse, validate_chat_request, 
    OpenAIErrorException, ChatMessage, ToolCall, Tool, FunctionDefinition
)
from models.api.openai_v1 import (
    ChatCompletionRequest, ChatCompletionResponse, ChatCompletionChunk,
    ModelList, ModelInfo, ErrorResponse, validate_chat_request, 
    OpenAIErrorException, ChatMessage, ToolCall, Tool, FunctionDefinition
)

# Tools and workflows
from tools.tool_registry import tool_registry
from workflows.dynamic.graph import dynamic_app
from workflows.neo4j_checkpointer import neo4j_checkpointer

# Business tools
from business_tools.client_tool import ClientTool
from business_tools.notification_tool import NotificationTool
from business_tools.enhanced_reservation_tool import EnhancedReservationTool
from business_tools.room_tool import RoomTool

# Managers and systems
from agents.neo4j_agent_manager import neo4j_agent_manager
from core.graphiti_manager import graphiti_manager
from core.graphiti_cache import graphiti_cache
from core.graphiti_index_manager import GraphitiIndexManager
from core.graphiti_monitoring import graphiti_monitor

# Templates and integrations
from templates.loader import TemplateLoader
from integrations.models import IntegrationPlatform, IntegrationStatus, WebhookStatus
# from integration import initialize_integration, shutdown_integration, integration_routes  # Temporarily disabled

# Initialize FastAPI app
app = FastAPI(
    title="Hotel AI System",
    description="AI-powered hotel management system with OpenAI v1 API compatibility",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure logging
logger = logging.getLogger(__name__)

# API routes
from api.routes import router as api_router
# from api.routes.v1 import v1_router  # OpenAI v1 compatible routes - temporarily disabled
# from api.middleware.openai_errors import openai_exception_handler  # OpenAI error handling - temporarily disabled

# Replace old dynamic API with new OpenAI v1 compatible API
from api.v1_router import v1_router
app.include_router(v1_router)  # Clean OpenAI v1 API with built-in /v1 prefix
# app.include_router(api_router, prefix="/api")  # REMOVE - old dynamic API deprecated
# app.include_router(integration_routes)  # Temporarily disabled

# Add OpenAI exception handler - temporarily disabled
# app.add_exception_handler(Exception, openai_exception_handler)

# Import confirmation processing routes - temporarily disabled
# from api.routes.confirmation import router as confirmation_router
# app.include_router(confirmation_router)

# Mount static files for frontend (in production)
# Only mount if frontend build exists
import os
if os.path.exists("/app/frontend/dist"):
    app.mount("/static", StaticFiles(directory="frontend/dist/static"), name="static")
    logger.info("Static files mounted from /app/frontend/dist/static")

# OpenAI-compatible request/response models
class OpenAIMessage(BaseModel):
    role: str
    content: str
    name: Optional[str] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger.info("Starting Hotel AI System...")
    
    # Run startup validation
    from core.startup_validation import validate_at_startup
    if not validate_at_startup():
        logger.error("❌ Startup validation failed. Some features may be limited.")
        # Continue startup with fallbacks - don't fail completely
    
    # Setup LangSmith tracing
    if settings.LANGCHAIN_TRACING_V2:
        import os
        os.environ["LANGCHAIN_PROJECT"] = "hotel-ai-prod"
        os.environ["LANGCHAIN_METADATA"] = str({
            "system": "hotel-ai",
            "erp_type": settings.ERP_TYPE,
            "environment": settings.ENVIRONMENT
        })
    
    # Load templates
    try:
        TemplateLoader.load_all()
        logger.info("Templates loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load templates: {e}")
    
    # Initialize Neo4j database
    try:
        await neo4j_manager.connect()
        logger.info("Neo4j database initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j: {e}")
        raise
    
    # Initialize Graphiti
    try:
        if graphiti_manager.available:
            await graphiti_manager.initialize()
            logger.info("Graphiti knowledge graph initialized")
        else:
            logger.warning("Graphiti not available - using fallback search")
    except Exception as e:
        logger.error(f"Failed to initialize Graphiti: {e}")
    
    # Initialize Neo4j checkpointer
    try:
        await neo4j_checkpointer.setup()
        logger.info("Neo4j checkpointer initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j checkpointer: {e}")
    
    # Neo4j agent manager doesn't need separate initialization
    logger.info("Neo4j agent manager ready")
    
    # Initialize Graphiti cache
    try:
        await graphiti_cache.clear_all()
        logger.info("Graphiti cache initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Graphiti cache: {e}")
    
    # Initialize Graphiti indexes
    try:
        index_manager = GraphitiIndexManager(neo4j_manager)
        await index_manager.create_all_indexes()
        logger.info("Neo4j indexes created for Graphiti")
    except Exception as e:
        logger.error(f"Failed to create Neo4j indexes: {e}")
    
    # Initialize event bus
    try:
        await event_bus.start()
        logger.info("Event bus initialized")
    except Exception as e:
        logger.error(f"Failed to initialize event bus: {e}")
    
    # Initialize Redis
    try:
        await redis_manager.connect()
        logger.info("Redis connected")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
    
    # API key manager initializes automatically in __init__
    logger.info("API key manager ready")
    
    # Register business tools
    try:
        tool_registry.register("reservation_tool", EnhancedReservationTool())
        tool_registry.register("room_tool", RoomTool())
        tool_registry.register("client_tool", ClientTool())
        tool_registry.register("notification_tool", NotificationTool())
        tool_registry.register("neo4j_agent_manager", neo4j_agent_manager)
        logger.info("Business tools registered successfully")
    except Exception as e:
        logger.error(f"Failed to register business tools: {e}")
    
    # Initialize integration system - temporarily disabled
    # try:
    #     await initialize_integration()
    #     logger.info("Integration system initialized")
    # except Exception as e:
    #     logger.error(f"Failed to initialize integration system: {e}")
    
    logger.info("Hotel AI System started successfully")
    
    yield
    
    # Cleanup
    logger.info("Shutting down Hotel AI System...")
    
    # try:
    #     await shutdown_integration()
    #     logger.info("Integration system shutdown")
    # except Exception as e:
    #     logger.error(f"Error shutting down integration: {e}")
    
    try:
        await event_bus.stop()
        await redis_manager.disconnect()
        logger.info("Real-time systems shutdown")
    except Exception as e:
        logger.error(f"Error shutting down real-time systems: {e}")
    
    try:
        await neo4j_manager.close()
        logger.info("Neo4j connection closed")
    except Exception as e:
        logger.error(f"Error closing Neo4j: {e}")
    
    logger.info("Hotel AI System shutdown complete")

app.router.lifespan_context = lifespan

# OpenAI compatibility functions
def detect_language(text: str) -> str:
    """Simple language detection based on content"""
    vietnamese_chars = re.findall(r'[àáạảãâầấẩậẫăằắẳặẵèéẹẻẽêềếểệễìíịỉĩòóọỏõôồốổộỗơờớởợỡùúụủũưừứửựỡỳýỷỹđ]', text.lower())
    return "vi" if vietnamese_chars else "en"

def estimate_tokens(text: str) -> int:
    """Rough token estimation (4 chars per token as approximation)"""
    return max(1, len(text) // 4)

def convert_openai_to_hotel_request(openai_request: OpenAIRequest) -> DynamicRequest:
    """Convert OpenAI format to internal hotel workflow format"""
    
    # Extract the last user message
    user_message = ""
    for msg in reversed(openai_request.messages):
        if msg.role == "user":
            user_message = msg.content
            break
    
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
        }
    )

def convert_hotel_to_openai_response(
    hotel_response: Dict[str, Any], 
    openai_request: OpenAIRequest
) -> OpenAIResponse:
    """Convert hotel workflow response to OpenAI format"""
    
    result_message = hotel_response.get("result_message", "I apologize, but I couldn't process your request.")
    
    # Note: thread_id and hotel_metadata are hotel-specific extensions not in standard OpenAIResponse
    # For the existing dynamic endpoints, we include them in the message content
    
    message_content = result_message
    if hotel_response.get("thread_id") or hotel_response.get("assigned_agent"):
        # Add hotel metadata to message content for compatibility
        metadata_info = []
        if hotel_response.get("thread_id"):
            metadata_info.append(f"Thread ID: {hotel_response.get('thread_id')}")
        if hotel_response.get("assigned_agent"):
            metadata_info.append(f"Agent: {hotel_response.get('assigned_agent')}")
        if metadata_info:
            message_content = f"{result_message}\n\n[Hotel Info: {' | '.join(metadata_info)}]"
    
    from models.api.dynamic import OpenAIChoice, OpenAIMessage, OpenAIUsage
    return OpenAIResponse(
        id=f"chatcmpl-{uuid4().hex[:8]}",
        created=int(time.time()),
        model=openai_request.model or "hotel-ai",
        choices=[OpenAIChoice(
            index=0,
            message=OpenAIMessage(
                role="assistant",
                content=message_content
            ),
            finish_reason="stop"
        )],
        usage=OpenAIUsage(
            prompt_tokens=estimate_tokens(hotel_response.get("request_text", "")),
            completion_tokens=estimate_tokens(result_message),
            total_tokens=estimate_tokens(hotel_response.get("request_text", "")) + estimate_tokens(result_message)
        )
    )

# V1 to existing format conversion functions
def convert_v1_to_existing_openai_request(v1_request: ChatCompletionRequest) -> OpenAIRequest:
    """Convert OpenAI v1 ChatCompletionRequest to existing OpenAIRequest format"""
    
    # Convert v1 messages to existing format
    converted_messages = []
    for msg in v1_request.messages:
        content = ""
        if isinstance(msg.content, str):
            content = msg.content
        elif isinstance(msg.content, list):
            # Handle complex content (like arrays of text/image objects)
            content = " ".join([item.get("text", "") for item in msg.content if isinstance(item, dict) and "text" in item])
        
        converted_messages.append(
            OpenAIMessage(role=msg.role, content=content)
        )
    
    return OpenAIRequest(
        model=v1_request.model,
        messages=converted_messages,
        temperature=v1_request.temperature,
        max_tokens=v1_request.max_tokens,
        stream=v1_request.stream,
        thread_id=v1_request.thread_id,
        tools=[tool.dict() for tool in v1_request.tools] if v1_request.tools else None,
        tool_choice=v1_request.tool_choice
    )

async def dynamic_invoke_with_workflow(request: OpenAIRequest):
    """
    Reuse existing /api/dynamic/invoke logic from main.py
    Copy the exact same approach as existing /api/dynamic/invoke endpoint
    Returns both response and hotel metadata for v1 compatibility
    """
    
    # Convert OpenAI format to internal format (reusing existing function)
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
        "openai_messages": [msg.dict() for msg in request.messages]
    }
    
    try:
        # Execute hotel workflow (reusing existing logic)
        async for output in dynamic_app.astream(initial_state, config):
            pass  # Workflow processing happens in the graph
        
        final_state = dynamic_app.get_state(config).value
        
        # Prepare hotel response data
        hotel_response_data = {
            "thread_id": thread_id,
            "status": final_state.get("workflow_status", "unknown"),
            "result_message": final_state.get("result_message"),
            "assigned_agent": final_state.get("assigned_agent_name"),
            "messages": final_state.get("messages", []),
            "request_text": hotel_request.request_text
        }
        
        # Convert to OpenAI format (reusing existing function)
        response = convert_hotel_to_openai_response(hotel_response_data, request)
        
        # Extract hotel metadata for v1 response
        hotel_metadata = {
            "thread_id": thread_id,
            "assigned_agent": final_state.get("assigned_agent_name"),
            "workflow_status": final_state.get("workflow_status"),
            "executed_tasks": final_state.get("messages", [])[-5:]  # Last 5 messages
        }
        
        return response, hotel_metadata
        
    except Exception as e:
        # Return OpenAI-compatible error response
        from models.api.dynamic import OpenAIChoice, OpenAIMessage
        error_response = OpenAIResponse(
            id=f"error-{uuid4().hex[:8]}",
            created=int(time.time()),
            model=request.model or "hotel-ai",
            choices=[OpenAIChoice(
                index=0,
                message=OpenAIMessage(
                    role="assistant", 
                    content=f"I apologize, but I encountered an error while processing your request: {str(e)}. Please try again or contact support if the issue persists."
                ),
                finish_reason="error"
            )],
            usage=None
        )
        
        error_metadata = {
            "error": str(e),
            "workflow_status": "failed",
            "thread_id": request.thread_id
        }
        
        return error_response, error_metadata

# Endpoints
@app.get("/")
async def root():
    """Root endpoint - health check"""
    return {
        "message": "Hotel AI System is running",
        "erp_type": settings.ERP_TYPE,
        "version": "2.0.0",
        "features": [
            "Neo4j Graph Database",
            "Graphiti Knowledge Graph", 
            "LangGraph Workflows",
            "Real-time Agent Management",
            "OpenAI Compatibility",
            "Dynamic Workflow Engine"
        ],
        "endpoints": {
            "api": "/api",
            "docs": "/docs",
            "openai_compatible": "/api/dynamic/invoke",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check Neo4j
        neo4j_status = "connected"
        try:
            await neo4j_manager.get_session().run("RETURN 1")
        except:
            neo4j_status = "disconnected"
        
        # Check Graphiti
        graphiti_status = "available" if graphiti_manager.available else "unavailable"
        
        # Check Redis
        redis_status = "connected"
        try:
            # Try to get stats to check connection
            await redis_manager.get_stats()
        except:
            redis_status = "disconnected"
        
        return {
            "status": "healthy",
            "neo4j": neo4j_status,
            "graphiti": graphiti_status,
            "redis": redis_status,
            "erp_type": settings.ERP_TYPE,
            "timestamp": time.time()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": time.time()
        }

@app.post("/api/dynamic/invoke")
async def openai_compatible_invoke(request: OpenAIRequest):
    """OpenAI-compatible chat completion endpoint using hotel workflow engine"""
    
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
        from models.api.dynamic import OpenAIChoice, OpenAIMessage
        return OpenAIResponse(
            id=f"error-{uuid4().hex[:8]}",
            created=int(time.time()),
            model=request.model or "hotel-ai",
            choices=[OpenAIChoice(
                index=0,
                message=OpenAIMessage(
                    role="assistant", 
                    content=f"I apologize, but I encountered an error while processing your request: {str(e)}. Please try again or contact support if the issue persists."
                ),
                finish_reason="error"
            )],
            usage=None
        )

@app.post("/api/dynamic/chat/completions")
async def openai_chat_completions(request: OpenAIRequest):
    """Alternative OpenAI-compatible endpoint following standard /v1/chat/completions format"""
    return await openai_compatible_invoke(request)

# V1 Chat Completions Endpoint (based on dynamic workflow)
@app.post("/v1/chat/completions", 
          response_model=Union[ChatCompletionResponse, ErrorResponse],
          responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
async def v1_chat_completions(request: ChatCompletionRequest):
    """
    OpenAI v1 chat completions using existing dynamic workflow engine.
    Converts v1 format to existing OpenAI format and reuses proven dynamic workflow logic.
    """
    
    try:
        # Validate v1 request
        validate_chat_request(request)
        
        # Convert v1 format to existing OpenAI format
        existing_request = convert_v1_to_existing_openai_request(request)
        
        # Reuse existing dynamic workflow logic
        dynamic_response, hotel_metadata = await dynamic_invoke_with_workflow(existing_request)
        
        # Convert dynamic response to v1 format
        from models.api.openai_v1 import ChatCompletionChoice, ChatCompletionUsage, ChatMessage
        
        # Convert choices
        v1_choices = []
        for choice in dynamic_response.choices:
            # Handle role type conversion with proper typing
            role: Literal["system", "user", "assistant", "developer", "function", "tool"] = "assistant"
            if choice.message.role in ["system", "user", "assistant", "developer", "function", "tool"]:
                role = choice.message.role  # type: ignore
            
            # Handle finish reason type conversion with proper typing
            finish_reason: Optional[Literal["stop", "length", "tool_calls", "content_filter", "function_call", "max_tokens"]] = "stop"
            if choice.finish_reason in ["stop", "length", "tool_calls", "content_filter", "function_call", "max_tokens"]:
                finish_reason = choice.finish_reason  # type: ignore
            
            v1_choices.append(ChatCompletionChoice(
                index=choice.index,
                message=ChatMessage(
                    role=role,
                    content=choice.message.content
                ),
                finish_reason=finish_reason
            ))
        
        # Convert usage if available
        v1_usage = None
        if dynamic_response.usage:
            v1_usage = ChatCompletionUsage(
                prompt_tokens=dynamic_response.usage.prompt_tokens,
                completion_tokens=dynamic_response.usage.completion_tokens,
                total_tokens=dynamic_response.usage.total_tokens
            )
        
        return ChatCompletionResponse(
            id=dynamic_response.id,
            created=dynamic_response.created,
            model=dynamic_response.model,
            choices=v1_choices,
            usage=v1_usage,
            hotel_metadata=hotel_metadata
        )
        
    except ValidationError as e:
        logger.error(f"V1 validation error: {e}")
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
        logger.error(f"V1 OpenAI API error: {e.message}")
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
        logger.error(f"V1 unexpected error: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": "Internal server error",
                    "type": "internal_server_error"
                }
            }
        )

@app.get("/v1/models")
async def list_models():
    """List available models in OpenAI-compatible format"""
    return {
        "object": "list",
        "data": [
            {
                "id": "hotel-ai",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "hotel-ai-system"
            }
        ]
    }

@app.get("/v1/tools")
async def v1_get_available_tools():
    """
    Get available hotel tools in OpenAI function format.
    Reuses existing hotel_and_apartment_tools_to_openai_functions from dynamic API.
    """
    try:
        # Import the existing tools function from dynamic routes
        from api.routes.dynamic import hotel_and_apartment_tools_to_openai_functions
        
        return {
            "object": "list",
            "data": hotel_and_apartment_tools_to_openai_functions(),
            "model": "hotel-ai",
            "description": "Hotel AI business tools for reservations, room management, and apartment operations"
        }
        
    except Exception as e:
        logger.error(f"Error getting v1 tools: {e}")
        return {
            "object": "list", 
            "data": [],
            "model": "hotel-ai",
            "description": "Tools temporarily unavailable"
        }

# SPA catch-all route for frontend (in production)
@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """Serve the React SPA for all non-API routes"""
    # Only serve frontend if built
    if os.path.exists("/app/frontend/dist/index.html"):
        # Don't serve frontend for API routes
        if full_path.startswith("api/") or full_path.startswith("docs") or full_path.startswith("redoc"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        
        # Serve index.html for SPA routing
        return FileResponse("/app/frontend/dist/index.html")
    else:
        # Frontend not built - return info
        raise HTTPException(
            status_code=404, 
            detail="Frontend not built. Access /docs for API documentation."
        )

if __name__ == "__main__":
    import uvicorn
    
    # Run the application (accessible from local network)
    uvicorn.run(
        "main:app",
        host="0.0.0.0",  # Bind to all interfaces
        port=8000,
        reload=True,
        log_level="info"
    )