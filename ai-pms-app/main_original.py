# ai-pms-app/main.py
"""
Main entry point for the AI PMS FastAPI application.
Initializes the FastAPI app, loads templates, registers business tools,
initializes the async checkpointer, and includes the API router.
"""

from fastapi import FastAPI
from core.config import settings
from models.core import Employee, Department, DepartmentType
from infrastructure.templates.loader import TemplateLoader
from infrastructure.business_tools.tool_registry import tool_registry
from infrastructure.business_tools.reservation_tool import ReservationTool
from infrastructure.business_tools.enhanced_reservation_tool import EnhancedReservationTool
from infrastructure.business_tools.room_tool import RoomTool
from infrastructure.business_tools.client_tool import ClientTool
from infrastructure.business_tools.notification_tool import NotificationTool
from services.base.service_registry import service_registry
from application.workflows.neo4j_checkpointer import neo4j_checkpointer
from presentation.routes.router import api_router
from models import Employee, DynamicRequest
from core.neo4j_db import init_neo4j_constraints
from application.agents.neo4j_agent_manager import neo4j_agent_manager
from core.redis_manager import redis_manager
from core.event_bus import event_bus
from core.websocket_manager import websocket_manager
from integration import initialize_integration, shutdown_integration, integration_routes
import os

if settings.LANGCHAIN_TRACING_V2:
    os.environ["LANGCHAIN_PROJECT"] = "hotel-ai-prod"
    os.environ["LANGCHAIN_METADATA"] = str({
        "system": "hotel-ai",
        "erp_type": settings.ERP_TYPE,
        "environment": settings.ENVIRONMENT
    })

app = FastAPI(
    title="Hotel AI System",
    description="Dynamic AI-powered workflow engine for modern hotel operations",
    version="1.0.0",
    debug=settings.DEBUG
)

@app.on_event("startup")
async def startup_event():
    """Application startup event - initialize all required components"""
    print("Starting Hotel AI System...")

    # Load all YAML templates (tasks, prompts, messages)
    TemplateLoader.load_all()
    print("Templates loaded successfully")

    # Initialize all services in correct order
    await service_registry.initialize()
    print("Services initialized successfully")

    # Register all business tools
    tool_registry.register("reservation_tool", EnhancedReservationTool())  # Using enhanced tool!
    tool_registry.register("room_tool", RoomTool())
    tool_registry.register("client_tool", ClientTool())
    tool_registry.register("notification_tool", NotificationTool())
    
    print("Business tools registered")

    # Initialize Neo4j database constraints and indexes
    await init_neo4j_constraints()
    print("Neo4j constraints and indexes initialized")
    
    # Initialize Neo4j checkpointer for LangGraph
    await neo4j_checkpointer.setup()
    print("Neo4j checkpointer initialized")

    # Optional: sync agents from ERP at startup
    # await agent_manager.sync_agents_from_erp()
    # print("Agents synced from ERP")

    # Enable LangSmith tracing if configured
    if settings.LANGCHAIN_TRACING_V2 and settings.LANGCHAIN_API_KEY:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY
        os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
        os.environ["LANGCHAIN_ENDPOINT"] = settings.LANGCHAIN_ENDPOINT
        print(f"LangSmith tracing enabled - Project: {settings.LANGCHAIN_PROJECT}")
    else:
        print("LangSmith tracing disabled")
    
    # Neo4j tables (constraints/indexes) are initialized above
    # Integration tables will be migrated to Neo4j in separate step
    
    # Register Neo4j agent manager as a tool
    tool_registry.register("neo4j_agent_manager", neo4j_agent_manager)
    
    # Initialize real-time systems
    await redis_manager.connect()
    await event_bus.start()
    print("Real-time systems initialized")
    
    # Initialize integration system
    await initialize_integration()
    print("Integration system initialized")
    
    print("Hotel AI System started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown - clean up resources if needed"""
    print("Shutting down Hotel AI System...")
    
    # Shutdown integration system
    await shutdown_integration()
    print("Integration system shutdown")
    
    # Shutdown real-time systems
    await event_bus.stop()
    await redis_manager.disconnect()
    print("Real-time systems shutdown")

# Include API routes
app.include_router(api_router)

# Include integration routes
app.include_router(integration_routes)

@app.get("/")
async def root():
    """Root endpoint - health check"""
    return {
        "message": "Hotel AI System is running",
        "erp_type": settings.ERP_TYPE,
        "version": "1.0.0"
    }