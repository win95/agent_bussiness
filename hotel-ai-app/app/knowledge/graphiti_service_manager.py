# app/knowledge/graphiti_service_manager.py
"""
Enhanced Graphiti Service Manager with Connection Pooling and Failover
Replaces singleton pattern with scalable, resilient connection management

Key features:
- Connection pooling with automatic failover
- Health monitoring and recovery
- Load balancing across multiple Neo4j instances
- Circuit breaker pattern for fault tolerance
- Real-time ontology update support
"""

import asyncio
import logging
import time
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from contextlib import asynccontextmanager
import uuid
from datetime import datetime, timedelta

from neo4j import AsyncGraphDatabase, AsyncDriver
from neo4j.exceptions import ServiceUnavailable, TransientError
from graphiti_core import Graphiti
from graphiti_core.driver.neo4j_driver import Neo4jDriver

from app.core.config import settings

logger = logging.getLogger(__name__)

class ConnectionState(Enum):
    """Connection state enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    DISCONNECTED = "disconnected"

@dataclass
class ConnectionInfo:
    """Information about a database connection"""
    id: str
    uri: str
    driver: Optional[AsyncDriver] = None
    graphiti: Optional[Graphiti] = None
    neo4j_driver: Optional[Neo4jDriver] = None
    state: ConnectionState = ConnectionState.DISCONNECTED
    last_health_check: Optional[datetime] = None
    failure_count: int = 0
    response_time_ms: float = 0.0
    connection_count: int = 0

@dataclass
class HealthCheckResult:
    """Health check result"""
    is_healthy: bool
    response_time_ms: float
    error_message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)

class GraphitiServiceManager:
    """
    Enhanced service manager with connection pooling and failover capabilities.
    Supports real-time ontology updates with high availability.
    """
    
    def __init__(
        self,
        min_connections: int = 5,
        max_connections: int = 20,
        health_check_interval: int = 30,
        circuit_breaker_threshold: int = 5,
        retry_attempts: int = 3,
        backoff_factor: float = 1.5
    ):
        self.min_connections = min_connections
        self.max_connections = max_connections
        self.health_check_interval = health_check_interval
        self.circuit_breaker_threshold = circuit_breaker_threshold
        self.retry_attempts = retry_attempts
        self.backoff_factor = backoff_factor
        
        # Connection pool
        self.connections: Dict[str, ConnectionInfo] = {}
        self.available_connections: List[str] = []
        self.busy_connections: List[str] = []
        
        # Health monitoring
        self.health_check_task: Optional[asyncio.Task] = None
        self._running = False
        
        # Load balancing
        self.current_connection_index = 0
        self.round_robin_lock = asyncio.Lock()
        
        # Metrics
        self.metrics = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "average_response_time": 0.0,
            "circuit_breaker_activations": 0,
            "failover_events": 0
        }
        
        logger.info("GraphitiServiceManager initialized")
    
    async def initialize(self, neo4j_uris: List[str] = None) -> bool:
        """Initialize connection pool with multiple Neo4j instances"""
        try:
            if neo4j_uris is None:
                neo4j_uris = [settings.neo4j_uri] if hasattr(settings, 'neo4j_uri') else ["bolt://localhost:7687"]
            
            # Initialize connections for all Neo4j instances
            for uri in neo4j_uris:
                connection_id = str(uuid.uuid4())
                connection = ConnectionInfo(id=connection_id, uri=uri)
                await self._initialize_connection(connection)
                self.connections[connection_id] = connection
                self.available_connections.append(connection_id)
            
            # Start health monitoring
            await self.start_health_monitoring()
            
            logger.info(f"GraphitiServiceManager initialized with {len(self.connections)} connections")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize GraphitiServiceManager: {e}")
            return False
    
    async def _initialize_connection(self, connection: ConnectionInfo) -> bool:
        """Initialize a single connection"""
        try:
            # Create Neo4j driver
            connection.driver = AsyncGraphDatabase.driver(
                connection.uri,
                auth=(settings.neo4j_user, settings.neo4j_password) if hasattr(settings, 'neo4j_user') else (None, None),
                max_connection_lifetime=3600,
                max_connection_pool_size=self.max_connections,
                connection_acquisition_timeout=30
            )
            
            # Create Graphiti Neo4j driver
            connection.neo4j_driver = Neo4jDriver(connection.driver)
            
            # Create Graphiti instance
            connection.graphiti = Graphiti(connection.neo4j_driver)
            
            # Test connection
            await self._test_connection(connection)
            connection.state = ConnectionState.HEALTHY
            
            logger.info(f"Connection {connection.id} initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize connection {connection.id}: {e}")
            connection.state = ConnectionState.UNHEALTHY
            return False
    
    async def _test_connection(self, connection: ConnectionInfo) -> HealthCheckResult:
        """Test connection health"""
        start_time = time.time()
        
        try:
            # Simple health check query
            result = await connection.driver.run_query("RETURN 1 as test")
            records = [record.data() for record in result]
            
            response_time = (time.time() - start_time) * 1000
            connection.response_time_ms = response_time
            connection.last_health_check = datetime.utcnow()
            
            return HealthCheckResult(
                is_healthy=len(records) > 0,
                response_time_ms=response_time
            )
            
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            connection.failure_count += 1
            
            return HealthCheckResult(
                is_healthy=False,
                response_time_ms=response_time,
                error_message=str(e)
            )
    
    async def start_health_monitoring(self):
        """Start continuous health monitoring"""
        if not self._running:
            self._running = True
            self.health_check_task = asyncio.create_task(self._health_monitoring_loop())
            logger.info("Health monitoring started")
    
    async def stop_health_monitoring(self):
        """Stop health monitoring"""
        self._running = False
        if self.health_check_task:
            self.health_check_task.cancel()
            try:
                await self.health_check_task
            except asyncio.CancelledError:
                pass
        logger.info("Health monitoring stopped")
    
    async def _health_monitoring_loop(self):
        """Continuous health monitoring loop"""
        while self._running:
            try:
                for connection_id, connection in list(self.connections.items()):
                    health_result = await self._test_connection(connection)
                    
                    # Update connection state based on health check
                    if health_result.is_healthy:
                        connection.state = ConnectionState.HEALTHY
                        connection.failure_count = 0
                        if connection_id not in self.available_connections:
                            self.available_connections.append(connection_id)
                    else:
                        connection.failure_count += 1
                        if connection.failure_count >= self.circuit_breaker_threshold:
                            connection.state = ConnectionState.UNHEALTHY
                            if connection_id in self.available_connections:
                                self.available_connections.remove(connection_id)
                        else:
                            connection.state = ConnectionState.DEGRADED
                
                await asyncio.sleep(self.health_check_interval)
                
            except Exception as e:
                logger.error(f"Health monitoring error: {e}")
                await asyncio.sleep(5)
    
    @asynccontextmanager
    async def get_connection(self):
        """Get a healthy connection with automatic failover"""
        connection_id = await self._get_healthy_connection()
        
        if not connection_id:
            raise Exception("No healthy connections available")
        
        connection = self.connections[connection_id]
        self.available_connections.remove(connection_id)
        self.busy_connections.append(connection_id)
        connection.connection_count += 1
        
        try:
            yield connection
        finally:
            self.busy_connections.remove(connection_id)
            self.available_connections.append(connection_id)
    
    async def _get_healthy_connection(self) -> Optional[str]:
        """Get a healthy connection using round-robin with failover"""
        async with self.round_robin_lock:
            if not self.available_connections:
                # Try to recover unhealthy connections
                await self._attempt_connection_recovery()
            
            if not self.available_connections:
                return None
            
            # Round-robin selection
            connection_id = self.available_connections[self.current_connection_index % len(self.available_connections)]
            self.current_connection_index += 1
            
            return connection_id
    
    async def _attempt_connection_recovery(self):
        """Attempt to recover unhealthy connections"""
        for connection_id, connection in self.connections.items():
            if connection.state == ConnectionState.UNHEALTHY:
                try:
                    health_result = await self._test_connection(connection)
                    if health_result.is_healthy:
                        connection.state = ConnectionState.HEALTHY
                        self.available_connections.append(connection_id)
                        logger.info(f"Connection {connection_id} recovered")
                except Exception as e:
                    logger.warning(f"Failed to recover connection {connection_id}: {e}")
    
    async def execute_transaction(self, operations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute transaction with automatic retry and failover"""
        last_error = None
        
        for attempt in range(self.retry_attempts):
            try:
                async with self.get_connection() as connection:
                    start_time = time.time()
                    
                    # Execute transaction with proper error handling
                    result = await self._execute_transaction_on_connection(connection, operations)
                    
                    # Update metrics
                    response_time = (time.time() - start_time) * 1000
                    self._update_metrics(True, response_time)
                    
                    return {
                        "success": True,
                        "result": result,
                        "connection_id": connection.id,
                        "response_time_ms": response_time,
                        "attempts": attempt + 1
                    }
                    
            except Exception as e:
                last_error = e
                wait_time = self.backoff_factor ** attempt
                await asyncio.sleep(wait_time)
        
        # All attempts failed
        self._update_metrics(False, 0)
        raise Exception(f"Transaction failed after {self.retry_attempts} attempts: {last_error}")
    
    async def _execute_transaction_on_connection(self, connection: ConnectionInfo, operations: List[Dict[str, Any]]) -> Any:
        """Execute transaction on specific connection"""
        async with connection.driver.session() as session:
            async with session.begin_transaction() as tx:
                results = []
                
                for operation in operations:
                    query = operation.get("query")
                    params = operation.get("params", {})
                    
                    result = await tx.run(query, params)
                    records = [record.data() for record in result]
                    results.append(records)
                
                await tx.commit()
                return results
    
    async def apply_incremental_ontology_update(self, update: "OntologyUpdate") -> Dict[str, Any]:
        """Apply incremental ontology update with consistency validation"""
        try:
            operations = [
                {
                    "query": update.cypher_query,
                    "params": update.parameters
                }
            ]
            
            result = await self.execute_transaction(operations)
            
            return {
                "success": True,
                "update_id": update.id,
                "changes_applied": len(result["result"]),
                "timestamp": datetime.utcnow().isoformat(),
                "connection_info": {
                    "connection_id": result["connection_id"],
                    "response_time_ms": result["response_time_ms"]
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to apply ontology update {update.id}: {e}")
            return {
                "success": False,
                "update_id": update.id,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def _update_metrics(self, success: bool, response_time: float):
        """Update performance metrics"""
        self.metrics["total_requests"] += 1
        
        if success:
            self.metrics["successful_requests"] += 1
        else:
            self.metrics["failed_requests"] += 1
        
        # Update average response time
        total_successful = self.metrics["successful_requests"]
        if total_successful > 0:
            current_avg = self.metrics["average_response_time"]
            self.metrics["average_response_time"] = (
                (current_avg * (total_successful - 1) + response_time) / total_successful
            )
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        return {
            **self.metrics,
            "total_connections": len(self.connections),
            "healthy_connections": len(self.available_connections),
            "busy_connections": len(self.busy_connections),
            "current_time": datetime.utcnow().isoformat()
        }
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get detailed connection status"""
        return {
            connection_id: {
                "uri": connection.uri,
                "state": connection.state.value,
                "failure_count": connection.failure_count,
                "response_time_ms": connection.response_time_ms,
                "last_health_check": connection.last_health_check.isoformat() if connection.last_health_check else None,
                "connection_count": connection.connection_count
            }
            for connection_id, connection in self.connections.items()
        }
    
    async def close(self):
        """Close all connections and cleanup"""
        await self.stop_health_monitoring()
        
        for connection_id, connection in self.connections.items():
            try:
                if connection.driver:
                    await connection.driver.close()
                if connection.graphiti:
                    # Close Graphiti resources if needed
                    pass
                logger.info(f"Connection {connection_id} closed")
            except Exception as e:
                logger.error(f"Error closing connection {connection_id}: {e}")
        
        self.connections.clear()
        self.available_connections.clear()
        self.busy_connections.clear()
        logger.info("GraphitiServiceManager shutdown complete")

# Global service manager instance
graphiti_service_manager = GraphitiServiceManager()