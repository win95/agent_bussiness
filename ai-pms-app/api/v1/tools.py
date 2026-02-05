"""
OpenAI v1 Tools Endpoint
Exposes hotel business tools as OpenAI-compatible function calling tools
"""

import logging
from typing import Dict, Any, List

from fastapi import APIRouter, HTTPException
from models.api.openai_v1 import ErrorResponse
from tools.tool_registry import tool_registry
from core.config import settings

logger = logging.getLogger(__name__)

# Create router
tools_router = APIRouter(tags=["OpenAI v1 Tools"])


@tools_router.get("/tools")
async def get_available_tools():
    """
    Get available tools in OpenAI function calling format.
    Returns hotel business tools as OpenAI functions.
    """
    try:
        # Get tools from registry and convert to OpenAI format
        tools_from_registry = tool_registry.get_all_tools()
        openai_tools = []
        
        for tool_name, tool_instance in tools_from_registry.items():
            try:
                # Get OpenAI schema if available
                if hasattr(tool_instance, 'get_openai_schema'):
                    schema = tool_instance.get_openai_schema()
                    openai_tools.append(schema)
                else:
                    # Create basic schema from tool info
                    basic_schema = create_basic_tool_schema(tool_name, tool_instance)
                    openai_tools.append(basic_schema)
                    
            except Exception as e:
                logger.warning(f"Failed to create schema for tool {tool_name}: {e}")
                continue
        
        return {
            "object": "list",
            "data": openai_tools,
            "model": "pms-agent",
            "description": "Hotel AI business tools for reservations, room management, and guest services",
            "total_count": len(openai_tools)
        }
        
    except Exception as e:
        logger.error(f"Error getting tools: {e}")
        return {
            "object": "list", 
            "data": [],
            "model": "pms-agent",
            "description": "Tools temporarily unavailable",
            "error": str(e),
            "total_count": 0
        }


@tools_router.get("/tools/{tool_name}")
async def get_tool_details(tool_name: str):
    """
    Get detailed information about a specific tool.
    Returns tool schema and metadata.
    """
    try:
        tools_from_registry = tool_registry.get_all_tools()
        
        if tool_name not in tools_from_registry:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "message": f"Tool '{tool_name}' not found",
                        "type": "tool_not_found",
                        "param": "tool_name"
                    }
                }
            )
        
        tool_instance = tools_from_registry[tool_name]
        
        # Get detailed schema
        if hasattr(tool_instance, 'get_openai_schema'):
            schema = tool_instance.get_openai_schema()
        else:
            schema = create_basic_tool_schema(tool_name, tool_instance)
        
        # Add additional metadata
        schema["metadata"] = {
            "tool_name": tool_name,
            "description": getattr(tool_instance, 'description', 'No description available'),
            "category": getattr(tool_instance, 'category', 'general'),
            "parameters_count": len(schema.get("function", {}).get("parameters", {}).get("properties", {})),
            "required_parameters": len(schema.get("function", {}).get("parameters", {}).get("required", []))
        }
        
        return schema
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tool details for {tool_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": f"Failed to get tool details: {str(e)}",
                    "type": "internal_server_error"
                }
            }
        )


@tools_router.post("/tools/{tool_name}/validate")
async def validate_tool_parameters(tool_name: str, parameters: Dict[str, Any]):
    """
    Validate parameters for a specific tool.
    Useful for frontend validation before making tool calls.
    """
    try:
        tools_from_registry = tool_registry.get_all_tools()
        
        if tool_name not in tools_from_registry:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "message": f"Tool '{tool_name}' not found",
                        "type": "tool_not_found",
                        "param": "tool_name"
                    }
                }
            )
        
        tool_instance = tools_from_registry[tool_name]
        
        # Validate parameters if tool has validation method
        if hasattr(tool_instance, 'validate_parameters'):
            is_valid, errors = tool_instance.validate_parameters(parameters)
            
            return {
                "tool_name": tool_name,
                "parameters": parameters,
                "is_valid": is_valid,
                "validation_errors": errors,
                "timestamp": settings.get_current_timestamp()
            }
        else:
            # Basic validation
            return {
                "tool_name": tool_name,
                "parameters": parameters,
                "is_valid": True,
                "validation_errors": [],
                "validation_method": "basic",
                "timestamp": settings.get_current_timestamp()
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating tool {tool_name}: {e}")
        return {
            "tool_name": tool_name,
            "parameters": parameters,
            "is_valid": False,
            "validation_errors": [f"Validation error: {str(e)}"],
            "timestamp": settings.get_current_timestamp()
        }


def create_basic_tool_schema(tool_name: str, tool_instance) -> Dict[str, Any]:
    """Create basic OpenAI tool schema from tool instance"""
    
    # Get basic tool information
    description = getattr(tool_instance, 'description', f'Hotel AI tool: {tool_name}')
    
    # Get parameters if available
    parameters = {}
    if hasattr(tool_instance, 'get_parameters'):
        parameters = tool_instance.get_parameters()
    elif hasattr(tool_instance, 'parameter_schema'):
        parameters = tool_instance.parameter_schema
    else:
        # Create empty parameters schema
        parameters = {
            "type": "object",
            "properties": {},
            "required": []
        }
    
    return {
        "type": "function",
        "function": {
            "name": tool_name,
            "description": description,
            "parameters": parameters
        }
    }


@tools_router.get("/tools/categories")
async def get_tool_categories():
    """
    Get available tool categories and the tools in each category.
    Useful for organizing tools in frontend interfaces.
    """
    try:
        tools_from_registry = tool_registry.get_all_tools()
        categories = {}
        
        for tool_name, tool_instance in tools_from_registry.items():
            category = getattr(tool_instance, 'category', 'general')
            
            if category not in categories:
                categories[category] = {
                    "name": category,
                    "description": f"Hotel AI {category} tools",
                    "tools": [],
                    "count": 0
                }
            
            categories[category]["tools"].append({
                "name": tool_name,
                "description": getattr(tool_instance, 'description', 'No description available')
            })
            categories[category]["count"] += 1
        
        return {
            "object": "list",
            "data": list(categories.values()),
            "total_categories": len(categories),
            "total_tools": sum(cat["count"] for cat in categories.values())
        }
        
    except Exception as e:
        logger.error(f"Error getting tool categories: {e}")
        return {
            "object": "list",
            "data": [],
            "total_categories": 0,
            "total_tools": 0,
            "error": str(e)
        }