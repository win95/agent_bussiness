# hotel-ai-app/app/main_enhanced.py
"""
Enhanced main application entry point with Graphiti integration.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.neo4j_db import neo4j_manager
from app.workflows.neo4j_checkpointer import neo4j_checkpointer
from app.agents.neo4j_agent_manager import neo4j_agent_manager
from app.core.graphiti_manager import graphiti_manager
from app.core.graphiti_cache import graphiti_cache
from app.core.graphiti_index_manager import GraphitiIndexManager
from app.core.graphiti_monitoring import graphiti_monitor
from app.api.routes import router as api_router
from app.tools.tool_registry import tool_registry
from app.business_tools.client_tool import ClientTool
from app.business_tools.notification_tool import NotificationTool
from app.business_tools.agent_tool import AgentTool
from app.business_tools.graphiti_tool import GraphitiTool
from app.templates.loader import TemplateLoader
from app.integrations.models import IntegrationPlatform, IntegrationStatus, WebhookStatus
from app.core.event_bus import event_bus
from app.core.redis_manager import redis_manager
from app.core.api_key_manager import api_key_manager

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Hotel AI System with Graphiti Knowledge Graph",
    description="AI-powered hotel operations with Neo4j knowledge graph",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api")

# Initialize tools
tool_registry.register("client_tool", ClientTool())
tool_registry.register("notification_tool", NotificationTool())
tool_registry.register("agent_tool", AgentTool())
tool_registry.register("graphiti_tool", GraphitiTool())

# Initialize integration models
IntegrationPlatform
IntegrationStatus
WebhookStatus

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger.info("Starting Hotel AI System with Graphiti...")
    
    # Initialize Neo4j database
    try:
        await neo4j_manager.initialize()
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
    
    # Initialize Neo4j agent manager
    try:
        await neo4j_agent_manager.initialize()
        logger.info("Neo4j agent manager initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j agent manager: {e}")
    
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
        await event_bus.initialize()
        logger.info("Event bus initialized")
    except Exception as e:
        logger.error(f"Failed to initialize event bus: {e}")
    
    # Initialize Redis
    try:
        await redis_manager.connect()
        logger.info("Redis connected")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
    
    # Initialize API key manager
    try:
        await api_key_manager.initialize()
        logger.info("API key manager initialized")
    except Exception as e:
        logger.error(f"Failed to initialize API key manager: {e}")
    
    # Initialize templates
    try:
        TemplateLoader.load_templates()
        logger.info("Templates loaded")
    except Exception as e:
        logger.error(f"Failed to load templates: {e}")
    
    # Start monitoring
    try:
        graphiti_monitor.start_time = datetime.utcnow()
        logger.info("Graphiti monitoring started")
    except Exception as e:
        logger.error(f"Failed to start monitoring: {e}")
    
    logger.info("Hotel AI System with Graphiti started successfully")
    
    yield
    
    # Cleanup
    logger.info("Shutting down Hotel AI System...")
    
    try:
        await neo4j_manager.close()
        logger.info("Neo4j connection closed")
    except Exception as e:
        logger.error(f"Error closing Neo4j: {e}")
    
    try:
        await redis_manager.close()
        logger.info("Redis connection closed")
    except Exception as e:
        logger.error(f"Error closing Redis: {e}")
    
    try:
        await event_bus.close()
        logger.info("Event bus closed")
    except Exception as e:
        logger.error(f"Error closing event bus: {e}")
    
    logger.info("Hotel AI System shutdown complete")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Hotel AI System with Graphiti Knowledge Graph",
        "version": "2.0.0",
        "status": "running",
        "features": [
            "Neo4j Graph Database",
            "Graphiti Knowledge Graph",
            "LangGraph Workflows",
            "Real-time Agent Management",
            "Semantic Search",
            "Temporal Analysis",
            "Predictive Analytics"
        ],
        "endpoints": {
            "api": "/api",
            "docs": "/docs",
            "health": "/api/graphiti-admin/health",
            "knowledge_graph": "/api/knowledge-graph"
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
            await redis_manager.ping()
        except:
            redis_status = "disconnected"
        
        return {
            "status": "healthy",
            "neo4j": neo4j_status,
            "graphiti": graphiti_status,
            "redis": redis_status,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

@app.get("/api/graphiti-admin/health")
async def graphiti_health():
    """Graphiti-specific health check"""
    try:
        health_status = graphiti_monitor.get_health_status()
        return health_status
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

if __name__ == "__main__":
    import uvicorn
    
    # Run the application
    uvicorn.run(
        "app.main_enhanced:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )