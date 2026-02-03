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

class ExtendedStayConfig(BaseModel):
    """Configuration for extended stay rooms"""
    minimum_nights: int = Field(ge=1, default=14, description="Minimum nights for extended stay")
    maximum_nights: Optional[int] = Field(ge=30, default=None, description="Maximum nights allowed")
    includes_housekeeping: bool = Field(default=True, description="Housekeeping included")
    housekeeping_frequency: str = Field(default="weekly", description="Frequency: daily, weekly, biweekly")
    includes_utilities: bool = Field(default=True, description="Utilities included")
    kitchen_access: bool = Field(default=True, description="Kitchen/kitchenette access")
    wifi_included: bool = Field(default=True, description="WiFi included")
    work_space: bool = Field(default=True, description="Dedicated workspace")
    laundry_access: bool = Field(default=True, description="Laundry facilities access")
    parking_included: bool = Field(default=False, description="Parking included")

class RoomType(str, Enum):
    """Room types with extended stay options"""
    # Existing hotel types
    STANDARD = "standard"
    DELUXE = "deluxe"
    SUITE = "suite"
    EXECUTIVE = "executive"
    PRESIDENTIAL = "presidential"
    CONNECTING = "connecting"
    HANDICAPPED = "handicapped"
    
    # NEW: Extended stay types
    EXTENDED_STAY = "extended_stay"           # 14+ nights
    CORPORATE_SUITE = "corporate_suite"        # Business extended stays
    MONTHLY_STUDIO = "monthly_studio"         # Studio apartments
    SERVICED_APARTMENT = "serviced_apartment"  # Hybrid hotel/apartment
    ONE_BEDROOM_SUITE = "one_bedroom_suite"   # Extended stay 1BR
    TWO_BEDROOM_SUITE = "two_bedroom_suite"   # Extended stay 2BR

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
    
    # NEW: Extended stay support
    extended_stay_config: Optional[ExtendedStayConfig] = Field(default=None, description="Extended stay configuration")
    supports_extended_stay: bool = Field(default=False, description="Room supports extended stays")
    extended_stay_only: bool = Field(default=False, description="Room only for extended stays (≥14 nights)")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    notes: Optional[str] = None

__all__ = [
    'Room', 'RoomStatus', 'RoomType'
]