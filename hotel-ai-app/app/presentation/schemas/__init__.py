# app/presentation/schemas/__init__.py
"""
Pydantic schemas for API operations
"""

from .reservation import (
    ReservationCreate,
    ReservationUpdate,
    ReservationResponse,
    ReservationSearch,
    ReservationStatus,
    RoomType,
    CheckinRequest,
    CheckoutRequest
)

from .room import (
    RoomCreate,
    RoomUpdate,
    RoomResponse,
    RoomSearch,
    RoomAvailabilityRequest,
    RoomAvailabilityResponse,
    RoomStatus,
    RoomStatusUpdate
)

from .review import (
    ReviewCreate,
    ReviewUpdate,
    ReviewResponse,
    ReviewSearch,
    ReviewStats,
    ReviewRating,
    HotelResponse
)

__all__ = [
    # Reservation schemas
    "ReservationCreate",
    "ReservationUpdate", 
    "ReservationResponse",
    "ReservationSearch",
    "ReservationStatus",
    "RoomType",
    "CheckinRequest",
    "CheckoutRequest",
    
    # Room schemas
    "RoomCreate",
    "RoomUpdate",
    "RoomResponse",
    "RoomSearch",
    "RoomAvailabilityRequest",
    "RoomAvailabilityResponse",
    "RoomStatus",
    "RoomStatusUpdate",
    
    # Review schemas
    "ReviewCreate",
    "ReviewUpdate",
    "ReviewResponse",
    "ReviewSearch",
    "ReviewStats",
    "ReviewRating",
    "HotelResponse"
]