"""
Graphiti Knowledge Graph Module
Hotel AI knowledge graph integration with Neo4j and Redis
"""

from .graphiti_client import GraphitiClient, GraphitiConfig
from .graphiti_manager import GraphitiManager, HotelSearchConfigs
from .graphiti_cache import GraphitiCacheManager
from .graphiti_admin import GraphitiAdminManager

__all__ = [
    "GraphitiClient",
    "GraphitiConfig",
    "GraphitiManager",
    "HotelSearchConfigs",
    "GraphitiCacheManager",
    "GraphitiAdminManager",
]

__version__ = "1.0.0"
__description__ = "Graphiti Knowledge Graph Integration for Hotel AI"
