"""
Unified Reservation Tool
Hotel reservation management using the new unified tools architecture
"""

import logging
from typing import Dict, Any
from .base import UnifiedTool, ToolParameter, PropertyType

logger = logging.getLogger(__name__)

class ReservationTool(UnifiedTool):
    """Hotel reservation management tool"""
    
    name = "create_reservation"
    description = "Create a new hotel reservation"
    property_types = [PropertyType.HOTEL, PropertyType.EXTENDED_STAY]
    category = "reservations"
    
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter("guest_name", "string", "Full name of guest", required=True),
            ToolParameter("guest_email", "string", "Email address of guest", required=True),
            ToolParameter("checkin_date", "string", "Check-in date (YYYY-MM-DD format)", required=True),
            ToolParameter("checkout_date", "string", "Check-out date (YYYY-MM-DD format)", required=True),
            ToolParameter("number_of_guests", "integer", "Number of guests", required=True),
            ToolParameter("room_type", "string", "Type of room (deluxe, standard, suite)", enum=["deluxe", "standard", "suite"]),
            ToolParameter("guest_phone", "string", "Phone number of guest"),
        ]
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute reservation creation using mock implementation"""
        # Mock implementation since business tools have been removed
        import uuid
        reservation_id = f"RES-{uuid.uuid4().hex[:8].upper()}"
        
        return {
            "success": True,
            "reservation_id": reservation_id,
            "confirmation": f"CONF-{uuid.uuid4().hex[:10].upper()}",
            "details": {
                "guest_name": parameters.get("guest_name"),
                "checkin_date": parameters.get("checkin_date"),
                "checkout_date": parameters.get("checkout_date"),
                "number_of_guests": parameters.get("number_of_guests"),
                "room_type": parameters.get("room_type", "standard"),
                "total_amount": 299.99,
                "status": "confirmed"
            },
            "message": f"Reservation {reservation_id} created for {parameters.get('guest_name')}",
            "note": "Using mock reservation service - production will use actual reservation system"
        }

class SearchRoomsTool(UnifiedTool):
    """Search for available rooms tool"""
    
    name = "search_rooms"
    description = "Search for available rooms"
    property_types = [PropertyType.HOTEL, PropertyType.EXTENDED_STAY]
    category = "reservations"
    
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter("checkin_date", "string", "Check-in date (YYYY-MM-DD format)", required=True),
            ToolParameter("checkout_date", "string", "Check-out date (YYYY-MM-DD format)", required=True),
            ToolParameter("number_of_guests", "integer", "Number of guests", required=True),
            ToolParameter("room_type", "string", "Preferred room type", enum=["deluxe", "standard", "suite"]),
        ]
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute room search"""
        # Mock implementation since business tools have been removed
        mock_rooms = [
            {
                "room_id": "DELUXE-001",
                "room_type": "deluxe",
                "price_per_night": 299.99,
                "capacity": 4,
                "amenities": ["wifi", "breakfast", "spa", "minibar"],
                "available": True
            },
            {
                "room_id": "STANDARD-001", 
                "room_type": "standard",
                "price_per_night": 199.99,
                "capacity": 2,
                "amenities": ["wifi", "breakfast"],
                "available": True
            }
        ]
        
        # Apply filters from parameters
        filtered_rooms = mock_rooms
        if parameters.get("room_type"):
            filtered_rooms = [room for room in filtered_rooms if room["room_type"] == parameters["room_type"]]
        
        return {
            "success": True,
            "rooms": filtered_rooms,
            "total_count": len(filtered_rooms),
            "search_params": parameters,
            "note": "Using mock room search - production will use actual room inventory"
        }

class GetBookingDetailsTool(UnifiedTool):
    """Get booking details tool"""
    
    name = "get_booking_details"
    description = "Get details of an existing booking"
    property_types = [PropertyType.HOTEL, PropertyType.EXTENDED_STAY]
    category = "reservations"
    
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter("booking_id", "string", "Booking ID or confirmation number", required=True),
            ToolParameter("guest_email", "string", "Email address associated with booking"),
        ]
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute booking details retrieval"""
        booking_id = parameters.get("booking_id")
        
        # Mock booking details for now
        mock_booking = {
            "booking_id": booking_id,
            "confirmation": f"CONF-{booking_id}",
            "guest_name": "John Doe",
            "guest_email": parameters.get("guest_email", "john@example.com"),
            "checkin_date": "2024-12-15",
            "checkout_date": "2024-12-18",
            "room_type": "deluxe",
            "number_of_guests": 2,
            "total_amount": 899.97,
            "status": "confirmed",
            "created_at": "2024-12-01T10:30:00Z"
        }
        
        return {
            "success": True,
            "booking": mock_booking,
            "message": f"Retrieved details for booking {booking_id}"
        }

# Auto-register tools
ReservationTool()
SearchRoomsTool()
GetBookingDetailsTool()