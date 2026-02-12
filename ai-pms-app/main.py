# ai-pms-app/main.py
"""
Main entry point for the AI PMS FastAPI application.
Consolidated version that includes all functionality from multiple entry points.
"""

import logging
import re
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional
from uuid import uuid4

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import settings
from core.neo4j_ogm import neo4j_ogm_manager as neo4j_manager
from core.redis_manager import redis_manager
from core.event_bus import event_bus

# Admin System Components
from core.admin_config_manager import admin_config_manager
from core.advanced_admin_auth import advanced_admin_auth
from core.admin_monitoring import admin_monitoring
from agents.admin_agent_controller import admin_agent_controller

# Models - OpenAI compatibility removed

# Tools and workflows
try:
    from workflows.dynamic.graph import dynamic_app

    WORKFLOWS_AVAILABLE = True
except ImportError as e:
    WORKFLOWS_AVAILABLE = False
    dynamic_app = None
    print(f"Warning: Dynamic workflows not available: {e}")
from workflows.neo4j_checkpointer import neo4j_checkpointer

# Import unified tools system (NEW) - migrated from v1
try:
    from api.tools.registry import get_tools_registry

    TOOLS_REGISTRY_AVAILABLE = True
except ImportError as e:
    TOOLS_REGISTRY_AVAILABLE = False
    get_tools_registry = None
    print(f"⚠️ Tools registry not available: {e}")

# Managers and systems
try:
    from agents.unified_agent_manager import unified_agent_manager
    
    AGENT_MANAGER_AVAILABLE = True
    agent_manager = unified_agent_manager
except ImportError as e:
    AGENT_MANAGER_AVAILABLE = False
    agent_manager = None
    print(f"⚠️ Unified agent manager not available: {e}")

# Graphiti (RAG) disabled as not needed for current use case
# from shared.graphiti_manager import graphiti_manager
# from core.graphiti_cache import graphiti_cache

# Create mock graphiti manager for compatibility
class MockGraphitiManager:
    """Mock Graphiti Manager for compatibility"""
    def __init__(self):
        self.available = False
    
    async def initialize(self):
        pass
    
    def __getattr__(self, name):
        if name == 'available':
            return self.available
        return None

graphiti_manager = MockGraphitiManager()
graphiti_cache = None

# Mock hybrid graph service for compatibility
class MockHybridGraphService:
    """Mock hybrid graph service"""
    async def initialize(self):
        pass

hybrid_graph_service = MockHybridGraphService()

try:
    from core.neo4j_ogm import neo4j_ogm_manager
except ImportError:
    neo4j_ogm_manager = None

try:
    # from core.graphiti_cache import graphiti_cache
    # from core.neo4j_ogm import neo4j_ogm_manager
    # from core.hybrid_graph_service import hybrid_graph_service
    # from core.graphiti_index_manager import GraphitiIndexManager
    # from core.graphiti_monitoring import graphiti_monitor

    MANAGERS_AVAILABLE = True
except ImportError as e:
    MANAGERS_AVAILABLE = False
    graphiti_cache = None
    neo4j_ogm_manager = None
    hybrid_graph_service = None
    GraphitiIndexManager = None
    graphiti_monitor = None
    print(f"⚠️ Core managers not available: {e}")

# Templates and integrations
from templates.loader import TemplateLoader

# Admin system import
try:
    from api.admin.admin_router import router as admin_router
    ADMIN_API_AVAILABLE = True
    print("✅ Admin API router loaded successfully")
except ImportError as e:
    ADMIN_API_AVAILABLE = False
    admin_router = None
    print(f"⚠️ Admin API router not available: {e}")

# Admin system initialization
try:
    from agents.admin_initializer import initialize_admin_system_on_startup
    ADMIN_INITIALIZER_AVAILABLE = True
    print("✅ Admin initializer loaded successfully")
except ImportError as e:
    ADMIN_INITIALIZER_AVAILABLE = False
    initialize_admin_system_on_startup = None
    print(f"⚠️ Admin initializer not available: {e}")

# Initialize FastAPI app
app = FastAPI(
    title="Hotel AI System",
    description="AI-powered hotel management system with OpenAI v1 API compatibility",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure logging
logger = logging.getLogger(__name__)

# API routes - Modern APIs (Integration API temporarily disabled)
# Integration API has async initialization issues - can be re-enabled later
print("ℹ️ Integration API temporarily disabled due to initialization issues")

try:
    from agent_skills.api_integration import router as agent_skills_router  # Agent Skills API
    app.include_router(agent_skills_router)
    print("✅ Agent Skills API router loaded successfully")
except ImportError as e:
    print(f"⚠️ Agent Skills API router not available: {e}")

try:
    from api.tools.api import tools_router  # Unified Tools API (migrated from v1)
    app.include_router(tools_router)
    print("✅ Tools API router loaded successfully")
except ImportError as e:
    print(f"⚠️ Tools API router not available: {e}")

try:
    from api.chat.simple_chat_router import chat_router  # Simple Chat API for testing
    app.include_router(chat_router)
    print("✅ Simple Chat API router loaded successfully")
except ImportError as e:
    print(f"⚠️ Simple Chat API router not available: {e}")

# Admin API router (NEW)
if ADMIN_API_AVAILABLE and admin_router:
    app.include_router(admin_router)
    print("✅ Admin API router registered successfully")

# Enhanced Tools API router (NEW)
try:
    from api.tools.enhanced_router import router as enhanced_tools_router
    app.include_router(enhanced_tools_router)
    print("✅ Enhanced Tools API router registered successfully")
except ImportError as e:
    print(f"⚠️ Enhanced Tools API router not available: {e}")

# Agent Swap API router (NEW) - Temporarily disabled
# try:
#     from api.admin.agent_swap_router import router as agent_swap_router
#     app.include_router(agent_swap_router, prefix="/admin/agents/swap")
#     print("✅ Agent Swap API router registered successfully")
# except ImportError as e:
#     print(f"⚠️ Agent Swap API router not available: {e}")
print("ℹ️ Agent Swap API router temporarily disabled")

# Unified tools system replaces legacy dynamic router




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
        os.environ["LANGCHAIN_METADATA"] = str({"system": "pms-agent", "environment": settings.ENVIRONMENT})

    # Load templates
    try:
        TemplateLoader.load_all()
        logger.info("Templates loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load templates: {e}")

    # Initialize unified tools system
    try:
        from api.tools.registry import initialize_tool_system

        await initialize_tool_system()

        # Log tools status
        registry = get_tools_registry()
        stats = registry.get_stats()
        logger.info(
            f"✅ Unified tools system initialized: {stats['total_tools']} tools across {stats['total_categories']} categories"
        )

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
        if hasattr(neo4j_manager, 'connect'):
            await neo4j_manager.connect()
        logger.info("Neo4j database initialized")

        # Initialize Neo4j OGM system (if available)
        if MANAGERS_AVAILABLE and neo4j_ogm_manager:
            if neo4j_ogm_manager:
                await neo4j_ogm_manager.initialize()
                logger.info("✅ Neo4j OGM system initialized successfully")
        if MANAGERS_AVAILABLE and hybrid_graph_service:
            if hybrid_graph_service:
                await hybrid_graph_service.initialize()
        if AGENT_MANAGER_AVAILABLE and agent_manager:
            await agent_manager.initialize()
        else:
            logger.warning("⚠️ Neo4j OGM system not available - running in fallback mode")

        # Agent management initialized via agent_manager
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j: {e}")
        raise

    # Initialize Admin System Components
    try:
        # Initialize admin configuration manager
        await admin_config_manager.initialize()
        logger.info("✅ Admin configuration manager initialized")
        
        # Initialize advanced authentication system
        await advanced_admin_auth.initialize()
        logger.info("✅ Advanced admin authentication initialized")
        
        # Initialize monitoring system
        await admin_monitoring.initialize()
        logger.info("✅ Admin monitoring system initialized")
        
        # Log admin system status
        await admin_monitoring.increment_counter("admin.system startups", 1, "system")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize admin system: {e}")
        # Don't fail startup completely for admin system issues

    # Initialize Graphiti
    try:
        if (
            MANAGERS_AVAILABLE
            and graphiti_manager
            and hasattr(graphiti_manager, "available")
            and graphiti_manager.available
        ):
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
        from api.tools.standalone import initialize_tools_system

        success = initialize_tools_system()

        if success:
            logger.info("Unified tools system initialized successfully")
        else:
            logger.warning("Unified tools system initialization failed, using fallback")
    except Exception as e:
        logger.error(f"Failed to initialize unified tools system: {e}")

    # Initialize admin system (NEW)
    # Initialize admin system (NEW)
    try:
        if ADMIN_INITIALIZER_AVAILABLE and initialize_admin_system_on_startup:
            admin_init_result = await initialize_admin_system_on_startup()
            if admin_init_result["success"]:
                logger.info("✅ Admin system initialized successfully")
                logger.info(f"✅ Default admin agent created: {admin_init_result.get('admin_agent_id', 'N/A')}")
                logger.info(f"✅ Total admin agents: {admin_init_result.get('existing_admins', 0)}")
            else:
                logger.warning(f"⚠️ Admin system initialization issue: {admin_init_result.get('message')}")
        else:
            logger.info("ℹ️ Admin initializer not available - skipping admin system initialization")
    except Exception as e:
        logger.error(f"Failed to initialize admin system: {e}")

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
    vietnamese_chars = re.findall(r"[àáạảãâầấẩậẫăằắẳặẵèéẹẻẽêềếểệễìíịỉĩòóọỏõôồốổộỗơờớởợỡùúụủũưừứửựỡỳýỷỹđ]", text.lower())
    return "vi" if vietnamese_chars else "en"


def estimate_tokens(text: str) -> int:
    """Rough token estimation (4 chars per token as approximation)"""
    return max(1, len(text) // 4)


# OpenAI compatibility functions removed - simplified architecture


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
            "Dynamic Workflow Engine",
            "Integration API",
            "Agent Skills Management",
            "Lean Department Chat Interface",
            "Admin Agent Controller",
        ],
        "endpoints": {"api": "/api", "docs": "/docs", "integration": "/api/integration", "agent-skills": "/agent-skills", "tools": "/tools", "chat": "/api/chat", "admin": "/admin/agents", "health": "/health"},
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
        if MANAGERS_AVAILABLE and graphiti_manager and hasattr(graphiti_manager, "available"):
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
            "timestamp": time.time(),
        }
    except Exception as e:
        return {"status": "unhealthy", "error": str(e), "timestamp": time.time()}





# V1 endpoints removed - API now uses modern endpoints
# Tools are available at /tools via the unified tools router
    """
    Get available hotel tools in OpenAI function format.
    Now uses the unified tools system instead of the legacy dynamic API.
    """
    try:
        # Import from the new unified tools system
        from api.tools.standalone import get_legacy_bridge_functions

        hotel_and_apartment_tools_func, hotel_tools_func = get_legacy_bridge_functions()
        tools_data = hotel_and_apartment_tools_func() if callable(hotel_and_apartment_tools_func) else []
        return {
            "object": "list",
            "data": tools_data,
            "model": "pms-agent",
            "description": "Hotel AI business tools for reservations, room management, and apartment operations",
        }

    except Exception as e:
        logger.error(f"Failed to get tools from legacy bridge: {e}")
        return {"object": "list", "data": [], "model": "pms-agent", "description": f"Error loading tools: {str(e)}"}


if __name__ == "__main__":
    import uvicorn

    # Run the application (accessible from local network)
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")  # Bind to all interfaces
