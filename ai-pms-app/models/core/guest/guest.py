"""
Guest domain models
Central location for all guest-related models
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

class GuestStatus(str, Enum):
    """Guest status"""
    RESERVED = "reserved"
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"

class GuestType(str, Enum):
    """Guest type categories"""
    BUSINESS = "business"
    LEISURE = "leisure"
    FAMILY = "family"
    GROUP = "group"
    VIP = "vip"
    LONG_STAY = "long_stay"

class Guest(BaseModel):
    """Main guest model"""
    guest_id: str = Field(..., description="Unique guest identifier")
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = Field(None, pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    phone: Optional[str] = Field(None, min_length=10, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    
    # Guest classification
    guest_type: GuestType
    status: GuestStatus = GuestStatus.RESERVED
    membership_number: Optional[str] = None
    loyalty_program: Optional[str] = None
    
    # Preferences
    preferred_room_type: Optional[str] = None
    preferred_floor: Optional[str] = None
    smoking_preference: Optional[str] = None
    special_requests: List[str] = Field(default_factory=list)
    dietary_restrictions: List[str] = Field(default_factory=list)
    accessibility_needs: List[str] = Field(default_factory=list)
    
    # Stay information
    total_stays: int = Field(default=0, ge=0)
    total_nights: int = Field(default=0, ge=0)
    average_rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    notes: Optional[str] = None
    
    @property
    def full_name(self) -> str:
        """Get guest full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def is_returning_guest(self) -> bool:
        """Check if guest has stayed before"""
        return self.total_stays > 1

__all__ = [
    'Guest', 'GuestStatus', 'GuestType'
]