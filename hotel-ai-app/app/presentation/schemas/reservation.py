# app/presentation/schemas/reservation.py
"""
Pydantic schemas for reservation-related operations
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum


class ReservationStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"


class RoomType(str, Enum):
    SINGLE = "single"
    DOUBLE = "double"
    SUITE = "suite"
    DELUXE = "deluxe"
    PRESIDENTIAL = "presidential"


class BaseReservation(BaseModel):
    guest_name: str = Field(..., min_length=1, max_length=100)
    guest_email: str = Field(..., regex=r'^[^@]+@[^@]+\.[^@]+$')
    guest_phone: Optional[str] = Field(None, regex=r'^\+?[\d\s\-\(\)]+$')
    room_type: RoomType
    checkin_date: date
    checkout_date: date
    number_of_guests: int = Field(..., ge=1, le=10)
    total_amount: Optional[float] = Field(None, ge=0)
    special_requests: Optional[str] = Field(None, max_length=500)

    @validator('checkout_date')
    def checkout_after_checkin(cls, v, values):
        if 'checkin_date' in values and v <= values['checkin_date']:
            raise ValueError('Checkout date must be after checkin date')
        return v

    @validator('checkin_date')
    def checkin_not_past(cls, v):
        if v < date.today():
            raise ValueError('Checkin date cannot be in the past')
        return v


class ReservationCreate(BaseReservation):
    pass


class ReservationUpdate(BaseModel):
    guest_name: Optional[str] = Field(None, min_length=1, max_length=100)
    guest_email: Optional[str] = Field(None, regex=r'^[^@]+@[^@]+\.[^@]+$')
    guest_phone: Optional[str] = Field(None, regex=r'^\+?[\d\s\-\(\)]+$')
    room_type: Optional[RoomType] = None
    checkin_date: Optional[date] = None
    checkout_date: Optional[date] = None
    number_of_guests: Optional[int] = Field(None, ge=1, le=10)
    status: Optional[ReservationStatus] = None
    special_requests: Optional[str] = Field(None, max_length=500)


class ReservationResponse(BaseReservation):
    id: str
    status: ReservationStatus
    room_number: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    checked_in_at: Optional[datetime] = None
    checked_out_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReservationSearch(BaseModel):
    status: Optional[ReservationStatus] = None
    room_type: Optional[RoomType] = None
    guest_name: Optional[str] = None
    guest_email: Optional[str] = None
    checkin_date_from: Optional[date] = None
    checkin_date_to: Optional[date] = None
    checkout_date_from: Optional[date] = None
    checkout_date_to: Optional[date] = None
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)


class CheckinRequest(BaseModel):
    room_number: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=500)


class CheckoutRequest(BaseModel):
    notes: Optional[str] = Field(None, max_length=500)
    final_amount: Optional[float] = Field(None, ge=0)