"""
Unified Tools System
Complete rewrite of hotel tools architecture with automatic OpenAI schema generation
"""

from .base import UnifiedTool, ToolParameter, PropertyType
from .registry import unified_registry
# Legacy bridge removed - v1 compatibility no longer needed
# from .legacy_bridge import hotel_and_apartment_tools_to_openai_functions, hotel_tools_to_openai_functions

# Import tools to register them

# Import API router separately to avoid circular import
from .api import tools_router

__all__ = [
    "UnifiedTool",
    "ToolParameter",
    "PropertyType",
    "unified_registry",
    "tools_router",
]
