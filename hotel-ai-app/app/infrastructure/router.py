"""
Integration Router for API Gateway and Service Mesh

Routes incoming requests through API Gateway to Service Mesh.
"""

from typing import Dict, List, Optional, Any
from fastapi import Request, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import asyncio
import logging
from datetime import datetime

from .api_gateway import api_gateway, APIGateway
from .service_mesh import service_mesh, ServiceMesh
from ..core.websocket_manager import websocket_manager
from ..core.redis_manager_simple import get_redis_manager

logger = logging.getLogger(__name__)

class IntegrationRouter:
    """Integration router combining API Gateway and Service Mesh."""
    
    def __init__(
        self,
        gateway: APIGateway,
        mesh: ServiceMesh,
        websocket_manager,
        redis_manager
    ):
        self.gateway = gateway
        self.mesh = mesh
        self.websocket_manager = websocket_manager
        self.redis_manager = redis_manager
        self.security = HTTPBearer()
    
    async def route_request(
        self,
        request: Request,
        credentials: Optional[HTTPAuthorizationCredentials] = None
    ) -> Dict[str, Any]:
        """Route request through gateway to service mesh."""
        
        # Step 1: Authenticate if required
        if credentials:
            try:
                payload = await self.gateway.authenticate(credentials)
                request.state.user = payload
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=str(e)
                )
        
        # Step 2: Route through API Gateway
        try:
            gateway_response = await self.gateway.route_request(request)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Gateway routing failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Gateway routing failed"
            )
        
        # Step 3: Determine target service from response
        service_name = self._extract_service_name(request.url.path)
        
        if service_name:
            # Step 4: Route through Service Mesh with enhanced capabilities
            try:
                mesh_response = await self._route_through_mesh(
                    service_name=service_name,
                    method=request.method,
                    path=request.url.path,
                    headers=dict(request.headers),
                    body=await request.body(),
                    user=request.state.user if hasattr(request.state, 'user') else None
                )
                
                # Step 5: Broadcast real-time updates if needed
                await self._broadcast_updates(service_name, mesh_response)
                
                return mesh_response
                
            except Exception as e:
                logger.error(f"Service mesh routing failed: {e}")
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Service unavailable"
                )
        
        # Fallback to gateway response
        return gateway_response
    
    def _extract_service_name(self, path: str) -> Optional[str]:
        """Extract service name from path."""
        if "/api/staff/" in path:
            return "staff-management"
        elif "/api/guest/" in path:
            return "guest-experience"
        elif "/api/operations/" in path:
            return "operations"
        elif "/api/strategic/" in path:
            return "strategic-intelligence"
        elif "/api/analytics/" in path:
            return "analytics"
        elif "/api/revenue/" in path:
            return "revenue-management"
        return None
    
    async def _route_through_mesh(
        self,
        service_name: str,
        method: str,
        path: str,
        headers: Dict[str, str],
        body: bytes,
        user: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Route request through service mesh with enhanced features."""
        
        # Add user context to headers
        if user:
            headers["X-User-ID"] = user.get("user_id", "")
            headers["X-User-Permissions"] = ",".join(user.get("permissions", []))
        
        # Add correlation ID for tracing
        import uuid
        correlation_id = str(uuid.uuid4())
        headers["X-Correlation-ID"] = correlation_id
        
        # Log request
        logger.info(f"Routing {method} {path} to {service_name} (correlation: {correlation_id})")
        
        # Make request through service mesh
        try:
            response = await service_mesh.call_service(
                service_name=service_name,
                method=method,
                path=path.replace(f"/api/{service_name.replace('-', '')}", ""),
                headers=headers,
                data=body.decode() if body else None
            )
            
            # Log response
            logger.info(f"Response from {service_name}: {response['status_code']} (correlation: {correlation_id})")
            
            return response
            
        except Exception as e:
            logger.error(f"Service mesh call failed: {e}")
            raise
    
    async def _broadcast_updates(self, service_name: str, response: Dict[str, Any]):
        """Broadcast real-time updates via WebSocket."""
        try:
            # Check if response contains updates that should be broadcasted
            if response.get("status_code") == 200 and response.get("data"):
                data = response["data"]
                
                # Determine broadcast channels based on service and data
                channels = self._get_broadcast_channels(service_name, data)
                
                if channels:
                    message = {
                        "type": "update",
                        "service": service_name,
                        "data": data,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
                    for channel in channels:
                        await self.websocket_manager.broadcast_to_channel(channel, message)
                        logger.debug(f"Broadcasted update to channel: {channel}")
                        
        except Exception as e:
            logger.error(f"Broadcast failed: {e}")
    
    def _get_broadcast_channels(self, service_name: str, data: Dict[str, Any]) -> List[str]:
        """Get broadcast channels for service and data."""
        channels = []
        
        # Service-specific channels
        if service_name == "staff-management":
            if "task" in str(data).lower():
                channels.append("staff_tasks")
            if "performance" in str(data).lower():
                channels.append("staff_performance")
            channels.append("staff_updates")
        elif service_name == "guest-experience":
            if "request" in str(data).lower():
                channels.append("guest_requests")
            channels.append("guest_updates")
        elif service_name == "operations":
            channels.append("operations_updates")
        elif service_name == "strategic-intelligence":
            channels.append("intelligence_updates")
        elif service_name == "analytics":
            channels.append("analytics_updates")
        elif service_name == "revenue-management":
            channels.append("revenue_updates")
        
        return channels
    
    async def get_integration_status(self) -> Dict[str, Any]:
        """Get comprehensive integration status."""
        try:
            # Get gateway status
            gateway_status = await self.gateway.get_gateway_status()
            
            # Get mesh status
            mesh_status = self.mesh.get_mesh_status()
            
            # Get WebSocket status
            websocket_status = {
                "connected_clients": len(self.websocket_manager.active_connections),
                "channels": len(self.websocket_manager.channel_subscriptions)
            }
            
            # Get Redis status
            redis_status = {"connected": False}
            try:
                if self.redis_manager:
                    await self.redis_manager.ping()
                    redis_status["connected"] = True
            except:
                pass
            
            return {
                "gateway": gateway_status,
                "service_mesh": mesh_status,
                "websocket": websocket_status,
                "redis": redis_status,
                "overall_status": "healthy" if all([
                    gateway_status,
                    mesh_status.get("total_requests", 0) >= 0,  # Always true
                    redis_status["connected"]
                ]) else "degraded",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get integration status: {e}")
            return {
                "error": str(e),
                "status": "error",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check."""
        health = {
            "status": "healthy",
            "checks": {},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Check API Gateway
        try:
            gateway_status = await self.gateway.get_gateway_status()
            health["checks"]["gateway"] = {
                "status": "healthy",
                "routes": gateway_status.get("routes", 0),
                "services": len(gateway_status.get("services", {}))
            }
        except Exception as e:
            health["checks"]["gateway"] = {
                "status": "unhealthy",
                "error": str(e)
            }
            health["status"] = "unhealthy"
        
        # Check Service Mesh
        try:
            mesh_status = self.mesh.get_mesh_status()
            healthy_services = sum(
                1 for service in mesh_status.get("services", {}).values()
                if service.get("healthy_instances", 0) > 0
            )
            total_services = len(mesh_status.get("services", {}))
            
            health["checks"]["service_mesh"] = {
                "status": "healthy" if healthy_services == total_services else "degraded",
                "healthy_services": healthy_services,
                "total_services": total_services
            }
            
            if healthy_services == 0:
                health["status"] = "unhealthy"
            elif healthy_services < total_services:
                health["status"] = "degraded"
                
        except Exception as e:
            health["checks"]["service_mesh"] = {
                "status": "unhealthy",
                "error": str(e)
            }
            health["status"] = "unhealthy"
        
        # Check WebSocket
        try:
            connections = len(self.websocket_manager.active_connections)
            health["checks"]["websocket"] = {
                "status": "healthy",
                "active_connections": connections
            }
        except Exception as e:
            health["checks"]["websocket"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # Check Redis
        try:
            if self.redis_manager:
                await self.redis_manager.ping()
                health["checks"]["redis"] = {"status": "healthy"}
            else:
                health["checks"]["redis"] = {"status": "not_configured"}
        except Exception as e:
            health["checks"]["redis"] = {
                "status": "unhealthy",
                "error": str(e)
            }
            if health["status"] == "healthy":
                health["status"] = "degraded"
        
        return health

# Create global integration router instance
async def create_integration_router():
    """Create and initialize integration router."""
    # Import here to avoid circular imports
    from ..core.websocket_manager import websocket_manager
    from ..core.redis_manager_simple import get_redis_manager
    
    redis_manager = None
    try:
        redis_manager = await get_redis_manager()
    except Exception as e:
        logger.warning(f"Redis manager not available: {e}")
    
    router = IntegrationRouter(
        gateway=api_gateway,
        mesh=service_mesh,
        websocket_manager=websocket_manager,
        redis_manager=redis_manager
    )
    
    # Initialize service mesh
    from .service_mesh import initialize_default_services
    await initialize_default_services()
    
    return router

# Global router instance
integration_router: Optional[IntegrationRouter] = None

async def get_integration_router() -> IntegrationRouter:
    """Get global integration router instance."""
    global integration_router
    if integration_router is None:
        integration_router = await create_integration_router()
    return integration_router

# Dependency for FastAPI
async def get_integration_router_dependency() -> IntegrationRouter:
    """FastAPI dependency for integration router."""
    return await get_integration_router()