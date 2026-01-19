"""
Graphiti Admin Manager
Administrative operations for Graphiti knowledge graph system
"""
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

from .graphiti_client import GraphitiClient, GraphitiConfig
from .graphiti_cache import GraphitiCacheManager

logger = logging.getLogger(__name__)


class GraphitiAdminManager:
    """
    Administrative manager for Graphiti operations
    Handles health checks, performance monitoring, and system maintenance
    """
    
    def __init__(self, config: GraphitiConfig):
        self.config = config
        self.graphiti_client = GraphitiClient(config)
        self.cache_manager = GraphitiCacheManager(config)
        self._initialized = False
    
    async def initialize(self):
        """Initialize admin manager and all components"""
        try:
            await self.graphiti_client.initialize()
            await self.cache_manager.initialize()
            self._initialized = True
            logger.info("Graphiti admin manager initialized")
        except Exception as e:
            logger.error(f"Failed to initialize admin manager: {e}")
            raise
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get comprehensive health status of the Graphiti system"""
        try:
            health_status = {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": "healthy",
                "components": {},
                "issues": []
            }
            
            # Check Neo4j connectivity
            try:
                neo4j_connected = await self.graphiti_client.neo4j_manager.verify_connectivity()
                health_status["components"]["neo4j"] = {
                    "status": "healthy" if neo4j_connected else "unhealthy",
                    "connected": neo4j_connected
                }
                if not neo4j_connected:
                    health_status["issues"].append("Neo4j connection failed")
                    health_status["overall_status"] = "unhealthy"
            except Exception as e:
                health_status["components"]["neo4j"] = {
                    "status": "error",
                    "error": str(e)
                }
                health_status["issues"].append(f"Neo4j error: {e}")
                health_status["overall_status"] = "error"
            
            # Check Redis connectivity
            try:
                redis_info = await self.cache_manager.get_redis_info()
                if redis_info and redis_info.get("connected"):
                    health_status["components"]["redis"] = {
                        "status": "healthy",
                        "connected": True,
                        "keys": redis_info.get("graphiti_keys", 0)
                    }
                else:
                    health_status["components"]["redis"] = {
                        "status": "warning",
                        "connected": False,
                        "message": "Redis not available (using memory cache only)"
                    }
                    if health_status["overall_status"] == "healthy":
                        health_status["overall_status"] = "warning"
            except Exception as e:
                health_status["components"]["redis"] = {
                    "status": "error",
                    "error": str(e)
                }
                health_status["issues"].append(f"Redis error: {e}")
            
            # Check indexes
            try:
                index_status = await self.graphiti_client.check_indexes()
                health_status["components"]["indexes"] = {
                    "status": "healthy" if index_status["status"] == "ready" else "error",
                    "index_count": index_status.get("index_count", 0)
                }
                if index_status["status"] != "ready":
                    health_status["issues"].append("Index issues detected")
                    if health_status["overall_status"] == "healthy":
                        health_status["overall_status"] = "warning"
            except Exception as e:
                health_status["components"]["indexes"] = {
                    "status": "error",
                    "error": str(e)
                }
                health_status["issues"].append(f"Index error: {e}")
            
            return health_status
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": "error",
                "error": str(e),
                "components": {},
                "issues": [f"Health check failed: {e}"]
            }
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics and statistics"""
        try:
            metrics = {
                "timestamp": datetime.utcnow().isoformat(),
                "graphiti_connected": self._initialized,
                "cache_stats": {},
                "neo4j_stats": {},
                "memory_usage": {}
            }
            
            # Cache statistics
            try:
                cache_stats = await self.cache_manager.get_stats()
                metrics["cache_stats"] = cache_stats
                
                memory_cache_info = await self.cache_manager.get_memory_cache_info()
                metrics["memory_usage"]["cache"] = memory_cache_info
                
                redis_info = await self.cache_manager.get_redis_info()
                metrics["memory_usage"]["redis"] = redis_info
                
            except Exception as e:
                metrics["cache_stats"] = {"error": str(e)}
            
            # Neo4j graph statistics
            try:
                graph_stats = await self.graphiti_client.get_graph_statistics()
                metrics["neo4j_stats"] = graph_stats
            except Exception as e:
                metrics["neo4j_stats"] = {"error": str(e)}
            
            # System performance
            try:
                import psutil
                import os
                
                process = psutil.Process(os.getpid())
                metrics["system"] = {
                    "cpu_percent": process.cpu_percent(),
                    "memory_mb": round(process.memory_info().rss / 1024 / 1024, 2),
                    "memory_percent": process.memory_percent()
                }
            except ImportError:
                metrics["system"] = {"error": "psutil not available"}
            except Exception as e:
                metrics["system"] = {"error": str(e)}
            
            return metrics
            
        except Exception as e:
            logger.error(f"Performance metrics failed: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e)
            }
    
    async def create_missing_indexes(self) -> Dict[str, Any]:
        """Create missing Neo4j indexes and constraints"""
        try:
            result = {
                "timestamp": datetime.utcnow().isoformat(),
                "status": "success",
                "created_indexes": [],
                "created_constraints": [],
                "errors": []
            }
            
            # Essential indexes for hotel operations
            index_queries = [
                {
                    "name": "entity_name_index",
                    "query": "CREATE INDEX entity_name_index IF NOT EXISTS FOR (e:Entity) ON (e.name)"
                },
                {
                    "name": "entity_type_index", 
                    "query": "CREATE INDEX entity_type_index IF NOT EXISTS FOR (e:Entity) ON (e.type)"
                },
                {
                    "name": "guest_email_index",
                    "query": "CREATE INDEX guest_email_index IF NOT EXISTS FOR (g:Guest) ON (g.email)"
                },
                {
                    "name": "booking_id_index",
                    "query": "CREATE INDEX booking_id_index IF NOT EXISTS FOR (b:Booking) ON (b.booking_id)"
                },
                {
                    "name": "room_number_index",
                    "query": "CREATE INDEX room_number_index IF NOT EXISTS FOR (r:Room) ON (r.room_number)"
                }
            ]
            
            for index_def in index_queries:
                try:
                    await self.graphiti_client.neo4j_manager.execute_query(index_def["query"])
                    result["created_indexes"].append(index_def["name"])
                    logger.info(f"Created index: {index_def['name']}")
                except Exception as e:
                    result["errors"].append(f"Index {index_def['name']}: {e}")
            
            # Essential constraints
            constraint_queries = [
                {
                    "name": "entity_id_unique",
                    "query": "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE"
                }
            ]
            
            for constraint_def in constraint_queries:
                try:
                    await self.graphiti_client.neo4j_manager.execute_query(constraint_def["query"])
                    result["created_constraints"].append(constraint_def["name"])
                    logger.info(f"Created constraint: {constraint_def['name']}")
                except Exception as e:
                    result["errors"].append(f"Constraint {constraint_def['name']}: {e}")
            
            if result["errors"]:
                result["status"] = "partial_success"
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "status": "error",
                "error": str(e)
            }
    
    async def clear_all_caches(self) -> Dict[str, Any]:
        """Clear all caches (memory and Redis)"""
        try:
            result = {
                "timestamp": datetime.utcnow().isoformat(),
                "status": "success",
                "cleared_memory": False,
                "cleared_redis": False,
                "errors": []
            }
            
            # Clear memory cache
            try:
                await self.cache_manager.clear_memory_cache()
                result["cleared_memory"] = True
                logger.info("Memory cache cleared")
            except Exception as e:
                result["errors"].append(f"Memory cache: {e}")
            
            # Clear Redis cache
            try:
                await self.cache_manager.clear_all_cache()
                result["cleared_redis"] = True
                logger.info("Redis cache cleared")
            except Exception as e:
                result["errors"].append(f"Redis cache: {e}")
            
            if result["errors"]:
                result["status"] = "partial_success"
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to clear caches: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "status": "error",
                "error": str(e)
            }
    
    async def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        try:
            info = {
                "timestamp": datetime.utcnow().isoformat(),
                "version": "1.0.0",
                "config": {
                    "neo4j_uri": self.config.neo4j_uri,
                    "neo4j_username": self.config.neo4j_username,
                    "redis_url": self.config.redis_url,
                    "database": self.config.database
                },
                "components": {
                    "graphiti_client": "initialized" if self.graphiti_client._is_connected else "not_initialized",
                    "cache_manager": "initialized" if self.cache_manager._redis_available is not None else "not_initialized"
                }
            }
            
            # Get uptime (approximate)
            info["uptime_hours"] = "unknown"  # Would need to track start time
            
            return info
            
        except Exception as e:
            logger.error(f"Failed to get system info: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e)
            }
    
    async def run_diagnostics(self) -> Dict[str, Any]:
        """Run comprehensive diagnostics"""
        try:
            diagnostics = {
                "timestamp": datetime.utcnow().isoformat(),
                "tests": [],
                "summary": {"passed": 0, "failed": 0, "warnings": 0}
            }
            
            # Test 1: Neo4j connectivity
            try:
                connected = await self.graphiti_client.neo4j_manager.verify_connectivity()
                diagnostics["tests"].append({
                    "name": "Neo4j Connectivity",
                    "status": "passed" if connected else "failed",
                    "details": {"connected": connected}
                })
                diagnostics["summary"]["passed" if connected else "failed"] += 1
            except Exception as e:
                diagnostics["tests"].append({
                    "name": "Neo4j Connectivity",
                    "status": "failed",
                    "error": str(e)
                })
                diagnostics["summary"]["failed"] += 1
            
            # Test 2: Index availability
            try:
                index_status = await self.graphiti_client.check_indexes()
                has_indexes = index_status.get("index_count", 0) > 0
                diagnostics["tests"].append({
                    "name": "Index Availability",
                    "status": "passed" if has_indexes else "warning",
                    "details": index_status
                })
                if has_indexes:
                    diagnostics["summary"]["passed"] += 1
                else:
                    diagnostics["summary"]["warnings"] += 1
            except Exception as e:
                diagnostics["tests"].append({
                    "name": "Index Availability",
                    "status": "failed",
                    "error": str(e)
                })
                diagnostics["summary"]["failed"] += 1
            
            # Test 3: Cache functionality
            try:
                await self.cache_manager.set("diagnostic_test", "test_value")
                cached_value = await self.cache_manager.get("diagnostic_test")
                cache_works = cached_value == "test_value"
                await self.cache_manager.delete("diagnostic_test")
                
                diagnostics["tests"].append({
                    "name": "Cache Functionality",
                    "status": "passed" if cache_works else "failed",
                    "details": {"working": cache_works}
                })
                diagnostics["summary"]["passed" if cache_works else "failed"] += 1
            except Exception as e:
                diagnostics["tests"].append({
                    "name": "Cache Functionality",
                    "status": "failed",
                    "error": str(e)
                })
                diagnostics["summary"]["failed"] += 1
            
            # Overall status
            total = diagnostics["summary"]["passed"] + diagnostics["summary"]["failed"] + diagnostics["summary"]["warnings"]
            if diagnostics["summary"]["failed"] == 0:
                diagnostics["overall_status"] = "healthy"
            elif diagnostics["summary"]["failed"] < total / 2:
                diagnostics["overall_status"] = "warning"
            else:
                diagnostics["overall_status"] = "unhealthy"
            
            return diagnostics
            
        except Exception as e:
            logger.error(f"Diagnostics failed: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": "error",
                "error": str(e)
            }
    
    async def close(self):
        """Close admin manager and all components"""
        try:
            await self.graphiti_client.close()
            await self.cache_manager.close()
            self._initialized = False
            logger.info("Graphiti admin manager closed")
        except Exception as e:
            logger.error(f"Error closing admin manager: {e}")