"""
Bridge function for backward compatibility
Replaces hotel_and_apartment_tools_to_openai_functions from dynamic_original.py
"""

from .registry import unified_registry

def hotel_and_apartment_tools_to_openai_functions():
    """
    Legacy compatibility function that returns all tools as OpenAI function definitions.
    Replaces the manual function from dynamic_original.py with the unified registry.
    
    Returns:
        List of OpenAI function definitions for hotel and apartment tools
    """
    return unified_registry.get_all_openai_schemas()

def hotel_tools_to_openai_functions():
    """
    Legacy compatibility function that returns hotel-only tools.
    Filters unified registry to only include hotel tools.
    
    Returns:
        List of OpenAI function definitions for hotel tools
    """
    from .base import PropertyType
    return unified_registry.get_all_openai_schemas(property_type=PropertyType.HOTEL)