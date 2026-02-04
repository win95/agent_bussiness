"""
Unified Tools System
Complete rewrite of hotel tools architecture with automatic OpenAI schema generation
"""

from .base import UnifiedTool, ToolParameter, PropertyType
from .registry import unified_registry
from .legacy_bridge import hotel_and_apartment_tools_to_openai_functions, hotel_tools_to_openai_functions

# Import tools to register them
from . import reservation_tool
from . import apartment_tool  
from . import room_client_tools

# Import API router separately to avoid circular import
from .api import tools_router

__all__ = [
    "UnifiedTool", 
    "ToolParameter", 
    "PropertyType", 
    "unified_registry", 
    "hotel_and_apartment_tools_to_openai_functions",
    "hotel_tools_to_openai_functions",
    "tools_router"
]