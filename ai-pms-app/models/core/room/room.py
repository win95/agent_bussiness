"""
Room domain models
Central location for all room-related models
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field

class RoomStatus(str, Enum):
    """Room status"""
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    MAINTENANCE = "maintenance"
    OUT_OF_ORDER = "out_of_order"
    CLEANING = "cleaning"
    RESERVED = "reserved"
    INSPECTION = "inspection"

class RoomType(str, Enum):
    """Room types"""
    STANDARD = "standard"
    DELUXE = "deluxe"
    SUITE = "suite"
    EXECUTIVE = "executive"
    PRESIDENTIAL = "presidential"
    CONNECTING = "connecting"
    HANDICAPPED = "handicapped"

class Room(BaseModel):
    """Main room model"""
    room_number: str = Field(..., description="Unique room identifier")
    floor_number: int = Field(ge=1, le=50)
    room_type: RoomType
    status: RoomStatus = RoomStatus.AVAILABLE
    
    # Capacity
    max_occupancy: int = Field(ge=1, le=10)
    max_adults: int = Field(ge=1, le=8)
    max_children: int = Field(ge=0, le=6)
    
    # Features
    bed_configuration: str  # e.g., "King Bed", "2 Queen Beds"
    view_type: Optional[str] = None  # e.g., "Ocean View", "City View"
    amenities: List[str] = Field(default_factory=list)
    smoking_allowed: bool = False
    pet_friendly: bool = False
    connecting_rooms: List[str] = Field(default_factory=list)
    
    # Pricing
    base_rate: float = Field(ge=0)
    currency: str = "USD"
    
    # Maintenance
    last_cleaned: Optional[datetime] = None
    last_inspected: Optional[datetime] = None
    maintenance_notes: Optional[str] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    notes: Optional[str] = None

__all__ = [
    'Room', 'RoomStatus', 'RoomType'
]