"""
Unified Tools API
API endpoints for tool discovery, validation, and execution
"""

import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any, List
from .base import PropertyType
from .registry import unified_registry

logger = logging.getLogger(__name__)

tools_router = APIRouter(tags=["Unified Tools API"])

@tools_router.get("/tools")
async def get_available_tools(
    property_type: Optional[str] = Query(None, description="Filter by property type"),
    category: Optional[str] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search tools by name or description")
):
    """Get available tools with optional filtering and search"""
    try:
        # Parse property type if provided
        prop_type = None
        if property_type:
            try:
                prop_type = PropertyType(property_type)
            except ValueError:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Invalid property type: {property_type}. Valid types: {[pt.value for pt in PropertyType]}"
                )
        
        # Get tools
        if search:
            tools = unified_registry.search_tools(search)
        elif prop_type:
            tools = unified_registry.get_tools_by_property_type(prop_type)
        elif category:
            tools = unified_registry.get_tools_by_category(category)
        else:
            tools = unified_registry.get_all_tools()
        
        # Generate schemas
        schemas = [tool.get_openai_schema() for tool in tools.values()]
        
        return {
            "object": "list",
            "data": schemas,
            "filters": {
                "property_type": property_type,
                "category": category,
                "search": search
            },
            "total_count": len(schemas),
            "model": "pms-agent-unified",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@tools_router.get("/tools/{tool_name}")
async def get_tool_details(tool_name: str):
    """Get detailed information about a specific tool"""
    try:
        tool = unified_registry.get_tool(tool_name)
        if not tool:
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
        
        # Get detailed schema
        schema = tool.get_openai_schema()
        
        # Add additional metadata
        schema["metadata"] = {
            "name": tool.name,
            "description": tool.description,
            "category": tool.category,
            "property_types": [pt.value for pt in tool.property_types],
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

@tools_router.post("/tools/{tool_name}/execute")
async def execute_tool(tool_name: str, parameters: Dict[str, Any]):
    """Execute a specific tool"""
    try:
        tool = unified_registry.get_tool(tool_name)
        if not tool:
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
        
        # Validate parameters
        is_valid, errors = tool.validate_parameters(parameters)
        if not is_valid:
            raise HTTPException(
                status_code=400, 
                detail={
                    "error": "Validation failed",
                    "details": errors,
                    "tool_name": tool_name
                }
            )
        
        # Execute tool
        result = await tool.execute(parameters)
        
        return {
            "tool_name": tool_name,
            "parameters": parameters,
            "result": result,
            "success": result.get("success", True),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing tool {tool_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": f"Failed to execute tool: {str(e)}",
                    "type": "execution_error",
                    "tool_name": tool_name
                }
            }
        )

@tools_router.post("/tools/{tool_name}/validate")
async def validate_tool_parameters(tool_name: str, parameters: Dict[str, Any]):
    """Validate parameters for a specific tool without executing"""
    try:
        tool = unified_registry.get_tool(tool_name)
        if not tool:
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
        
        # Validate parameters
        is_valid, errors = tool.validate_parameters(parameters)
        
        return {
            "tool_name": tool_name,
            "parameters": parameters,
            "is_valid": is_valid,
            "validation_errors": errors,
            "timestamp": datetime.utcnow().isoformat()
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
            "timestamp": datetime.utcnow().isoformat()
        }

@tools_router.get("/tools/categories")
async def get_tool_categories():
    """Get all tool categories with tool counts"""
    try:
        categories = unified_registry.get_categories()
        return {
            "object": "list",
            "data": list(categories.values()),
            "total_categories": len(categories),
            "total_tools": sum(cat["count"] for cat in categories.values()),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@tools_router.get("/tools/property-types")
async def get_property_types():
    """Get all property types with tool counts"""
    try:
        property_types = unified_registry.get_property_types()
        return {
            "object": "list",
            "data": property_types,
            "total_property_types": len(property_types),
            "total_tools": sum(pt["count"] for pt in property_types),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting property types: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@tools_router.get("/tools/stats")
async def get_registry_stats():
    """Get registry statistics and health information"""
    try:
        stats = unified_registry.get_stats()
        validation_errors = unified_registry.validate_registry()
        
        return {
            "registry": stats,
            "validation": {
                "is_valid": len(validation_errors) == 0,
                "errors": validation_errors
            },
            "health": "healthy" if len(validation_errors) == 0 else "degraded",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting registry stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@tools_router.post("/tools/refresh")
async def refresh_registry():
    """Force refresh of the registry (useful for development)"""
    try:
        # Register any delayed tools
        unified_registry.register_delayed_tools()
        
        stats = unified_registry.get_stats()
        validation_errors = unified_registry.validate_registry()
        
        return {
            "message": "Registry refreshed successfully",
            "registry": stats,
            "validation": {
                "is_valid": len(validation_errors) == 0,
                "errors": validation_errors
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error refreshing registry: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Legacy compatibility endpoints
@tools_router.get("/openai-functions")
async def get_openai_functions():
    """Legacy endpoint - returns all tools as OpenAI function definitions"""
    try:
        tools = unified_registry.get_all_tools()
        openai_functions = [tool.get_openai_schema() for tool in tools.values()]
        
        return {
            "tools": openai_functions,
            "model": "pms-agent-unified",
            "description": "Hotel AI business tools - unified registry",
            "total_count": len(openai_functions),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting OpenAI functions: {e}")
        raise HTTPException(status_code=500, detail=str(e))