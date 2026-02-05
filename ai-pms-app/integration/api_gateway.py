"""
Hotel AI API Gateway

Provides centralized API management, security, and routing.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import asyncio
import aiohttp
from fastapi import HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from pydantic import BaseModel, Field
import logging
import time
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

class APIRoute(BaseModel):
    """API route configuration."""
    path: str
    method: str
    service_name: str
    service_url: str
    auth_required: bool = True
    rate_limit: Optional[int] = None
    timeout: int = 30
    retry_count: int = 3
    circuit_breaker_threshold: int = 5

class RateLimiter:
    """Rate limiting implementation."""
    
    def __init__(self):
        self.requests = defaultdict(deque)
        self.locks = defaultdict(asyncio.Lock)
    
    async def is_allowed(self, key: str, limit: int, window: int = 60) -> bool:
        """Check if request is allowed based on rate limit."""
        now = time.time()
        
        async with self.locks[key]:
            # Remove old requests
            while self.requests[key] and self.requests[key][0] < now - window:
                self.requests[key].popleft()
            
            # Check limit
            if len(self.requests[key]) >= limit:
                return False
            
            # Add current request
            self.requests[key].append(now)
            return True

class CircuitBreaker:
    """Circuit breaker implementation."""
    
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            if self.state == "HALF_OPEN":
                self.state = "CLOSED"
                self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
            
            raise e

class ServiceRegistry:
    """Service registry for managing microservices."""
    
    def __init__(self):
        self.services: Dict[str, Dict[str, Any]] = {}
        self.health_checks: Dict[str, asyncio.Task] = {}
    
    def register_service(self, name: str, url: str, health_endpoint: str = "/health"):
        """Register a new service."""
        self.services[name] = {
            "url": url,
            "health_endpoint": health_endpoint,
            "status": "unknown",
            "last_check": None,
            "circuit_breaker": CircuitBreaker()
        }
        
        # Start health check
        if name in self.health_checks:
            self.health_checks[name].cancel()
        self.health_checks[name] = asyncio.create_task(self._health_check_loop(name))
        
        logger.info(f"Service {name} registered at {url}")
    
    def unregister_service(self, name: str):
        """Unregister a service."""
        if name in self.services:
            del self.services[name]
        if name in self.health_checks:
            self.health_checks[name].cancel()
            del self.health_checks[name]
        
        logger.info(f"Service {name} unregistered")
    
    async def _health_check_loop(self, service_name: str):
        """Periodic health check for service."""
        while service_name in self.services:
            try:
                service = self.services[service_name]
                health_url = f"{service['url']}{service['health_endpoint']}"
                
                async with aiohttp.ClientSession() as session:
                    async with session.get(health_url, timeout=5) as response:
                        if response.status == 200:
                            service["status"] = "healthy"
                        else:
                            service["status"] = "unhealthy"
            except Exception as e:
                service["status"] = "unhealthy"
                logger.warning(f"Health check failed for {service_name}: {e}")
            
            service["last_check"] = datetime.utcnow()
            await asyncio.sleep(30)  # Check every 30 seconds
    
    def get_healthy_services(self) -> List[str]:
        """Get list of healthy services."""
        return [
            name for name, service in self.services.items()
            if service["status"] == "healthy"
        ]
    
    def get_service_url(self, name: str) -> Optional[str]:
        """Get service URL if healthy."""
        service = self.services.get(name)
        if service and service["status"] == "healthy":
            return service["url"]
        return None

class APIGateway:
    """Main API Gateway class."""
    
    def __init__(self):
        self.routes: Dict[str, APIRoute] = {}
        self.rate_limiter = RateLimiter()
        self.service_registry = ServiceRegistry()
        self.jwt_secret = "pms-agent-secret-key"  # Should come from config
        self.jwt_algorithm = "HS256"
        
        # Security settings
        self.security = HTTPBearer()
        
        # Initialize default services
        self._initialize_services()
    
    def _initialize_services(self):
        """Initialize default services."""
        # Register core services
        self.service_registry.register_service(
            "staff-management",
            "http://localhost:8001",
            "/health"
        )
        self.service_registry.register_service(
            "guest-experience",
            "http://localhost:8002",
            "/health"
        )
        self.service_registry.register_service(
            "operations",
            "http://localhost:8003",
            "/health"
        )
        self.service_registry.register_service(
            "strategic-intelligence",
            "http://localhost:8004",
            "/health"
        )
        self.service_registry.register_service(
            "analytics",
            "http://localhost:8005",
            "/health"
        )
        self.service_registry.register_service(
            "revenue-management",
            "http://localhost:8006",
            "/health"
        )
    
    def add_route(self, route: APIRoute):
        """Add a new route to the gateway."""
        key = f"{route.method}:{route.path}"
        self.routes[key] = route
        logger.info(f"Route added: {key} -> {route.service_name}")
    
    def remove_route(self, method: str, path: str):
        """Remove a route from the gateway."""
        key = f"{method}:{path}"
        if key in self.routes:
            del self.routes[key]
            logger.info(f"Route removed: {key}")
    
    async def authenticate(self, credentials: HTTPAuthorizationCredentials) -> Dict[str, Any]:
        """Authenticate JWT token."""
        try:
            payload = jwt.decode(
                credentials.credentials,
                self.jwt_secret,
                algorithms=[self.jwt_algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expired"
            )
        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
    
    async def authorize(self, payload: Dict[str, Any], required_permissions: List[str]) -> bool:
        """Authorize user based on permissions."""
        user_permissions = payload.get("permissions", [])
        return all(perm in user_permissions for perm in required_permissions)
    
    async def route_request(self, request: Request) -> Dict[str, Any]:
        """Route incoming request to appropriate service."""
        method = request.method
        path = request.url.path
        
        # Find matching route
        route_key = f"{method}:{path}"
        route = None
        
        # Exact match first
        if route_key in self.routes:
            route = self.routes[route_key]
        else:
            # Pattern matching
            for key, registered_route in self.routes.items():
                registered_method, registered_path = key.split(":", 1)
                if registered_method == method and self._path_matches(registered_path, path):
                    route = registered_route
                    break
        
        if not route:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Route not found"
            )
        
        # Check service health
        service_url = self.service_registry.get_service_url(route.service_name)
        if not service_url:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Service {route.service_name} is unavailable"
            )
        
        # Rate limiting
        if route.rate_limit:
            client_ip = request.client.host
            if not await self.rate_limiter.is_allowed(client_ip, route.rate_limit):
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded"
                )
        
        # Build target URL
        target_url = f"{service_url}{path}"
        
        # Prepare request data
        headers = dict(request.headers)
        headers.pop("host", None)  # Remove host header
        
        body = await request.body()
        
        # Make request with circuit breaker
        service = self.service_registry.services[route.service_name]
        circuit_breaker = service["circuit_breaker"]
        
        async def make_request():
            async with aiohttp.ClientSession() as session:
                async with session.request(
                    method=method,
                    url=target_url,
                    headers=headers,
                    data=body,
                    timeout=aiohttp.ClientTimeout(total=route.timeout)
                ) as response:
                    return {
                        "status_code": response.status,
                        "headers": dict(response.headers),
                        "body": await response.text()
                    }
        
        try:
            result = await circuit_breaker.call(make_request)
            return result
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Service request failed"
            )
    
    def _path_matches(self, pattern: str, path: str) -> bool:
        """Check if path matches pattern (supports wildcards)."""
        pattern_parts = pattern.split("/")
        path_parts = path.split("/")
        
        if len(pattern_parts) != len(path_parts):
            return False
        
        for pattern_part, path_part in zip(pattern_parts, path_parts):
            if pattern_part != "*" and pattern_part != path_part:
                return False
        
        return True
    
    def generate_token(self, user_id: str, permissions: List[str], expires_in: int = 3600) -> str:
        """Generate JWT token."""
        now = datetime.utcnow()
        payload = {
            "user_id": user_id,
            "permissions": permissions,
            "iat": now,
            "exp": now + timedelta(seconds=expires_in)
        }
        
        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
    
    async def get_gateway_status(self) -> Dict[str, Any]:
        """Get gateway status and statistics."""
        return {
            "routes": len(self.routes),
            "services": {
                name: {
                    "url": service["url"],
                    "status": service["status"],
                    "last_check": service["last_check"].isoformat() if service["last_check"] else None,
                    "circuit_breaker_state": service["circuit_breaker"].state
                }
                for name, service in self.service_registry.services.items()
            },
            "rate_limit_stats": {
                key: len(requests)
                for key, requests in self.rate_limiter.requests.items()
            }
        }

# Global gateway instance
api_gateway = APIGateway()

# Initialize default routes
def initialize_default_routes():
    """Initialize default API routes."""
    
    # Staff Management routes
    api_gateway.add_route(APIRoute(
        path="/api/staff/profiles",
        method="GET",
        service_name="staff-management",
        rate_limit=100
    ))
    
    api_gateway.add_route(APIRoute(
        path="/api/staff/tasks",
        method="GET",
        service_name="staff-management",
        rate_limit=100
    ))
    
    api_gateway.add_route(APIRoute(
        path="/api/staff/tasks",
        method="POST",
        service_name="staff-management",
        rate_limit=50
    ))
    
    api_gateway.add_route(APIRoute(
        path="/api/staff/performance",
        method="GET",
        service_name="staff-management",
        rate_limit=100
    ))
    
    # Guest Experience routes
    api_gateway.add_route(APIRoute(
        path="/api/guest/preferences",
        method="GET",
        service_name="guest-experience",
        rate_limit=100
    ))
    
    api_gateway.add_route(APIRoute(
        path="/api/guest/requests",
        method="POST",
        service_name="guest-experience",
        rate_limit=50
    ))
    
    # Operations routes
    api_gateway.add_route(APIRoute(
        path="/api/operations/maintenance",
        method="GET",
        service_name="operations",
        rate_limit=100
    ))
    
    api_gateway.add_route(APIRoute(
        path="/api/operations/inventory",
        method="GET",
        service_name="operations",
        rate_limit=100
    ))
    
    # Strategic Intelligence routes
    api_gateway.add_route(APIRoute(
        path="/api/strategic/analytics",
        method="GET",
        service_name="strategic-intelligence",
        rate_limit=100
    ))
    
    api_gateway.add_route(APIRoute(
        path="/api/strategic/insights",
        method="GET",
        service_name="strategic-intelligence",
        rate_limit=50
    ))
    
    # Analytics routes
    api_gateway.add_route(APIRoute(
        path="/api/analytics/dashboard",
        method="GET",
        service_name="analytics",
        rate_limit=100
    ))
    
    # Revenue Management routes
    api_gateway.add_route(APIRoute(
        path="/api/revenue/pricing",
        method="GET",
        service_name="revenue-management",
        rate_limit=100
    ))
    
    api_gateway.add_route(APIRoute(
        path="/api/revenue/forecasting",
        method="GET",
        service_name="revenue-management",
        rate_limit=50
    ))

# Initialize routes
initialize_default_routes()