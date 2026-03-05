"""
FalkorDB Manager - Replacement for Neo4j OGM
Provides OpenCypher-compatible graph database operations
"""

from __future__ import annotations

import logging
from typing import Any

from core.config import settings

logger = logging.getLogger(__name__)

# Try to import FalkorDB client
try:
    import falkordb

    FALKORDB_AVAILABLE = True
except ImportError:
    falkordb = None
    FALKORDB_AVAILABLE = False
    logger.warning("falkordb package not installed. Install with: pip install falkordb")


class FalkorDBManager:
    """
    FalkorDB manager with OpenCypher support.
    Drop-in replacement for Neo4jOGMManager interface.
    """

    _client: falkordb.Client | None
    _graph: falkordb.Graph | None
    _initialized: bool

    def __init__(self) -> None:
        self._client = None
        self._graph = None
        self._initialized = False

    async def initialize(self) -> bool:
        """Initialize FalkorDB client and graph"""
        if self._initialized:
            return True

        if not FALKORDB_AVAILABLE:
            logger.warning("FalkorDB not available - using fallback mode")
            return False

        try:
            self._client = falkordb.Client(
                host=settings.FALKORDB_HOST,
                port=settings.FALKORDB_PORT,
                password=settings.FALKORDB_PASSWORD or None,
                ssl=settings.FALKORDB_USE_SSL,
            )
            self._graph = self._client.graph(settings.FALKORDB_DATABASE)
            self._initialized = True
            logger.info(
                f"FalkorDB initialized: {settings.FALKORDB_HOST}:{settings.FALKORDB_PORT}/{settings.FALKORDB_DATABASE}"
            )
            return True
        except Exception as e:
            logger.error(f"Failed to initialize FalkorDB: {e}")
            self._initialized = False
            return False

    @property
    def client(self) -> falkordb.Client | None:
        """Get FalkorDB client"""
        return self._client

    @property
    def graph(self) -> falkordb.Graph | None:
        """Get graph instance"""
        return self._graph

    def get_graph(self) -> falkordb.Graph | None:
        """Get graph instance (sync version for compatibility)"""
        return self._graph

    async def execute_query(
        self, query: str, parameters: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Execute OpenCypher query"""
        if not self._initialized or self._graph is None:
            raise RuntimeError("FalkorDB not initialized")

        try:
            result = self._graph.query(query, parameters or {})
            return [dict(record) for record in result]
        except Exception as e:
            logger.error(f"Query failed: {query[:100]}... - {e}")
            raise

    def execute_query_sync(
        self, query: str, parameters: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Execute OpenCypher query (sync version)"""
        if not self._initialized or self._graph is None:
            raise RuntimeError("FalkorDB not initialized")

        try:
            result = self._graph.query(query, parameters or {})
            return [dict(record) for record in result]
        except Exception as e:
            logger.error(f"Query failed: {query[:100]}... - {e}")
            raise

    async def health_check(self) -> dict[str, Any]:
        """Health check for FalkorDB"""
        health: dict[str, Any] = {
            "initialized": self._initialized,
            "client_available": self._client is not None,
            "graph_available": self._graph is not None,
            "available": FALKORDB_AVAILABLE,
        }

        if self._initialized and self._graph:
            try:
                result = self._graph.query("RETURN 1 as test")
                health["connected"] = len(result) > 0
            except Exception as e:
                health["connected"] = False
                health["error"] = str(e)
        else:
            health["connected"] = False

        return health

    async def close(self) -> None:
        """Close connections"""
        if self._client:
            try:
                self._client.close()
            except Exception as e:
                logger.error(f"Error closing FalkorDB client: {e}")
        self._client = None
        self._graph = None
        self._initialized = False
        logger.info("FalkorDB manager closed")

    async def get_database_info(self) -> dict[str, Any]:
        """Get database information"""
        if not self._initialized:
            return {"error": "Not initialized"}

        info: dict[str, Any] = {}

        try:
            # Get node counts
            result = self._graph.query("MATCH (n) RETURN labels(n)[0] as label, count(*) as count")
            info["node_counts"] = {r["label"]: r["count"] for r in result}
        except Exception as e:
            logger.warning(f"Failed to get node counts: {e}")
            info["node_counts"] = {}

        try:
            # Get relationship counts
            result = self._graph.query(
                "MATCH ()-[r]->() RETURN type(r) as rel_type, count(*) as count"
            )
            info["relationship_counts"] = {r["rel_type"]: r["count"] for r in result}
        except Exception as e:
            logger.warning(f"Failed to get relationship counts: {e}")
            info["relationship_counts"] = {}

        return info


# Context manager support
class FalkorDBSession:
    """Context manager for FalkorDB sessions"""

    def __init__(self, manager: FalkorDBManager):
        self._manager = manager
        self._graph = None

    async def __aenter__(self) -> falkordb.Graph | None:
        self._graph = self._manager.graph
        return self._graph

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        pass


# Global instance
falkordb_manager = FalkorDBManager()

# Backward compatibility alias
neo4j_ogm_manager = falkordb_manager


# Application startup and shutdown handlers
async def startup_falkordb():
    """Initialize FalkorDB on application startup"""
    success = await falkordb_manager.initialize()
    if success:
        logger.info("FalkorDB system startup complete")
    else:
        logger.warning("FalkorDB not available - using fallback mode")
    return success


async def shutdown_falkordb():
    """Cleanup FalkorDB on application shutdown"""
    await falkordb_manager.close()
    logger.info("FalkorDB system shutdown complete")


# Utility functions
def get_database_config() -> dict[str, Any]:
    """Get current database configuration"""
    return {
        "host": settings.FALKORDB_HOST,
        "port": settings.FALKORDB_PORT,
        "database": settings.FALKORDB_DATABASE,
        "ssl": settings.FALKORDB_USE_SSL,
        "available": FALKORDB_AVAILABLE,
    }


async def validate_setup() -> dict[str, Any]:
    """Validate FalkorDB setup and return configuration status"""
    validation = {
        "falkordb_available": FALKORDB_AVAILABLE,
        "client_available": falkordb_manager.client is not None,
        "database_connected": False,
        "issues": [],
        "recommendations": [],
    }

    try:
        health = await falkordb_manager.health_check()
        validation["database_connected"] = health.get("connected", False)
    except Exception as e:
        validation["issues"].append(f"Connection failed: {e}")
        validation["recommendations"].append("Check FalkorDB connection settings")

    if not validation["database_connected"]:
        validation["recommendations"].append("Ensure FalkorDB is running")

    return validation
