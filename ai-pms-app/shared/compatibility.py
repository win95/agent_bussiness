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


# Simplified compatibility layer - use shared managers directly
try:
    from .graphiti_manager import graphiti_manager as shared_graphiti
    GraphitiManager = shared_graphiti
    logger.info("Using shared graphiti manager")
except ImportError:
    GraphitiManager = None
    logger.warning("No graphiti manager available")

# Agent managers - use unified manager if available
try:
    from ..agents.unified_agent_manager import unified_agent_manager
    AgentManager = unified_agent_manager
    logger.info("Using unified agent manager")
except ImportError:
    try:
        pass  # Legacy agent manager was removed in Phase 2
    except ImportError:
        AgentManager = None
        logger.info("No agent manager available")

# Database managers - prefer OGM version
try:
    from ..core.neo4j_ogm import neo4j_ogm_manager
    DatabaseManager = neo4j_ogm_manager
    logger.info("Using Neo4j OGM manager")
except ImportError:
    try:
        from ..core.neo4j_db import neo4j_manager as legacy_database
        DatabaseManager = legacy_database
        logger.info("Using legacy database manager")
    except ImportError:
        DatabaseManager = None
        logger.error("No database manager available")

# Cache managers - use unified cache if available
try:
    pass  # Unified cache not implemented yet
except ImportError:
    try:
        from ..core.redis_manager import redis_manager as legacy_cache
        CacheManager = legacy_cache
        logger.info("Using legacy Redis manager")
    except ImportError:
        CacheManager = None
        logger.error("No cache manager available")


def get_migration_status() -> dict:
    """Get current migration status based on feature flags"""
    return {
        "unified_agents": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_AGENTS),
        "unified_graphiti": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_GRAPHITI),
        "unified_database": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_DATABASE),
        "unified_cache": FeatureFlags.is_enabled(FeatureFlags.USE_UNIFIED_CACHE),
        "legacy_mode": FeatureFlags.is_enabled(FeatureFlags.LEGACY_MODE),
    }


def log_migration_status():
    """Log current migration configuration"""
    status = get_migration_status()
    logger.info(f"Migration status: {status}")

    for feature, enabled in status.items():
        status_text = "ENABLED" if enabled else "DISABLED"
        logger.info(f"  {feature}: {status_text}")


def get_agent_manager():
    """Get appropriate agent manager at runtime"""
    return AgentManager

def get_graphiti_manager():
    """Get appropriate graphiti manager at runtime"""
    return GraphitiManager

def get_database_manager():
    """Get appropriate database manager at runtime"""
    return DatabaseManager

def get_cache_manager():
    """Get appropriate cache manager at runtime"""
    return CacheManager
