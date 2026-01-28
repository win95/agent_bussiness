"""
Graphiti Knowledge Graph Configuration Models
Consolidated from multiple locations:
- knowledge_graph/graphiti_client.py
- knowledge_graph/graphiti_manager.py
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

class GraphitiConfig(BaseModel):
    """Configuration for Graphiti client"""
    neo4j_uri: str = "neo4j://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = "password"
    redis_url: str = "redis://localhost:6379"
    database: str = "neo4j"
    max_connections: int = Field(default=10, ge=1, le=100)
    timeout_seconds: int = Field(default=30, ge=5, le=300)

class GuestSearchConfig(BaseModel):
    """Guest search configuration"""
    search_fields: List[str] = Field(default_factory=lambda: ["name", "email", "phone"])
    fuzzy_threshold: float = Field(default=0.8, ge=0.1, le=1.0)
    max_results: int = Field(default=20, ge=1, le=100)

class BookingSearchConfig(BaseModel):
    """Booking search configuration"""
    date_range_days: int = Field(default=365, ge=1, le=3650)
    status_filter: List[str] = Field(default_factory=lambda: ["confirmed", "checked_in"])
    include_cancelled: bool = False

class RoomSearchConfig(BaseModel):
    """Room search configuration"""
    available_only: bool = True
    floor_filter: Optional[List[int]] = None
    room_type_filter: Optional[List[str]] = None

class HotelSearchConfigs(BaseModel):
    """Hotel search configurations"""
    guest: GuestSearchConfig = Field(default_factory=GuestSearchConfig)
    booking: BookingSearchConfig = Field(default_factory=BookingSearchConfig)
    room: RoomSearchConfig = Field(default_factory=RoomSearchConfig)

class IndexConfig(BaseModel):
    """Configuration for knowledge graph indexing"""
    batch_size: int = Field(default=100, ge=1, le=1000)
    max_concurrent_indexing: int = Field(default=3, ge=1, le=10)
    retry_attempts: int = Field(default=3, ge=0, le=10)
    index_interval_hours: int = Field(default=6, ge=1, le=168)

__all__ = [
    'GraphitiConfig', 'HotelSearchConfigs',
    'GuestSearchConfig', 'BookingSearchConfig', 'RoomSearchConfig',
    'IndexConfig'
]