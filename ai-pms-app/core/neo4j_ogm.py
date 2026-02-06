"""
Neo4j OGM Manager with Dependency Injection
Enhanced Neo4j connection management for pyneo4j-ogm integration
"""

from typing import AsyncGenerator, Optional, Dict, Any
import logging
from contextlib import asynccontextmanager

from neo4j import AsyncGraphDatabase, AsyncDriver

# Handle pyneo4j_ogm imports gracefully
try:
    from pyneo4j_ogm import OGM
    pyneo4j_ogm_available = True
except ImportError as e:
    logging.warning(f"pyneo4j_ogm not available: {e}")
    # Use mock implementation as fallback
    try:
        from pyneo4j_ogm_mock import OGM
        pyneo4j_ogm_available = True
        logging.info("Using mock pyneo4j_ogm implementation")
    except ImportError:
        OGM = None
        pyneo4j_ogm_available = False

from core.config import settings
from core.neo4j_db import neo4j_manager

logger = logging.getLogger(__name__)


class Neo4jOGMManager:
    """Enhanced Neo4j manager with OGM integration and dependency injection"""
    
    def __init__(self):
        self._driver = None
        self._ogm = None
        self._initialized = False
        
    async def initialize(self):
        """Initialize Neo4j driver and OGM"""
        if self._initialized:
            return
            
        try:
            # Get existing driver or create new one
            if hasattr(neo4j_manager, '_driver') and neo4j_manager._driver:
                self._driver = neo4j_manager._driver
                logger.info("Using existing Neo4j driver from neo4j_manager")
            else:
                self._driver = AsyncGraphDatabase.driver(
                    settings.NEO4J_URI,
                    auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD),
                    max_connection_lifetime=3600,
                    max_connection_pool_size=50,
                    connection_acquisition_timeout=60
                )
                logger.info("Created new Neo4j driver for OGM")
            
            # Initialize OGM if available
            if pyneo4j_ogm_available and OGM:
                self._ogm = OGM(self._driver)
                logger.info("Neo4j OGM initialized successfully")
            else:
                logger.warning("OGM not available - using raw Neo4j driver only")
                self._ogm = None
                
            self._initialized = True
            
            # Test connectivity
            await self._test_connectivity()
            logger.info("Neo4j OGM manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Neo4j OGM manager: {e}")
            raise

    async def _test_connectivity(self):
        """Test Neo4j connectivity"""
        try:
            if self._driver:
                session = self._driver.session(database=settings.NEO4J_DATABASE)
                result = await session.run("RETURN 1 as test")
                record = await result.single()
                await session.close()
                
                if record is None:
                    raise Exception("Neo4j connectivity test failed")
            else:
                raise Exception("Neo4j driver not available")
                
        except Exception as e:
            logger.error(f"Neo4j connectivity test failed: {e}")
            raise

    @property
    def driver(self) -> Optional[AsyncDriver]:
        """Get Neo4j driver"""
        return self._driver

    @property
    def ogm(self):
        """Get OGM instance"""
        if not self._initialized:
            raise RuntimeError("Neo4jOGMManager not initialized. Call initialize() first.")
        return self._ogm

    @asynccontextmanager
    async def get_session(self, database: Optional[str] = None):
        """Get Neo4j session with proper context management"""
        if not self._driver:
            raise RuntimeError("Neo4j driver not initialized")
            
        db_name = database or settings.NEO4J_DATABASE
        session = self._driver.session(database=db_name)
        
        try:
            yield session
        finally:
            if session:
                await session.close()

    async def execute_query(self, query: str, parameters: Optional[Dict[str, Any]] = None) -> list:
        """Execute raw Cypher query with proper error handling"""
        if not self._driver:
            raise RuntimeError("Neo4j driver not initialized")
            
        async with self.get_session() as session:
            try:
                result = await session.run(query, parameters or {})
                records = []
                async for record in result:
                    records.append(dict(record))
                return records
            except Exception as e:
                logger.error(f"Query execution failed: {query[:100]}... - {e}")
                raise

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        health = {
            "initialized": self._initialized,
            "driver_available": self._driver is not None,
            "ogm_available": self._ogm is not None,
            "database_connected": False,
            "database_version": None,
            "connection_pool_stats": None
        }
        
        if not self._initialized:
            return health
            
        try:
            # Test database connection
            async with self.get_session() as session:
                result = await session.run("RETURN 1 as test, version() as version")
                record = await result.single()
                if record:
                    health["database_connected"] = True
                    health["database_version"] = record.get("version")
                    
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            
        # Get connection pool stats if available
        try:
            if self._driver and hasattr(self._driver, '_pool'):
                pool = self._driver._pool
                if pool and hasattr(pool, 'metrics'):
                    pool_stats = pool.metrics()
                    health["connection_pool_stats"] = pool_stats
        except Exception:
            pass
            
        return health

    async def close(self):
        """Close Neo4j driver and cleanup"""
        if self._driver:
            await self._driver.close()
            self._driver = None
        self._ogm = None
        self._initialized = False
        logger.info("Neo4j OGM manager closed")

    async def get_database_info(self) -> Dict[str, Any]:
        """Get database information and statistics"""
        if not self._initialized:
            raise RuntimeError("Neo4jOGMManager not initialized")
            
        info = {}
        
        try:
            # Get node counts by label
            query = """
            CALL db.labels() YIELD label
            CALL apoc.cypher.run('MATCH (:' + label + ') RETURN count(*) as count', {})
            YIELD value
            RETURN label, value.count as count
            ORDER BY label
            """
            result = await self.execute_query(query)
            info["node_counts"] = {r["label"]: r["count"] for r in result}
            
        except Exception as e:
            logger.warning(f"Failed to get node counts: {e}")
            info["node_counts"] = {}
            
        try:
            # Get relationship counts by type
            query = """
            CALL db.relationshipTypes() YIELD relationshipType
            CALL apoc.cypher.run('MATCH ()-[r:' + relationshipType + ']->() RETURN count(*) as count', {})
            YIELD value
            RETURN relationshipType, value.count as count
            ORDER BY relationshipType
            """
            result = await self.execute_query(query)
            info["relationship_counts"] = {r["relationshipType"]: r["count"] for r in result}
            
        except Exception as e:
            logger.warning(f"Failed to get relationship counts: {e}")
            info["relationship_counts"] = {}
            
        try:
            # Get indexes information
            query = "CALL db.indexes() YIELD name, state, populationPercent, uniqueness RETURN *"
            result = await self.execute_query(query)
            info["indexes"] = result
            
        except Exception as e:
            logger.warning(f"Failed to get indexes: {e}")
            info["indexes"] = []
            
        return info


# FastAPI Dependency Injection
async def get_ogm():
    """
    FastAPI dependency to get OGM instance.
    Usage in endpoints:
        async def my_endpoint(ogm = Depends(get_ogm)):
            # Use OGM here
            agent = await ogm.find_one(Agent, {"id": agent_id})
    """
    if not neo4j_ogm_manager._initialized:
        await neo4j_ogm_manager.initialize()
        
    yield neo4j_ogm_manager.ogm


async def get_neo4j_driver():
    """
    FastAPI dependency to get Neo4j driver.
    Usage when raw Cypher is needed:
        async def my_endpoint(driver = Depends(get_neo4j_driver)):
            async with driver.session() as session:
                result = await session.run("MATCH (n) RETURN n")
    """
    if not neo4j_ogm_manager._initialized:
        await neo4j_ogm_manager.initialize()
        
    yield neo4j_ogm_manager.driver


# Global instance
neo4j_ogm_manager = Neo4jOGMManager()


# Application startup and shutdown handlers
async def startup_neo4j_ogm():
    """Initialize Neo4j OGM on application startup"""
    await neo4j_ogm_manager.initialize()
    
    # Initialize repository factory
    from models.graph.repositories import repository_factory
    await repository_factory.initialize()
    
    logger.info("Neo4j OGM system startup complete")


async def shutdown_neo4j_ogm():
    """Cleanup Neo4j OGM on application shutdown"""
    await neo4j_ogm_manager.close()
    logger.info("Neo4j OGM system shutdown complete")


# Utility functions
def get_database_config() -> Dict[str, Any]:
    """Get current database configuration"""
    return {
        "uri": settings.NEO4J_URI,
        "database": settings.NEO4J_DATABASE,
        "username": settings.NEO4J_USERNAME,
        "max_connection_lifetime": 3600,
        "max_connection_pool_size": 50,
        "connection_acquisition_timeout": 60
    }


async def validate_ogm_setup() -> Dict[str, Any]:
    """Validate OGM setup and return configuration status"""
    validation = {
        "ogm_available": False,
        "driver_available": False,
        "database_connected": False,
        "models_loaded": False,
        "issues": [],
        "recommendations": []
    }
    
    try:
        # Check if OGM is available
        validation["ogm_available"] = pyneo4j_ogm_available
        
        # Check if driver is available
        if neo4j_ogm_manager._driver:
            validation["driver_available"] = True
            
        # Check database connection
        health = await neo4j_ogm_manager.health_check()
        validation["database_connected"] = health.get("database_connected", False)
        
        # Check if models can be imported
        try:
            from models.graph.nodes import Agent, StaffAgent, Group
            from models.graph.relationships import MemberOf, HasSkill
            validation["models_loaded"] = True
        except Exception as e:
            validation["issues"].append(f"Model import failed: {e}")
            
        # Recommendations
        if not validation["database_connected"]:
            validation["recommendations"].append("Check Neo4j database connection")
        if not validation["models_loaded"]:
            validation["recommendations"].append("Verify model definitions")
            
    except Exception as e:
        validation["issues"].append(f"pyneo4j-ogm validation error: {e}")
        validation["recommendations"].append("Check pyneo4j-ogm installation")
    except Exception as e:
        validation["issues"].append(f"Validation error: {e}")
        
    return validation