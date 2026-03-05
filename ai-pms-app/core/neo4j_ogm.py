"""
Neo4j OGM Manager - Compatibility Wrapper
DEPRECATED: This module is now a compatibility wrapper around FalkorDB.
Please use core.falkordb_ogm for new code.
"""

# Re-export from FalkorDB manager for backward compatibility
from core.falkordb_ogm import (
    FalkorDBManager,
    FalkorDBSession,
    falkordb_manager,
    neo4j_ogm_manager,
    startup_falkordb,
    shutdown_falkordb,
    get_database_config,
    validate_setup,
)

__all__ = [
    "FalkorDBManager",
    "FalkorDBSession",
    "falkordb_manager",
    "neo4j_ogm_manager",
    "startup_falkordb",
    "shutdown_falkordb",
    "get_database_config",
    "validate_setup",
]
