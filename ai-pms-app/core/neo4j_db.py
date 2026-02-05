# app/core/neo4j_db.py
"""
Neo4j database configuration and connection management for the pms-agent application.
Replaces the PostgreSQL-based ai_db.py with Neo4j graph database support.
"""

from neo4j import AsyncGraphDatabase, AsyncDriver
from typing import AsyncGenerator, Optional
from core.config import settings
import logging

logger = logging.getLogger(__name__)


class Neo4jManager:
    """Singleton Neo4j connection manager"""
    
    _instance: Optional['Neo4jManager'] = None
    _driver: Optional[AsyncDriver] = None
    
    def __new__(cls) -> 'Neo4jManager':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._driver is None:
            self._driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD),
                max_connection_lifetime=3600,
                max_connection_pool_size=50,
                connection_acquisition_timeout=60
            )
    
    async def connect(self):
        """Initialize the Neo4j connection with validation"""
        try:
            # Check if existing driver is available and healthy
            if self._driver is not None:
                try:
                    # Verify existing connection is still valid
                    await self.verify_connectivity()
                    return True
                except Exception:
                    # Connection is broken, close it and create a new one
                    try:
                        await self._driver.close()
                    except Exception:
                        pass  # Ignore errors during cleanup
                    self._driver = None
            
            # Create new driver if needed
            if self._driver is None:
                self._driver = AsyncGraphDatabase.driver(
                    settings.NEO4J_URI,
                    auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD),
                    max_connection_lifetime=3600,
                    max_connection_pool_size=50,
                    connection_acquisition_timeout=60
                )
            
            return await self.verify_connectivity()
            
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            self._driver = None
            raise
    
    def get_session(self, database: Optional[str] = None):
        """
        Get an async Neo4j session.
        
        Args:
            database: Name of the database to connect to (optional)
            
        Returns:
            Session for database operations (supports async context manager)
        """
        if database is None:
            database = settings.NEO4J_DATABASE
        
        return self._driver.session(database=database)
    
    async def execute_query(self, query: str, parameters: dict = None):
        """Execute a Neo4j query and return results"""
        session = self.get_session()
        try:
            result = await session.run(query, parameters or {})
            records = []
            async for record in result:
                # Convert Record to dict
                record_dict = dict(record)
                records.append(record_dict)
            return records
        finally:
            await session.close()
    
    async def close(self):
        """Close the Neo4j driver connection"""
        if self._driver:
            await self._driver.close()
            self._driver = None
    
    async def verify_connectivity(self) -> bool:
        """Verify Neo4j database connectivity"""
        try:
            session = self.get_session()
            result = await session.run("RETURN 1 as test")
            record = await result.single()
            await session.close()
            return record is not None
        except Exception as e:
            logger.error(f"Neo4j connectivity check failed: {e}")
            return False


# Global Neo4j manager instance
neo4j_manager = Neo4jManager()


async def get_neo4j_session(database: Optional[str] = None) -> AsyncGenerator:
    """
    Dependency function to get a Neo4j session.
    Usage in FastAPI endpoints or services:
        async with get_neo4j_session() as session:
            await session.run("MATCH (n) RETURN n")
    """
    session = neo4j_manager.get_session(database)
    try:
        yield session
    finally:
        await session.close()


async def check_neo4j_connection() -> bool:
    """Health check function for Neo4j database"""
    return await neo4j_manager.verify_connectivity()


# Initialize database constraints and indexes
async def init_neo4j_constraints():
    """
    Initialize Neo4j database with necessary constraints and indexes.
    This should be called once during application startup.
    """
    
    constraints_queries = [
        # Agent constraints
        "CREATE CONSTRAINT agent_id_unique IF NOT EXISTS FOR (a:Agent) REQUIRE a.id IS UNIQUE",
        
        # User constraints  
        "CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.user_id IS UNIQUE",
        
        # Chat constraints
        "CREATE CONSTRAINT chat_id_unique IF NOT EXISTS FOR (c:Chat) REQUIRE c.id IS UNIQUE",
        
        # Integration constraints
        "CREATE CONSTRAINT integration_id_unique IF NOT EXISTS FOR (i:Integration) REQUIRE i.id IS UNIQUE",
        
        # Webhook constraints
        "CREATE CONSTRAINT webhook_id_unique IF NOT EXISTS FOR (w:Webhook) REQUIRE w.id IS UNIQUE",
    ]
    
    indexes_queries = [
        # Agent indexes for performance
        "CREATE INDEX agent_status_index IF NOT EXISTS FOR (a:Agent) ON (a.status)",
        "CREATE INDEX agent_group_index IF NOT EXISTS FOR (a:Agent) ON (a.group_names)",
        "CREATE INDEX agent_last_active_index IF NOT EXISTS FOR (a:Agent) ON (a.last_active_at)",
        "CREATE INDEX agent_created_at_index IF NOT EXISTS FOR (a:Agent) ON (a.created_at)",
        "CREATE INDEX agent_updated_at_index IF NOT EXISTS FOR (a:Agent) ON (a.updated_at)",
        "CREATE INDEX agent_current_task_index IF NOT EXISTS FOR (a:Agent) ON (a.current_task_id)",
        "CREATE INDEX agent_composite_status_group IF NOT EXISTS FOR (a:Agent) ON (a.status, a.group_names)",
        
        # Group indexes
        "CREATE INDEX group_name_index IF NOT EXISTS FOR (g:Group) ON (g.name)",
        "CREATE INDEX group_created_at_index IF NOT EXISTS FOR (g:Group) ON (g.created_at)",
        
        # Chat indexes
        "CREATE INDEX chat_user_id_index IF NOT EXISTS FOR (c:Chat) ON (c.user_id)",
        "CREATE INDEX chat_session_id_index IF NOT EXISTS FOR (c:Chat) ON (c.session_id)",
        "CREATE INDEX chat_created_at_index IF NOT EXISTS FOR (c:Chat) ON (c.created_at)",
        "CREATE INDEX chat_updated_at_index IF NOT EXISTS FOR (c:Chat) ON (c.updated_at)",
        "CREATE INDEX chat_status_index IF NOT EXISTS FOR (c:Chat) ON (c.status)",
        
        # Integration indexes
        "CREATE INDEX integration_platform_index IF NOT EXISTS FOR (i:Integration) ON (i.platform)",
        "CREATE INDEX integration_status_index IF NOT EXISTS FOR (i:Integration) ON (i.status)",
        "CREATE INDEX integration_name_index IF NOT EXISTS FOR (i:Integration) ON (i.name)",
        "CREATE INDEX integration_type_index IF NOT EXISTS FOR (i:Integration) ON (i.type)",
        "CREATE INDEX integration_created_at_index IF NOT EXISTS FOR (i:Integration) ON (i.created_at)",
        
        # Webhook indexes
        "CREATE INDEX webhook_status_index IF NOT EXISTS FOR (w:Webhook) ON (w.status)",
        "CREATE INDEX webhook_created_at_index IF NOT EXISTS FOR (w:Webhook) ON (w.created_at)",
        "CREATE INDEX webhook_url_index IF NOT EXISTS FOR (w:Webhook) ON (w.url)",
        
        # Workflow checkpoint indexes
        "CREATE INDEX checkpoint_thread_id IF NOT EXISTS FOR (c:Checkpoint) ON (c.thread_id)",
        "CREATE INDEX checkpoint_created_at IF NOT EXISTS FOR (c:Checkpoint) ON (c.created_at)",
        "CREATE INDEX checkpoint_checkpoint_ns IF NOT EXISTS FOR (c:Checkpoint) ON (c.checkpoint_ns)",
        "CREATE INDEX checkpoint_step IF NOT EXISTS FOR (c:Checkpoint) ON (c.step)",
        "CREATE INDEX checkpoint_thread_ns IF NOT EXISTS FOR (c:Checkpoint) ON (c.thread_id, c.checkpoint_ns)",
        
        # Thread indexes
        "CREATE INDEX thread_thread_id_unique IF NOT EXISTS FOR (t:Thread) REQUIRE t.thread_id IS UNIQUE",
        "CREATE INDEX thread_created_at IF NOT EXISTS FOR (t:Thread) ON (t.created_at)",
        "CREATE INDEX thread_updated_at IF NOT EXISTS FOR (t:Thread) ON (t.updated_at)",
        
        # CheckpointWrite indexes
        "CREATE INDEX checkpoint_write_task_id IF NOT EXISTS FOR (w:CheckpointWrite) ON (w.task_id)",
        "CREATE INDEX checkpoint_write_created_at IF NOT EXISTS FOR (w:CheckpointWrite) ON (w.created_at)",
        
        # Relationship indexes
        "CREATE INDEX agent_group_rel IF NOT EXISTS FOR ()-[r:MEMBER_OF]-() ON (r.created_at)",
        "CREATE INDEX checkpoint_version_rel IF NOT EXISTS FOR ()-[r:NEXT_VERSION]-() ON (r.created_at)",
        "CREATE INDEX checkpoint_has_write_rel IF NOT EXISTS FOR ()-[r:HAS_WRITE]-() ON (r.created_at)",
        
        # Performance composite indexes for common queries
        "CREATE INDEX agent_status_last_active_composite IF NOT EXISTS FOR (a:Agent) ON (a.status, a.last_active_at DESC)",
        "CREATE INDEX agent_group_status_composite IF NOT EXISTS FOR (a:Agent) ON (a.status, a.group_names)",
        "CREATE INDEX chat_session_created_composite IF NOT EXISTS FOR (c:Chat) ON (c.session_id, c.created_at DESC)",
        "CREATE INDEX checkpoint_thread_created_composite IF NOT EXISTS FOR (c:Checkpoint) ON (c.thread_id, c.created_at DESC)",
        "CREATE INDEX integration_status_platform_composite IF NOT EXISTS FOR (i:Integration) ON (i.status, i.platform)",
    ]
    
    try:
        session = neo4j_manager.get_session()
        try:
            # Create constraints
            for query in constraints_queries:
                try:
                    await session.run(query)
                    logger.info(f"Successfully created constraint: {query[:50]}...")
                except Exception as e:
                    logger.warning(f"Constraint creation failed (may already exist): {e}")
            
            # Create indexes
            for query in indexes_queries:
                try:
                    await session.run(query)
                    logger.info(f"Successfully created index: {query[:50]}...")
                except Exception as e:
                    logger.warning(f"Index creation failed (may already exist): {e}")
            
            logger.info("Neo4j constraints and indexes initialized successfully")
        finally:
            await session.close()
            
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j constraints: {e}")
        raise