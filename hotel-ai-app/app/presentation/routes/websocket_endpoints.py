# app/api/routes/websocket_endpoints.py
"""
FastAPI router for WebSocket endpoints.
Integrates with the WebSocket router for agent, manager, and external connections.
"""

import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional

from app.presentation.routes.websockets import websocket_router
from app.core.api_key_manager import api_key_manager
# Defer event_bus import to avoid circular import
# from app.core.event_bus import event_bus

logger = logging.getLogger(__name__)

# Create FastAPI router
router = APIRouter(prefix="/ws", tags=["websocket"])


@router.websocket("/agents/{api_key}")
async def agent_websocket_endpoint(websocket: WebSocket, api_key: str):
    """
    WebSocket endpoint for agent connections.
    
    Args:
        websocket: WebSocket connection
        api_key: Agent's API key
    """
    try:
        await websocket_router.handle_agent_websocket(websocket, api_key)
    except Exception as e:
        logger.error(f"Agent WebSocket endpoint error: {e}")
        await websocket.close(code=4000, reason="Internal server error")


@router.websocket("/managers/{api_key}")
async def manager_websocket_endpoint(websocket: WebSocket, api_key: str):
    """
    WebSocket endpoint for manager connections.
    
    Args:
        websocket: WebSocket connection
        api_key: Manager's API key
    """
    try:
        await websocket_router.handle_manager_websocket(websocket, api_key)
    except Exception as e:
        logger.error(f"Manager WebSocket endpoint error: {e}")
        await websocket.close(code=4000, reason="Internal server error")


@router.websocket("/external/{api_key}")
async def external_websocket_endpoint(websocket: WebSocket, api_key: str):
    """
    WebSocket endpoint for external system connections.
    
    Args:
        websocket: WebSocket connection
        api_key: External system's API key
    """
    try:
        await websocket_router.handle_external_websocket(websocket, api_key)
    except Exception as e:
        logger.error(f"External WebSocket endpoint error: {e}")
        await websocket.close(code=4000, reason="Internal server error")


# HTTP endpoints for API key management and testing
@router.post("/api-keys/generate")
async def generate_api_key(
    agent_id: str,
    role: str = "agent",
    groups: Optional[list] = None,
    permissions: Optional[list] = None
):
    """
    Generate a new API key.
    
    Args:
        agent_id: Agent or system identifier
        role: Role (agent, manager, external)
        groups: Group memberships
        permissions: Permission list
        
    Returns:
        Generated API key information
    """
    try:
        # Validate role
        if role not in ["agent", "manager", "external"]:
            raise HTTPException(status_code=400, detail="Invalid role")
        
        # Set defaults based on role
        if groups is None:
            if role == "agent":
                groups = ["housekeeping"]  # Default group for agents
            else:
                groups = ["housekeeping", "front_desk"]  # Default for managers/external
        
        if permissions is None:
            if role == "agent":
                permissions = ["view_own_status", "update_own_status"]
            elif role == "manager":
                permissions = ["view_group_status", "assign_tasks"]
            else:  # external
                permissions = ["view_all_status", "view_metrics"]
        
        # Generate API key
        api_key = api_key_manager.create_api_key(
            agent_id=agent_id,
            role=role,
            groups=groups,
            permissions=permissions
        )
        
        return {
            "status": "success",
            "data": {
                "api_key": api_key,
                "agent_id": agent_id,
                "role": role,
                "groups": groups,
                "permissions": permissions,
                "websocket_url": f"/ws/{role}s/{api_key}"
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to generate API key: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate API key")


@router.get("/api-keys/list")
async def list_api_keys():
    """
    List all active API keys (without exposing actual key values).
    
    Returns:
        List of active API key information
    """
    try:
        keys = api_key_manager.list_active_keys()
        return {
            "status": "success",
            "data": keys
        }
        
    except Exception as e:
        logger.error(f"Failed to list API keys: {e}")
        raise HTTPException(status_code=500, detail="Failed to list API keys")


@router.delete("/api-keys/{api_key}")
async def revoke_api_key(api_key: str):
    """
    Revoke an API key.
    
    Args:
        api_key: API key to revoke
        
    Returns:
        Revocation status
    """
    try:
        success = api_key_manager.revoke_api_key(api_key)
        
        if success:
            return {
                "status": "success",
                "message": "API key revoked successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="API key not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to revoke API key: {e}")
        raise HTTPException(status_code=500, detail="Failed to revoke API key")


@router.get("/test/agent-status/{agent_id}")
async def test_agent_status(agent_id: str):
    """
    Test endpoint to get cached agent status.
    
    Args:
        agent_id: Agent identifier
        
    Returns:
        Agent status information
    """
    try:
        # Import event_bus inside function to avoid circular import
        from app.core.event_bus import event_bus
        status = await event_bus.get_agent_status_from_cache(agent_id)
        
        return {
            "status": "success",
            "data": {
                "agent_id": agent_id,
                "cached_status": status
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get test agent status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get agent status")


@router.get("/test/group-stats/{group_name}")
async def test_group_stats(group_name: str):
    """
    Test endpoint to get group statistics.
    
    Args:
        group_name: Group name
        
    Returns:
        Group statistics
    """
    try:
        # Import event_bus inside function to avoid circular import
        from app.core.event_bus import event_bus
        stats = await event_bus.get_group_stats(group_name)
        
        return {
            "status": "success",
            "data": {
                "group_name": group_name,
                "stats": stats
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get test group stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get group stats")


@router.get("/info/endpoints")
async def get_websocket_info():
    """
    Get information about WebSocket endpoints.
    
    Returns:
        WebSocket endpoint information
    """
    return {
        "status": "success",
        "data": {
            "agent_endpoint": "/ws/agents/{api_key}",
            "manager_endpoint": "/ws/managers/{api_key}", 
            "external_endpoint": "/ws/external/{api_key}",
            "message_types": {
                "agent": ["initial_status", "status_update_response", "pong"],
                "manager": ["initial_status", "group_stats_response", "pong"],
                "external": ["initial_status", "system_stats_response", "pong"]
            },
            "connection_timeout": 300,
            "ping_interval": 30
        }
    }