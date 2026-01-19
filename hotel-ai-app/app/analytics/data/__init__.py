"""
Multi-Source Data Module
Unified data ingestion from multiple sources for analytics
"""

from .base_source import (
    BaseDataSource, DataSourceType, DataPriority, DataFreshness,
    DataRecord, DataQuality, data_source_registry,
    GuestSchema, BookingSchema, OperationalSchema,
    register_data_source
)

from .sources.knowledge_graph_source import KnowledgeGraphSource
from .sources.external_api_source import ExternalAPISource
from .unified_manager import UnifiedDataManager

__all__ = [
    # Base infrastructure
    "BaseDataSource",
    "DataSourceType", 
    "DataPriority",
    "DataFreshness",
    "DataRecord",
    "DataQuality",
    "data_source_registry",
    "GuestSchema",
    "BookingSchema", 
    "OperationalSchema",
    "register_data_source",
    
    # Data source implementations
    "KnowledgeGraphSource",
    "ExternalAPISource",
    
    # Unified management
    "UnifiedDataManager"
]

__version__ = "2.0.0"
__description__ = "Multi-Source Data Architecture for Hotel Analytics"