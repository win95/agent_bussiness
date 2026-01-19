# app/presentation/schemas/room.py
"""
Pydantic schemas for room-related operations
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum


class RoomStatus(str, Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    CLEANING = "cleaning"
    MAINTENANCE = "maintenance"
    OUT_OF_ORDER = "out_of_order"


class RoomType(str, Enum):
    SINGLE = "single"
    DOUBLE = "double"
    SUITE = "suite"
    DELUXE = "deluxe"
    PRESIDENTIAL = "presidential"


class BaseRoom(BaseModel):
    room_number: str = Field(..., min_length=1, max_length=10)
    room_type: RoomType
    floor: int = Field(..., ge=1, le=50)
    capacity: int = Field(..., ge=1, le=10)
    price_per_night: float = Field(..., ge=0)
    status: RoomStatus = RoomStatus.AVAILABLE
    amenities: Optional[List[str]] = Field(default_factory=list)
    description: Optional[str] = Field(None, max_length=1000)


class RoomCreate(BaseRoom):
    pass


class RoomUpdate(BaseModel):
    room_number: Optional[str] = Field(None, min_length=1, max_length=10)
    room_type: Optional[RoomType] = None
    floor: Optional[int] = Field(None, ge=1, le=50)
    capacity: Optional[int] = Field(None, ge=1, le=10)
    price_per_night: Optional[float] = Field(None, ge=0)
    status: Optional[RoomStatus] = None
    amenities: Optional[List[str]] = None
    description: Optional[str] = Field(None, max_length=1000)


class RoomResponse(BaseRoom):
    id: str
    created_at: datetime
    updated_at: datetime
    last_maintenance: Optional[datetime] = None
    current_reservation_id: Optional[str] = None

    class Config:
        from_attributes = True


class RoomSearch(BaseModel):
    room_type: Optional[RoomType] = None
    status: Optional[RoomStatus] = None
    floor: Optional[int] = Field(None, ge=1, le=50)
    capacity_min: Optional[int] = Field(None, ge=1)
    capacity_max: Optional[int] = Field(None, ge=1)
    price_min: Optional[float] = Field(None, ge=0)
    price_max: Optional[float] = Field(None, ge=0)
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)


class RoomAvailabilityRequest(BaseModel):
    checkin_date: date
    checkout_date: date
    room_type: Optional[RoomType] = None
    capacity: Optional[int] = Field(None, ge=1)
    limit: int = Field(50, ge=1, le=100)

    @validator('checkout_date')
    def checkout_after_checkin(cls, v, values):
        if 'checkin_date' in values and v <= values['checkin_date']:
            raise ValueError('Checkout date must be after checkin date')
        return v


class RoomAvailabilityResponse(BaseModel):
    room: RoomResponse
    available: bool
    blocked_reasons: Optional[List[str]] = None


class RoomStatusUpdate(BaseModel):
    status: RoomStatus
    notes: Optional[str] = Field(None, max_length=500)