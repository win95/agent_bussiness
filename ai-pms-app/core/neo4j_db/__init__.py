"""
neo4j_db package - DEPRECATED
Import from core.falkordb_ogm instead
"""

from core.falkordb_ogm import falkordb_manager

# Backward compatibility
neo4j_manager = falkordb_manager

__all__ = ["neo4j_manager", "falkordb_manager"]
