"""
Service Mesh Implementation

Provides service-to-service communication, discovery, and management.
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
import asyncio
import aiohttp
import json
from dataclasses import dataclass, field
from enum import Enum
import logging
import time
import random
from collections import defaultdict

logger = logging.getLogger(__name__)

class ServiceStatus(Enum):
    """Service status enumeration."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"

class LoadBalancingStrategy(Enum):
    """Load balancing strategies."""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    RANDOM = "random"

@dataclass
class ServiceInstance:
    """Service instance definition."""
    id: str
    name: str
    host: str
    port: int
    protocol: str = "http"
    path: str = ""
    weight: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)
    status: ServiceStatus = ServiceStatus.HEALTHY
    last_health_check: Optional[datetime] = None
    connection_count: int = 0
    response_time: float = 0.0
    
    @property
    def url(self) -> str:
        """Get service URL."""
        return f"{self.protocol}://{self.host}:{self.port}{self.path}"

@dataclass
class ServiceConfig:
    """Service configuration."""
    name: str
    load_balancing: LoadBalancingStrategy = LoadBalancingStrategy.ROUND_ROBIN
    health_check_interval: int = 30
    health_check_timeout: int = 5
    health_check_path: str = "/health"
    circuit_breaker_threshold: int = 5
    circuit_breaker_timeout: int = 60
    retry_attempts: int = 3
    retry_delay: float = 1.0
    timeout: int = 30
    max_connections: int = 100

class LoadBalancer:
    """Load balancer implementation."""
    
    def __init__(self, strategy: LoadBalancingStrategy = LoadBalancingStrategy.ROUND_ROBIN):
        self.strategy = strategy
        self.round_robin_counters: Dict[str, int] = defaultdict(int)
    
    def select_instance(self, service_name: str, instances: List[ServiceInstance]) -> Optional[ServiceInstance]:
        """Select service instance based on load balancing strategy."""
        healthy_instances = [i for i in instances if i.status == ServiceStatus.HEALTHY]
        
        if not healthy_instances:
            return None
        
        if self.strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._round_robin_select(service_name, healthy_instances)
        elif self.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            return self._least_connections_select(healthy_instances)
        elif self.strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
            return self._weighted_round_robin_select(service_name, healthy_instances)
        elif self.strategy == LoadBalancingStrategy.RANDOM:
            return self._random_select(healthy_instances)
        
        return healthy_instances[0]
    
    def _round_robin_select(self, service_name: str, instances: List[ServiceInstance]) -> ServiceInstance:
        """Round robin selection."""
        counter = self.round_robin_counters[service_name]
        selected = instances[counter % len(instances)]
        self.round_robin_counters[service_name] += 1
        return selected
    
    def _least_connections_select(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """Least connections selection."""
        return min(instances, key=lambda x: x.connection_count)
    
    def _weighted_round_robin_select(self, service_name: str, instances: List[ServiceInstance]) -> ServiceInstance:
        """Weighted round robin selection."""
        # Create weighted list
        weighted_instances = []
        for instance in instances:
            weighted_instances.extend([instance] * instance.weight)
        
        counter = self.round_robin_counters[service_name]
        selected = weighted_instances[counter % len(weighted_instances)]
        self.round_robin_counters[service_name] += 1
        return selected
    
    def _random_select(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """Random selection."""
        return random.choice(instances)

class CircuitBreaker:
    """Circuit breaker for fault tolerance."""
    
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _on_success(self):
        """Handle successful call."""
        if self.state == "HALF_OPEN":
            self.state = "CLOSED"
        self.failure_count = 0
    
    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"

class ServiceMesh:
    """Service mesh implementation."""
    
    def __init__(self):
        self.instances: Dict[str, List[ServiceInstance]] = defaultdict(list)
        self.configs: Dict[str, ServiceConfig] = {}
        self.load_balancers: Dict[str, LoadBalancer] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.health_check_tasks: Dict[str, asyncio.Task] = {}
        self.session: Optional[aiohttp.ClientSession] = None
        self.metrics: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "requests": 0,
            "successes": 0,
            "failures": 0,
            "response_times": [],
            "last_request": None
        })
    
    async def start(self):
        """Start service mesh."""
        self.session = aiohttp.ClientSession()
        logger.info("Service mesh started")
    
    async def stop(self):
        """Stop service mesh."""
        # Cancel health checks
        for task in self.health_check_tasks.values():
            task.cancel()
        
        # Close session
        if self.session:
            await self.session.close()
        
        logger.info("Service mesh stopped")
    
    def register_service(self, instance: ServiceInstance, config: Optional[ServiceConfig] = None):
        """Register a service instance."""
        service_name = instance.name
        
        # Add instance
        self.instances[service_name].append(instance)
        
        # Set config
        if config:
            self.configs[service_name] = config
        
        # Create load balancer
        if service_name not in self.load_balancers:
            strategy = self.configs.get(service_name, ServiceConfig(service_name)).load_balancing
            self.load_balancers[service_name] = LoadBalancer(strategy)
        
        # Create circuit breaker
        if service_name not in self.circuit_breakers:
            threshold = self.configs.get(service_name, ServiceConfig(service_name)).circuit_breaker_threshold
            timeout = self.configs.get(service_name, ServiceConfig(service_name)).circuit_breaker_timeout
            self.circuit_breakers[service_name] = CircuitBreaker(threshold, timeout)
        
        # Start health check
        self._start_health_check(service_name)
        
        logger.info(f"Service instance registered: {instance.id} ({service_name})")
    
    def unregister_service(self, instance_id: str):
        """Unregister a service instance."""
        for service_name, instances in self.instances.items():
            for i, instance in enumerate(instances):
                if instance.id == instance_id:
                    instances.pop(i)
                    logger.info(f"Service instance unregistered: {instance_id} ({service_name})")
                    
                    # Stop health check if no more instances
                    if not instances and service_name in self.health_check_tasks:
                        self.health_check_tasks[service_name].cancel()
                        del self.health_check_tasks[service_name]
                    
                    return
    
    def _start_health_check(self, service_name: str):
        """Start health check for service."""
        if service_name in self.health_check_tasks:
            self.health_check_tasks[service_name].cancel()
        
        self.health_check_tasks[service_name] = asyncio.create_task(
            self._health_check_loop(service_name)
        )
    
    async def _health_check_loop(self, service_name: str):
        """Health check loop for service instances."""
        while service_name in self.instances and self.instances[service_name]:
            config = self.configs.get(service_name, ServiceConfig(service_name))
            
            for instance in self.instances[service_name]:
                try:
                    start_time = time.time()
                    
                    async with self.session.get(
                        f"{instance.url}{config.health_check_path}",
                        timeout=aiohttp.ClientTimeout(total=config.health_check_timeout)
                    ) as response:
                        response_time = time.time() - start_time
                        
                        if response.status == 200:
                            instance.status = ServiceStatus.HEALTHY
                        else:
                            instance.status = ServiceStatus.UNHEALTHY
                        
                        instance.response_time = response_time
                        instance.last_health_check = datetime.utcnow()
                        
                except Exception as e:
                    instance.status = ServiceStatus.UNHEALTHY
                    instance.last_health_check = datetime.utcnow()
                    logger.warning(f"Health check failed for {instance.id}: {e}")
            
            await asyncio.sleep(config.health_check_interval)
    
    async def call_service(
        self,
        service_name: str,
        method: str = "GET",
        path: str = "",
        headers: Optional[Dict[str, str]] = None,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """Call a service through the service mesh."""
        
        # Get instances and config
        instances = self.instances.get(service_name, [])
        if not instances:
            raise Exception(f"No instances found for service: {service_name}")
        
        config = self.configs.get(service_name, ServiceConfig(service_name))
        
        # Select instance using load balancer
        load_balancer = self.load_balancers.get(service_name)
        if not load_balancer:
            load_balancer = LoadBalancer()
            self.load_balancers[service_name] = load_balancer
        
        instance = load_balancer.select_instance(service_name, instances)
        if not instance:
            raise Exception(f"No healthy instances available for service: {service_name}")
        
        # Build request
        url = f"{instance.url}{path}"
        request_timeout = timeout or config.timeout
        
        # Update metrics
        self.metrics[service_name]["requests"] += 1
        self.metrics[service_name]["last_request"] = datetime.utcnow()
        
        # Make request with circuit breaker
        circuit_breaker = self.circuit_breakers.get(service_name)
        if not circuit_breaker:
            circuit_breaker = CircuitBreaker()
            self.circuit_breakers[service_name] = circuit_breaker
        
        async def make_request():
            instance.connection_count += 1
            
            try:
                start_time = time.time()
                
                async with self.session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=data,
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=request_timeout)
                ) as response:
                    response_time = time.time() - start_time
                    
                    # Update metrics
                    self.metrics[service_name]["successes"] += 1
                    self.metrics[service_name]["response_times"].append(response_time)
                    
                    # Keep only last 100 response times
                    if len(self.metrics[service_name]["response_times"]) > 100:
                        self.metrics[service_name]["response_times"].pop(0)
                    
                    result = {
                        "status_code": response.status,
                        "headers": dict(response.headers),
                        "data": await response.json() if response.content_type == "application/json" else await response.text(),
                        "response_time": response_time,
                        "instance_id": instance.id
                    }
                    
                    return result
                    
            except Exception as e:
                self.metrics[service_name]["failures"] += 1
                raise e
            finally:
                instance.connection_count -= 1
        
        # Execute with retry logic
        last_exception = None
        for attempt in range(config.retry_attempts + 1):
            try:
                return await circuit_breaker.call(make_request)
            except Exception as e:
                last_exception = e
                if attempt < config.retry_attempts:
                    await asyncio.sleep(config.retry_delay * (2 ** attempt))  # Exponential backoff
        
        raise last_exception
    
    def get_service_instances(self, service_name: str) -> List[ServiceInstance]:
        """Get all instances for a service."""
        return self.instances.get(service_name, [])
    
    def get_service_metrics(self, service_name: str) -> Dict[str, Any]:
        """Get metrics for a service."""
        metrics = self.metrics.get(service_name, {}).copy()
        instances = self.instances.get(service_name, [])
        
        # Calculate additional metrics
        if metrics["response_times"]:
            metrics["avg_response_time"] = sum(metrics["response_times"]) / len(metrics["response_times"])
            metrics["min_response_time"] = min(metrics["response_times"])
            metrics["max_response_time"] = max(metrics["response_times"])
        else:
            metrics["avg_response_time"] = 0
            metrics["min_response_time"] = 0
            metrics["max_response_time"] = 0
        
        metrics["success_rate"] = (
            metrics["successes"] / metrics["requests"] * 100
            if metrics["requests"] > 0 else 0
        )
        
        metrics["total_instances"] = len(instances)
        metrics["healthy_instances"] = len([
            i for i in instances if i.status == ServiceStatus.HEALTHY
        ])
        
        # Circuit breaker state
        if service_name in self.circuit_breakers:
            metrics["circuit_breaker_state"] = self.circuit_breakers[service_name].state
        
        return metrics
    
    def get_mesh_status(self) -> Dict[str, Any]:
        """Get overall mesh status."""
        status = {
            "services": {},
            "total_requests": 0,
            "total_successes": 0,
            "total_failures": 0,
            "uptime": datetime.utcnow().isoformat()
        }
        
        for service_name in self.instances.keys():
            status["services"][service_name] = {
                "instances": len(self.instances[service_name]),
                "healthy_instances": len([
                    i for i in self.instances[service_name] if i.status == ServiceStatus.HEALTHY
                ]),
                "metrics": self.get_service_metrics(service_name)
            }
            
            # Aggregate totals
            metrics = self.metrics.get(service_name, {})
            status["total_requests"] += metrics.get("requests", 0)
            status["total_successes"] += metrics.get("successes", 0)
            status["total_failures"] += metrics.get("failures", 0)
        
        return status

# Global service mesh instance
service_mesh = ServiceMesh()

# Initialize default services
async def initialize_default_services():
    """Initialize default services in the mesh."""
    
    # Start mesh
    await service_mesh.start()
    
    # Staff Management Service
    service_mesh.register_service(
        ServiceInstance(
            id="staff-management-1",
            name="staff-management",
            host="localhost",
            port=8001,
            weight=2
        ),
        ServiceConfig(
            name="staff-management",
            load_balancing=LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN,
            health_check_interval=30
        )
    )
    
    # Guest Experience Service
    service_mesh.register_service(
        ServiceInstance(
            id="guest-experience-1",
            name="guest-experience",
            host="localhost",
            port=8002,
            weight=1
        ),
        ServiceConfig(
            name="guest-experience",
            load_balancing=LoadBalancingStrategy.ROUND_ROBIN,
            health_check_interval=30
        )
    )
    
    # Operations Service
    service_mesh.register_service(
        ServiceInstance(
            id="operations-1",
            name="operations",
            host="localhost",
            port=8003,
            weight=1
        ),
        ServiceConfig(
            name="operations",
            load_balancing=LoadBalancingStrategy.LEAST_CONNECTIONS,
            health_check_interval=30
        )
    )
    
    # Strategic Intelligence Service
    service_mesh.register_service(
        ServiceInstance(
            id="strategic-intelligence-1",
            name="strategic-intelligence",
            host="localhost",
            port=8004,
            weight=1
        ),
        ServiceConfig(
            name="strategic-intelligence",
            load_balancing=LoadBalancingStrategy.ROUND_ROBIN,
            health_check_interval=30
        )
    )
    
    # Analytics Service
    service_mesh.register_service(
        ServiceInstance(
            id="analytics-1",
            name="analytics",
            host="localhost",
            port=8005,
            weight=1
        ),
        ServiceConfig(
            name="analytics",
            load_balancing=LoadBalancingStrategy.ROUND_ROBIN,
            health_check_interval=30
        )
    )
    
    # Revenue Management Service
    service_mesh.register_service(
        ServiceInstance(
            id="revenue-management-1",
            name="revenue-management",
            host="localhost",
            port=8006,
            weight=1
        ),
        ServiceConfig(
            name="revenue-management",
            load_balancing=LoadBalancingStrategy.ROUND_ROBIN,
            health_check_interval=30
        )
    )
    
    logger.info("Default services initialized in service mesh")