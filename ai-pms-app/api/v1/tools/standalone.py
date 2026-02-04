"""
Standalone Tools System Entry Point
Provides unified tools functionality without triggering full API imports
"""

from .base import UnifiedTool, ToolParameter, PropertyType
from .registry import UnifiedToolRegistry

# Create global registry for standalone use
unified_registry = UnifiedToolRegistry()

def initialize_tools_system():
    """Initialize the unified tools system without circular imports"""
    try:
        # Import and register all tool classes
        from .reservation_tool import ReservationTool, SearchRoomsTool, GetBookingDetailsTool
        from .apartment_tool import ApartmentTool, ApplyForLeaseTool, RequestMaintenanceTool, GetLeaseDetailsTool
        from .room_client_tools import RoomTool, ClientTool, NotificationTool
        
        # Register all tools
        ReservationTool()
        SearchRoomsTool()
        GetBookingDetailsTool()
        ApartmentTool()
        ApplyForLeaseTool()
        RequestMaintenanceTool()
        GetLeaseDetailsTool()
        RoomTool()
        ClientTool()
        NotificationTool()
        
        return True
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to initialize tools system: {e}")
        return False

def get_tools_registry():
    """Get the unified tools registry"""
    return unified_registry

def get_legacy_bridge_functions():
    """Get legacy compatibility functions"""
    try:
        from .legacy_bridge import hotel_and_apartment_tools_to_openai_functions, hotel_tools_to_openai_functions
        return hotel_and_apartment_tools_to_openai_functions, hotel_tools_to_openai_functions
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to load legacy bridge: {e}")
        return [], []

__all__ = [
    "UnifiedTool", 
    "ToolParameter", 
    "PropertyType", 
    "UnifiedToolRegistry",
    "unified_registry",
    "initialize_tools_system",
    "get_tools_registry",
    "get_legacy_bridge_functions"
]