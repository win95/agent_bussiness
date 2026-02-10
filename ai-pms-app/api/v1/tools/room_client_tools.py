"""
Unified Room and Client Tools
Room management and client management tools using the new unified tools architecture
"""

import logging
from typing import Dict, Any
from .base import UnifiedTool, ToolParameter, PropertyType

logger = logging.getLogger(__name__)


class RoomTool(UnifiedTool):
    """Room management tool"""

    name = "get_room_details"
    description = "Get details about a specific room"
    property_types = [PropertyType.HOTEL, PropertyType.EXTENDED_STAY]
    category = "rooms"

    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter("room_id", "string", "Room ID or room number", required=True),
            ToolParameter(
                "room_type",
                "string",
                "Type of room",
                enum=["deluxe", "standard", "suite", "studio", "one_bedroom", "two_bedroom"],
            ),
        ]

    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute room details retrieval"""
        room_id = parameters.get("room_id")
        room_type = parameters.get("room_type", "standard")

        # Mock room details
        mock_room = {
            "room_id": room_id,
            "room_type": room_type,
            "capacity": 4 if room_type == "deluxe" else 2,
            "price_per_night": {
                "deluxe": 299.99,
                "standard": 199.99,
                "suite": 499.99,
                "studio": 149.99,
                "one_bedroom": 179.99,
                "two_bedroom": 249.99,
            }.get(room_type, 199.99),
            "amenities": {
                "deluxe": ["wifi", "breakfast", "spa", "minibar", "balcony"],
                "standard": ["wifi", "breakfast"],
                "suite": ["wifi", "breakfast", "spa", "minibar", "balcony", "lounge_access"],
                "studio": ["wifi", "kitchenette"],
                "one_bedroom": ["wifi", "kitchen", "living_area"],
                "two_bedroom": ["wifi", "kitchen", "living_area", "dining_area"],
            }.get(room_type, ["wifi", "breakfast"]),
            "available": True,
            "floor": "3",
            "view": "city" if room_type in ["deluxe", "suite"] else "courtyard",
            "bed_type": "king" if room_type in ["deluxe", "suite"] else "queen",
        }

        return {"success": True, "room": mock_room, "message": f"Retrieved details for room {room_id}"}


class ClientTool(UnifiedTool):
    """Client/Guest management tool"""

    name = "get_client_profile"
    description = "Get client/guest profile information"
    property_types = [
        PropertyType.HOTEL,
        PropertyType.APARTMENT,
        PropertyType.EXTENDED_STAY,
        PropertyType.MULTI_PROPERTY,
    ]
    category = "clients"

    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter("client_email", "string", "Client email address", required=True),
            ToolParameter("include_bookings", "boolean", "Include booking history"),
            ToolParameter("include_preferences", "boolean", "Include client preferences"),
        ]

    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute client profile retrieval"""
        email = parameters.get("client_email")
        include_bookings = parameters.get("include_bookings", True)
        include_preferences = parameters.get("include_preferences", True)

        # Mock client profile
        mock_client = {
            "client_id": (
                f"CLI-{email.split('@')[0].upper()}" if email and "@" in email else f"CLI-{str(email).upper()}"
            ),
            "email": email,
            "name": "John Doe",
            "phone": "+1-555-0123",
            "join_date": "2023-01-15",
            "status": "active",
            "loyalty_tier": "gold",
            "total_stays": 15,
            "total_spent": 4599.87,
        }

        # Add booking history if requested
        if include_bookings:
            mock_client["recent_bookings"] = [
                {
                    "booking_id": "RES-ABC123",
                    "checkin": "2024-11-15",
                    "checkout": "2024-11-18",
                    "room_type": "deluxe",
                    "status": "completed",
                },
                {
                    "booking_id": "RES-DEF456",
                    "checkin": "2024-10-01",
                    "checkout": "2024-10-03",
                    "room_type": "standard",
                    "status": "completed",
                },
            ]

        # Add preferences if requested
        if include_preferences:
            mock_client["preferences"] = {
                "room_type": "deluxe",
                "floor_preference": "higher floors",
                "bed_type": "king",
                "pillow_type": "firm",
                "newspaper": "wall_street_journal",
                "breakfast_time": "8:00 AM",
                "special_requests": ["quiet room", "away from elevator"],
            }

        return {"success": True, "client": mock_client, "message": f"Retrieved client profile for {email}"}


class NotificationTool(UnifiedTool):
    """Notification management tool"""

    name = "send_notification"
    description = "Send notification to guest or client"
    property_types = [
        PropertyType.HOTEL,
        PropertyType.APARTMENT,
        PropertyType.EXTENDED_STAY,
        PropertyType.MULTI_PROPERTY,
    ]
    category = "notifications"

    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter("recipient_email", "string", "Recipient email address", required=True),
            ToolParameter("message", "string", "Notification message", required=True),
            ToolParameter(
                "type",
                "string",
                "Notification type",
                enum=[
                    "booking_confirmation",
                    "checkin_reminder",
                    "checkout_reminder",
                    "promotion",
                    "maintenance",
                    "general",
                ],
                required=True,
            ),
            ToolParameter("channel", "string", "Delivery channel", enum=["email", "sms", "both"]),
        ]

    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute notification sending"""
        import uuid

        notification_id = f"NOT-{uuid.uuid4().hex[:8].upper()}"
        recipient_email = parameters.get("recipient_email")
        parameters.get("message")
        notification_type = parameters.get("type")
        channel = parameters.get("channel", "email")

        return {
            "success": True,
            "notification_id": notification_id,
            "recipient": recipient_email,
            "type": notification_type,
            "channel": channel,
            "sent_at": "2024-12-01T10:30:00Z",
            "status": "sent",
            "estimated_delivery": "immediate" if channel == "email" else "5-10 minutes",
            "message": f"Notification {notification_id} sent to {recipient_email}",
        }


# Auto-register tools
RoomTool()
ClientTool()
NotificationTool()
