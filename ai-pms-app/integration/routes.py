"""
Integration API Routes

API endpoints for the integration system including gateway, service mesh, and event bus.
"""

from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Request, Depends, status
from fastapi.responses import JSONResponse
import logging
from datetime import datetime

from .router import get_integration_router_dependency, IntegrationRouter
from .enhanced_event_bus import enhanced_event_bus, Event, EventPriority

logger = logging.getLogger(__name__)

# Create router
integration_router = APIRouter(prefix="/api/integration", tags=["integration"])

# Health check endpoint
@integration_router.get("/health", summary="System Health Check")
async def health_check(
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> Dict[str, Any]:
    """
    Comprehensive health check of the entire integration system.
    
    Returns:
        Health status of all components:
        - API Gateway
        - Service Mesh
        - WebSocket connections
        - Redis connectivity
    """
    try:
        health = await router.health_check()
        return health
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Health check failed"
        )

# System status endpoint
@integration_router.get("/status", summary="System Status")
async def get_system_status(
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> Dict[str, Any]:
    """
    Get detailed status of all integration components.
    
    Returns:
        Detailed status including metrics, routing tables, and component health.
    """
    try:
        status = await router.get_integration_status()
        return status
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Status check failed"
        )

# Proxy all requests through integration router
@integration_router.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_request(
    request: Request,
    path: str,
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> JSONResponse:
    """
    Proxy all requests through the integration system.
    
    This endpoint routes requests through:
    1. API Gateway for authentication and rate limiting
    2. Service Mesh for load balancing and fault tolerance
    3. Real-time updates via WebSocket
    
    Args:
        request: Incoming HTTP request
        path: Request path
        
    Returns:
        Response from the target service
    """
    try:
        # Route request through integration system
        response = await router.route_request(request)
        
        # Return response with appropriate status
        return JSONResponse(
            content=response.get("data", response.get("body", "")),
            status_code=response.get("status_code", 200),
            headers=response.get("headers", {})
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Proxy request failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Proxy request failed"
        )

# Event Bus endpoints
@integration_router.post("/events", summary="Publish Event")
async def publish_event(
    event_data: Dict[str, Any],
    stream: bool = True
) -> Dict[str, str]:
    """
    Publish an event to the enhanced event bus.
    
    Args:
        event_data: Event data including type, source, and payload
        stream: Whether to stream the event to external systems
        
    Returns:
        Event ID and confirmation
    """
    try:
        event = Event(
            type=event_data.get("type", ""),
            source=event_data.get("source", "api"),
            data=event_data.get("data", {}),
            priority=EventPriority(event_data.get("priority", "normal")),
            correlation_id=event_data.get("correlation_id"),
            metadata=event_data.get("metadata", {})
        )
        
        await enhanced_event_bus.publish(event, stream=stream)
        
        return {
            "event_id": event.id,
            "status": "published",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Event publishing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Event publishing failed"
        )

@integration_router.get("/events", summary="Query Events")
async def query_events(
    event_type: Optional[str] = None,
    source: Optional[str] = None,
    limit: Optional[int] = 100,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Query events from the event store.
    
    Args:
        event_type: Filter by event type
        source: Filter by source
        limit: Maximum number of events to return
        from_date: Filter events from this date (ISO string)
        to_date: Filter events to this date (ISO string)
        
    Returns:
        List of events matching the criteria
    """
    try:
        # Convert date strings
        from_dt = datetime.fromisoformat(from_date) if from_date else None
        to_dt = datetime.fromisoformat(to_date) if to_date else None
        
        events = await enhanced_event_bus.store.get_events(
            event_type=event_type,
            source=source,
            from_date=from_dt,
            to_date=to_dt,
            limit=limit
        )
        
        return [event.to_dict() for event in events]
        
    except Exception as e:
        logger.error(f"Event query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Event query failed"
        )

@integration_router.get("/events/metrics", summary="Event Bus Metrics")
async def get_event_metrics() -> Dict[str, Any]:
    """
    Get event bus metrics and statistics.
    
    Returns:
        Event processing metrics, queue sizes, and performance data.
    """
    try:
        return enhanced_event_bus.get_metrics()
    except Exception as e:
        logger.error(f"Event metrics failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Event metrics failed"
        )

# Service Mesh endpoints
@integration_router.get("/services", summary="List Services")
async def list_services(
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> Dict[str, Any]:
    """
    List all services in the mesh with their status.
    
    Returns:
        Service list with health status and metrics.
    """
    try:
        mesh_status = router.mesh.get_mesh_status()
        return mesh_status
    except Exception as e:
        logger.error(f"Service list failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Service list failed"
        )

@integration_router.get("/services/{service_name}/metrics", summary="Service Metrics")
async def get_service_metrics(
    service_name: str,
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> Dict[str, Any]:
    """
    Get detailed metrics for a specific service.
    
    Args:
        service_name: Name of the service
        
    Returns:
        Service metrics including response times, success rates, etc.
    """
    try:
        metrics = router.mesh.get_service_metrics(service_name)
        return metrics
    except Exception as e:
        logger.error(f"Service metrics failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Service metrics failed"
        )

@integration_router.get("/services/{service_name}/instances", summary="Service Instances")
async def get_service_instances(
    service_name: str,
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> List[Dict[str, Any]]:
    """
    Get all instances for a specific service.
    
    Args:
        service_name: Name of the service
        
    Returns:
        List of service instances with their status.
    """
    try:
        instances = router.mesh.get_service_instances(service_name)
        return [
            {
                "id": instance.id,
                "host": instance.host,
                "port": instance.port,
                "status": instance.status.value,
                "connection_count": instance.connection_count,
                "response_time": instance.response_time,
                "last_health_check": instance.last_health_check.isoformat() if instance.last_health_check else None
            }
            for instance in instances
        ]
    except Exception as e:
        logger.error(f"Service instances failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Service instances failed"
        )

# API Gateway endpoints
@integration_router.get("/gateway/routes", summary="Gateway Routes")
async def get_gateway_routes(
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> Dict[str, Any]:
    """
    Get all configured API Gateway routes.
    
    Returns:
        Route configuration and statistics.
    """
    try:
        gateway_status = await router.gateway.get_gateway_status()
        return {
            "routes": router.gateway.routes,
            "rate_limit_stats": gateway_status.get("rate_limit_stats", {})
        }
    except Exception as e:
        logger.error(f"Gateway routes failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gateway routes failed"
        )

@integration_router.post("/gateway/tokens", summary="Generate Token")
async def generate_token(
    user_id: str,
    permissions: List[str],
    expires_in: int = 3600,
    router: IntegrationRouter = Depends(get_integration_router_dependency)
) -> Dict[str, str]:
    """
    Generate JWT token for API access.
    
    Args:
        user_id: User ID
        permissions: List of permissions
        expires_in: Token expiration time in seconds
        
    Returns:
        JWT token and metadata
    """
    try:
        token = router.gateway.generate_token(
            user_id=user_id,
            permissions=permissions,
            expires_in=expires_in
        )
        
        return {
            "token": token,
            "type": "Bearer",
            "expires_in": expires_in,
            "user_id": user_id,
            "permissions": permissions
        }
        
    except Exception as e:
        logger.error(f"Token generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token generation failed"
        )

# WebSocket endpoint for real-time updates
@integration_router.websocket("/ws")
async def websocket_endpoint(websocket):
    """
    WebSocket endpoint for real-time integration updates.
    
    Connect to receive:
    - Service status changes
    - Event notifications
    - Performance metrics
    - System alerts
    """
    try:
        await websocket_manager.connect(websocket)
        
        # Send initial status
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to integration updates",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Keep connection alive and handle messages
        while True:
            try:
                # Wait for client messages or send periodic updates
                data = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                
                # Handle client requests
                if data.get("type") == "subscribe":
                    channel = data.get("channel", "default")
                    await websocket_manager.add_to_channel(websocket, channel)
                    await websocket.send_json({
                        "type": "subscribed",
                        "channel": channel,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
            except asyncio.TimeoutError:
                # Send periodic heartbeat
                await websocket.send_json({
                    "type": "heartbeat",
                    "timestamp": datetime.utcnow().isoformat()
                })
                
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        await websocket_manager.disconnect(websocket)

# Initialize event bus on startup
@integration_router.on_event("startup")
async def startup_event():
    """Initialize enhanced event bus on startup."""
    await enhanced_event_bus.start()
    logger.info("Enhanced event bus started")

@integration_router.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown."""
    await enhanced_event_bus.stop()
    logger.info("Enhanced event bus stopped")

# Import required modules
from ..core.websocket_manager import websocket_manager
import asyncio