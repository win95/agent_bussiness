# ai-pms-app/main.py
"""
Main entry point for the AI PMS FastAPI application.
Consolidated version that includes all functionality from multiple entry points.
"""

import asyncio
import json
import logging
import re
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Literal, Optional, Union
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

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

# Tools and workflows
try:
    from workflows.dynamic.graph import dynamic_app
    WORKFLOWS_AVAILABLE = True
except ImportError as e:
    WORKFLOWS_AVAILABLE = False
    dynamic_app = None
    print(f"Warning: Dynamic workflows not available: {e}")
from workflows.neo4j_checkpointer import neo4j_checkpointer

# Import unified tools system (NEW)
try:
    from api.v1.tools.registry import get_tools_registry
    TOOLS_REGISTRY_AVAILABLE = True
except ImportError as e:
    TOOLS_REGISTRY_AVAILABLE = False
    get_tools_registry = None
    print(f"⚠️ Tools registry not available: {e}")

# Managers and systems
try:
    from agents.agent_manager import agent_manager
    AGENT_MANAGER_AVAILABLE = True
except ImportError as e:
    AGENT_MANAGER_AVAILABLE = False
    agent_manager = None
    print(f"⚠️ Agent manager not available: {e}")

from shared.graphiti_manager import graphiti_manager
from core.graphiti_cache import graphiti_cache
try:
    from core.neo4j_ogm import neo4j_ogm_manager
except ImportError:
    neo4j_ogm_manager = None

try:
    from core.graphiti_manager import graphiti_manager
    from core.graphiti_cache import graphiti_cache
    from core.neo4j_ogm import neo4j_ogm_manager
    from core.hybrid_graph_service import hybrid_graph_service
    from core.graphiti_index_manager import GraphitiIndexManager
    from core.graphiti_monitoring import graphiti_monitor
    MANAGERS_AVAILABLE = True
except ImportError as e:
    MANAGERS_AVAILABLE = False
    graphiti_manager = None
    graphiti_cache = None
    neo4j_ogm_manager = None
    hybrid_graph_service = None
    GraphitiIndexManager = None
    graphiti_monitor = None
    print(f"⚠️ Core managers not available: {e}")

# Templates and integrations
from templates.loader import TemplateLoader
from integrations.models import IntegrationPlatform, IntegrationStatus, WebhookStatus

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
try:
    from api.v1 import v1_router  # Consolidated OpenAI v1 API
    app.include_router(v1_router)
    print("✅ V1 API router loaded successfully")
except ImportError as e:
    print(f"⚠️ V1 API router not available: {e}")

try:
    from api.v1.tools.api import tools_router  # Unified Tools API
    app.include_router(tools_router, prefix="/v1")
    print("✅ Tools API router loaded successfully")
except ImportError as e:
    print(f"⚠️ Tools API router not available: {e}")

# Unified tools system replaces legacy dynamic router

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
        os.environ["LANGCHAIN_PROJECT"] = "pms-agent-prod"
        os.environ["LANGCHAIN_METADATA"] = str({
            "system": "pms-agent",

            "environment": settings.ENVIRONMENT
        })
    
    # Load templates
    try:
        TemplateLoader.load_all()
        logger.info("Templates loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load templates: {e}")
    
    # Initialize unified tools system
    try:
        from api.v1.tools.registry import initialize_tool_system
        await initialize_tool_system()
        
        # Log tools status
        registry = get_tools_registry()
        stats = registry.get_stats()
        logger.info(f"✅ Unified tools system initialized: {stats['total_tools']} tools across {stats['total_categories']} categories")
        
        # Validate registry integrity
        errors = registry.validate_registry()
        if errors:
            logger.warning(f"Tools registry validation warnings: {errors}")
        else:
            logger.info("✅ Tools registry validation passed")
            
    except Exception as e:
        logger.error(f"❌ Failed to initialize unified tools system: {e}")
        # Continue startup - tools system is critical but not blocking
    
    # Initialize Neo4j database
    try:
        await neo4j_manager.connect()
        logger.info("Neo4j database initialized")
        
        # Initialize Neo4j OGM system (if available)
        if MANAGERS_AVAILABLE and neo4j_ogm_manager:
            await neo4j_ogm_manager.initialize()
        if MANAGERS_AVAILABLE and hybrid_graph_service:
            await hybrid_graph_service.initialize()
        if AGENT_MANAGER_AVAILABLE and agent_manager:
            await agent_manager.initialize()
            logger.info("✅ Neo4j OGM system initialized successfully")
        else:
            logger.warning("⚠️ Neo4j OGM system not available - running in fallback mode")
        
        # Agent management initialized via agent_manager
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j: {e}")
        raise
    
    # Initialize Graphiti
    try:
        if MANAGERS_AVAILABLE and graphiti_manager and hasattr(graphiti_manager, 'available') and graphiti_manager.available:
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
        if MANAGERS_AVAILABLE and graphiti_cache:
            await graphiti_cache.clear_all()
            logger.info("Graphiti cache initialized")
        else:
            logger.warning("Graphiti cache not available - skipping")
    except Exception as e:
        logger.error(f"Failed to initialize Graphiti cache: {e}")
    
    # Initialize Graphiti indexes
    try:
        if MANAGERS_AVAILABLE and GraphitiIndexManager:
            index_manager = GraphitiIndexManager(neo4j_manager)
            await index_manager.create_all_indexes()
            logger.info("Neo4j indexes created for Graphiti")
        else:
            logger.warning("GraphitiIndexManager not available - skipping")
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
    
    # Initialize unified tools system
    try:
        from api.v1.tools.standalone import initialize_tools_system, get_tools_registry
        success = initialize_tools_system()
        
        if success:
            logger.info("Unified tools system initialized successfully")
        else:
            logger.warning("Unified tools system initialization failed, using fallback")
    except Exception as e:
        logger.error(f"Failed to initialize unified tools system: {e}")
    
    logger.info("Hotel AI System started successfully")
    
    yield
    
    # Cleanup
    logger.info("Shutting down Hotel AI System...")
    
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
        model=openai_request.model or "pms-agent",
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
    from core.langchain_compat import RunnableConfig
    config = RunnableConfig(configurable={"thread_id": thread_id})
    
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
        
        # Get final state safely
        state_snapshot = dynamic_app.get_state(config)
        if hasattr(state_snapshot, 'value'):
            final_state = state_snapshot.value
        else:
            # Fallback if .value not available
            final_state = initial_state  # Use initial state as fallback
        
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
            model=request.model or "pms-agent",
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
        except Exception as e:
            neo4j_status = "disconnected"
            logger.error(f"Neo4j connection failed: {e}")
        
        # Check Graphiti
        if MANAGERS_AVAILABLE and graphiti_manager and hasattr(graphiti_manager, 'available'):
            graphiti_status = "available" if graphiti_manager.available else "unavailable"
        else:
            graphiti_status = "unavailable"
        
        # Check Redis
        redis_status = "connected"
        try:
            # Try to get stats to check connection
            await redis_manager.get_stats()
        except Exception as e:
            redis_status = "disconnected"
            logger.error(f"Redis connection failed: {e}")
        
        return {
            "status": "healthy",
            "neo4j": neo4j_status,
            "graphiti": graphiti_status,
            "redis": redis_status,

            "timestamp": time.time()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": time.time()
        }


    

# SPA catch-all route for frontend (in production)
# Temporarily disabled to test API endpoints
# @app.get("/{full_path:path}")
# async def serve_frontend(full_path: str):
#     """Serve React SPA for all non-API routes"""
#     # Check if this is an API route first
#     if (full_path.startswith("api/") or 
#         full_path.startswith("docs") or 
#         full_path.startswith("redoc") or 
#         full_path.startswith("openapi.json") or
#         full_path.startswith("v1/") or
#         full_path == "health"):
#         # Let FastAPI handle these routes normally
#         raise HTTPException(status_code=404, detail="Route not found")
#     
#     # Only serve frontend if built
#     if os.path.exists("/app/frontend/dist/index.html"):
#         # Serve index.html for SPA routing
#         return FileResponse("/app/frontend/dist/index.html")
#     else:
#         raise HTTPException(
#             status_code=404, 
#             detail="Frontend not built. Access /docs for API documentation."
#         )

@app.get("/v1/models")
async def list_models():
    """List available models in OpenAI-compatible format"""
    return {
        "object": "list",
        "data": [
            {
                "id": "pms-agent",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "pms-agent-system"
            }
        ]
    }

@app.get("/v1/tools")  
async def v1_get_available_tools():
    """
    Get available hotel tools in OpenAI function format - fallback implementation.
    Now uses the unified tools system instead of legacy dynamic API.
    """
    try:
        # Import from the new unified tools system
        from api.v1.tools.standalone import get_legacy_bridge_functions
        
        hotel_and_apartment_tools_func, hotel_tools_func = get_legacy_bridge_functions()
        tools_data = hotel_and_apartment_tools_func() if callable(hotel_and_apartment_tools_func) else []
        return {
            "object": "list",
            "data": tools_data,
            "model": "pms-agent",
            "description": "Hotel AI business tools for reservations, room management, and apartment operations"
        }
        
    except Exception as e:
        logger.error(f"Failed to get tools from legacy bridge: {e}")
        return {
            "object": "list",
            "data": [],
            "model": "pms-agent",
            "description": f"Error loading tools: {str(e)}"
        }
    """
    Get available hotel tools in OpenAI function format.
    Now uses the unified tools system instead of the legacy dynamic API.
    """
    try:
        # Import from the new unified tools system
        from api.v1.tools.standalone import get_legacy_bridge_functions
        
        hotel_and_apartment_tools_func, hotel_tools_func = get_legacy_bridge_functions()
        tools_data = hotel_and_apartment_tools_func() if callable(hotel_and_apartment_tools_func) else []
        return {
            "object": "list",
            "data": tools_data,
            "model": "pms-agent",
            "description": "Hotel AI business tools for reservations, room management, and apartment operations"
        }
        
    except Exception as e:
        logger.error(f"Failed to get tools from legacy bridge: {e}")
        return {
            "object": "list",
            "data": [],
            "model": "pms-agent",
            "description": f"Error loading tools: {str(e)}"
        }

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