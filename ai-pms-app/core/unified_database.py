# core/unified_database.py
"""
Unified Database Manager - Placeholder for gradual migration.
Consolidates multiple database access patterns into single interface.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from ..shared.base_manager import BaseManager

logger = logging.getLogger(__name__)


class UnifiedDatabaseManager(BaseManager):
    """
    Unified database manager consolidating Neo4j access patterns.
    Provides intelligent routing between OGM, direct Neo4j, and fallback modes.
    """
    
    def __init__(self):
        super().__init__()
        self.neo4j_available = False
        self.ogm_available = False
        self._neo4j_driver = None
        self._ogm_session = None
        
    async def initialize(self) -> bool:
        """Initialize with multiple backend support"""
        # Try OGM first
        try:
            from .neo4j_ogm import OGMGraphSession
            self._ogm_session = OGMGraphSession.get_instance()
            self.ogm_available = True
            self.logger.info("Database initialized with OGM backend")
            self._initialized = True
            self._available = True
            return True
        except ImportError:
            self.logger.warning("OGM not available")
            
        # Fall back to direct Neo4j
        try:
            from neo4j import AsyncGraphDatabase
            from .config import settings
            self._neo4j_driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
            )
            self.neo4j_available = True
            self.logger.info("Database initialized with direct Neo4j backend")
            self._initialized = True
            self._available = True
            return True
        except ImportError:
            self.logger.error("No database backend available")
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """Check database health and backend availability"""
        return {
            "ogm_available": self.ogm_available,
            "neo4j_available": self.neo4j_available,
            "initialized": self._initialized,
            "available": self._available,
            "active_backend": "ogm" if self.ogm_available else "direct" if self.neo4j_available else "none"
        }
    
    async def shutdown(self) -> None:
        """Gracefully shutdown database connections"""
        try:
            if self._ogm_session:
                await self._ogm_session.close()
            if self._neo4j_driver:
                await self._neo4j_driver.close()
        except Exception as e:
            self.logger.error(f"Error shutting down database: {e}")
        
        self._initialized = False
        self._available = False
        self.logger.info("Database manager shutdown")
    
    async def execute_query(self, query: str, parameters: Dict[str, Any] = None) -> Any:
        """Execute query using best available backend"""
        if self.ogm_available and self._ogm_session:
            try:
                return await self._ogm_session.query(query, parameters)
            except Exception as e:
                self.logger.warning(f"OGM query failed, trying direct Neo4j: {e}")
        
        if self.neo4j_available and self._neo4j_driver:
            try:
                async with self._neo4j_driver.session() as session:
                    result = await session.run(query, parameters)
                    return result.data()
            except Exception as e:
                self.logger.error(f"Neo4j query failed: {e}")
                raise
        
        raise RuntimeError("No database backend available for query execution")


# Global instance
unified_database_manager = UnifiedDatabaseManager()