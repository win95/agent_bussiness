# shared/compatibility.py
"""
Compatibility layer for gradual migration of service managers.
Provides feature flags and backward compatibility during transition.
"""

import os
from typing import TYPE_CHECKING
import logging

logger = logging.getLogger(__name__)


class FeatureFlags:
    """Feature flags for controlling migration and feature availability"""
    USE_UNIFIED_AGENTS = "USE_UNIFIED_AGENTS"
    USE_UNIFIED_GRAPHITI = "USE_UNIFIED_GRAPHITI"
    USE_UNIFIED_DATABASE = "USE_UNIFIED_DATABASE"
    USE_UNIFIED_CACHE = "USE_UNIFIED_CACHE"
    LEGACY_MODE = "LEGACY_MODE"
    
    @staticmethod
    def is_enabled(flag_name: str) -> bool:
        """Check if a feature flag is enabled"""
        return os.getenv(flag_name, "false").lower() in ["true", "1", "yes"]
    
    @staticmethod
    def get_flag_value(flag_name: str) -> str:
        """Get the value of a feature flag"""
        return os.getenv(flag_name, "false").lower()


if TYPE_CHECKING:
    # Import unified managers when type checking
    from .base_manager import BaseManager
    from .fallback_manager import unified_fallback_manager
    
    try:
        from .unified_graphiti_manager import unified_graphiti_manager as unified_graphiti
    except ImportError:
        unified_graphiti = None
    
    # Compatibility exports
    AgentManager = None
    DatabaseManager = None
    CacheManager = None
    unified_graphiti_manager = unified_graphiti
    
    # Set up compatibility based on feature flags
    if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_AGENTS):
        try:
            from .unified_agent_manager import unified_agent_manager
            AgentManager = unified_agent_manager
            logger.info("Using unified agent manager")
        except ImportError as e:
            logger.warning(f"Unified agent manager not available: {e}")
            # Fall back to legacy agent manager
            try:
                from ..agents.agent_manager import agent_manager as legacy_agent_manager
                AgentManager = legacy_agent_manager
                logger.info("Using legacy agent manager as fallback")
            except ImportError:
                logger.error("No agent manager available")
                AgentManager = None
    
    if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_GRAPHITI):
        if unified_graphiti:
            GraphitiManager = unified_graphiti
            logger.info("Using unified graphiti manager")
        else:
            try:
                from ..core.graphiti_manager import graphiti_manager as legacy_graphiti
                GraphitiManager = legacy_graphiti
                logger.info("Using legacy graphiti manager")
            except ImportError:
                GraphitiManager = None
                logger.warning("No graphiti manager available, using fallback")
    
    if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_DATABASE):
        try:
            from .unified_database import unified_database_manager
            DatabaseManager = unified_database_manager
            logger.info("Using unified database manager")
        except ImportError:
            try:
                from ..core.neo4j_db import neo4j_manager as legacy_database
                DatabaseManager = legacy_database
                logger.info("Using legacy database manager")
            except ImportError:
                logger.error("No database manager available")
                DatabaseManager = None
    
    if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_CACHE):
        try:
            from .unified_cache import unified_cache_manager
            CacheManager = unified_cache_manager
            logger.info("Using unified cache manager")
        except ImportError:
            try:
                from ..core.redis_manager import redis_manager as legacy_cache
                CacheManager = legacy_cache
                logger.info("Using legacy cache manager")
            except ImportError:
                logger.error("No cache manager available")
                CacheManager = None
    else:
        # Runtime imports when flags not set
        AgentManager = None
        DatabaseManager = None
        CacheManager = None
        unified_graphiti_manager = None
    
    def get_agent_manager():
        """Get appropriate agent manager at runtime"""
        if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_AGENTS) and AgentManager:
            return AgentManager
        
        # Fallback to legacy if unified not available
        try:
            from ..agents.agent_manager import agent_manager
            return agent_manager
        except ImportError:
            logger.error("No agent manager available")
            return None
    
    def get_graphiti_manager():
        """Get appropriate graphiti manager at runtime"""
        if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_GRAPHITI) and unified_graphiti_manager:
            return unified_graphiti_manager
        
        # Fallback to legacy if unified not available
        try:
            from ..core.graphiti_manager import graphiti_manager
            return graphiti_manager
        except ImportError:
            logger.error("No graphiti manager available")
            return None
    
    def get_database_manager():
        """Get appropriate database manager at runtime"""
        if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_DATABASE) and DatabaseManager:
            return DatabaseManager
        
        # Fallback to legacy if unified not available
        try:
            from ..core.neo4j_db import neo4j_manager
            return neo4j_manager
        except ImportError:
            logger.error("No database manager available")
            return None
    
    def get_cache_manager():
        """Get appropriate cache manager at runtime"""
        if FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_CACHE) and CacheManager:
            return CacheManager
        
        # Fallback to legacy if unified not available
        try:
            from ..core.redis_manager import redis_manager
            return redis_manager
        except ImportError:
            logger.error("No cache manager available")
            return None


def get_migration_status() -> dict:
    """Get current migration status based on feature flags"""
    return {
        "unified_agents": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_AGENTS),
        "unified_graphiti": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_GRAPHITI),
        "unified_database": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_DATABASE),
        "unified_cache": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_CACHE),
        "legacy_mode": FeatureFlags.is_enabled(FeatureFlags.LEGACY_MODE)
    }


def log_migration_status():
    """Log current migration configuration"""
    status = get_migration_status()
    logger.info(f"Migration status: {status}")
    
    for feature, enabled in status.items():
        status_text = "ENABLED" if enabled else "DISABLED"
        logger.info(f"  {feature}: {status_text}")