# app/api/routes/sse.py
"""
Server-Sent Events (SSE) endpoints for external systems.
Provides real-time agent status updates via HTTP streaming.
"""

import json
import asyncio
import logging
from typing import Optional, Dict, Any, AsyncGenerator
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from app.core.api_key_manager import api_key_manager
# Defer event_bus import to avoid circular import
# from app.core.event_bus import event_bus
from app.core.redis_manager import redis_manager

logger = logging.getLogger(__name__)

# Create FastAPI router
router = APIRouter(prefix="/sse", tags=["server-sent-events"])


class SSEManager:
    """Manager for Server-Sent Events connections."""
    
    def __init__(self):
        self.active_connections: Dict[str, asyncio.Queue] = {}
        self.connection_lock = asyncio.Lock()
    
    async def add_connection(self, api_key: str, queue: asyncio.Queue):
        """Add a new SSE connection."""
        async with self.connection_lock:
            self.active_connections[api_key] = queue
        logger.info(f"Added SSE connection for {api_key}")
    
    async def remove_connection(self, api_key: str):
        """Remove an SSE connection."""
        async with self.connection_lock:
            self.active_connections.pop(api_key, None)
        logger.info(f"Removed SSE connection for {api_key}")
    
    async def broadcast_to_connections(self, data: Dict[str, Any], target_groups: Optional[list] = None):
        """Broadcast data to relevant SSE connections."""
        async with self.connection_lock:
            connections = list(self.active_connections.items())
        
        for api_key, queue in connections:
            try:
                # Get API key info to check permissions
                key_info = api_key_manager.api_keys.get(api_key)
                if key_info and key_info.role == "external":
                    # Check if this connection should receive this data
                    if target_groups:
                        # Only send if connection has access to any of the target groups
                        if not any(group in key_info.groups for group in target_groups):
                            continue
                    
                    await queue.put(data)
                    
            except Exception as e:
                logger.error(f"Error broadcasting to SSE connection {api_key}: {e}")
                await self.remove_connection(api_key)


# Global SSE manager instance
sse_manager = SSEManager()


@router.get("/agents/{group_name}")
async def agent_sse_stream(
    group_name: str,
    api_key: str = Query(..., description="API key for authentication")
):
    """
    Server-Sent Events stream for agent status in a specific group.
    
    Args:
        group_name: Group name to monitor
        api_key: External system API key
        
    Returns:
        SSE stream with agent status updates
    """
    try:
        # Validate API key
        key_info = api_key_manager.validate_api_key(api_key)
        if not key_info:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        if key_info.role != "external":
            raise HTTPException(status_code=403, detail="Invalid role for SSE endpoint")
        
        # Check group access
        if group_name not in key_info.groups:
            raise HTTPException(status_code=403, detail="No access to this group")
        
        # Create queue for this connection
        queue = asyncio.Queue(maxsize=100)
        await sse_manager.add_connection(api_key, queue)
        
        async def event_generator():
            """Generate SSE events."""
            try:
                # Send initial status
                from app.core.event_bus import event_bus
                initial_stats = await event_bus.get_group_stats(group_name)
                initial_data = {
                    "type": "initial_status",
                    "group": group_name,
                    "data": initial_stats,
                    "timestamp": "now"
                }
                yield {
                    "event": "agent_status",
                    "data": json.dumps(initial_data)
                }
                
                # Listen for ongoing events
                while True:
                    try:
                        # Wait for events from queue
                        event_data = await asyncio.wait_for(queue.get(), timeout=30)
                        
                        # Only send events relevant to this group
                        if event_data.get("data", {}).get("group") == group_name:
                            yield {
                                "event": "agent_status",
                                "data": json.dumps(event_data)
                            }
                        
                    except asyncio.TimeoutError:
                        # Send keepalive ping
                        yield {
                            "event": "ping",
                            "data": json.dumps({"timestamp": "now"})
                        }
                        
            except Exception as e:
                logger.error(f"Error in SSE event generator: {e}")
            finally:
                await sse_manager.remove_connection(api_key)
        
        return EventSourceResponse(event_generator())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error setting up SSE stream: {e}")
        raise HTTPException(status_code=500, detail="Failed to create SSE stream")


@router.get("/system")
async def system_sse_stream(
    api_key: str = Query(..., description="API key for authentication"),
    groups: Optional[str] = Query(None, description="Comma-separated list of groups to monitor")
):
    """
    Server-Sent Events stream for system-wide agent status.
    
    Args:
        api_key: External system API key
        groups: Optional groups filter
        
    Returns:
        SSE stream with system status updates
    """
    try:
        # Validate API key
        key_info = api_key_manager.validate_api_key(api_key)
        if not key_info:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        if key_info.role != "external":
            raise HTTPException(status_code=403, detail="Invalid role for SSE endpoint")
        
        # Parse groups filter
        target_groups = None
        if groups:
            target_groups = [group.strip() for group in groups.split(",")]
            # Validate access to requested groups
            for group in target_groups:
                if group not in key_info.groups:
                    raise HTTPException(status_code=403, detail=f"No access to group {group}")
        else:
            target_groups = key_info.groups
        
        # Create queue for this connection
        queue = asyncio.Queue(maxsize=100)
        await sse_manager.add_connection(api_key, queue)
        
        async def event_generator():
            """Generate SSE events."""
            try:
                # Send initial system status
                initial_data = {
                    "type": "initial_status",
                    "data": {}
                }
                
                for group in target_groups:
                    from app.core.event_bus import event_bus
                    group_stats = await event_bus.get_group_stats(group)
                    initial_data["data"][group] = group_stats
                
                initial_data["timestamp"] = "now"
                
                yield {
                    "event": "system_status",
                    "data": json.dumps(initial_data)
                }
                
                # Listen for ongoing events
                while True:
                    try:
                        # Wait for events from queue
                        event_data = await asyncio.wait_for(queue.get(), timeout=30)
                        
                        # Send all events for system stream
                        yield {
                            "event": "agent_status",
                            "data": json.dumps(event_data)
                        }
                        
                    except asyncio.TimeoutError:
                        # Send keepalive ping
                        yield {
                            "event": "ping",
                            "data": json.dumps({"timestamp": "now"})
                        }
                        
            except Exception as e:
                logger.error(f"Error in SSE system event generator: {e}")
            finally:
                await sse_manager.remove_connection(api_key)
        
        return EventSourceResponse(event_generator())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error setting up SSE system stream: {e}")
        raise HTTPException(status_code=500, detail="Failed to create SSE stream")


@router.get("/test")
async def test_sse_endpoint():
    """
    Test endpoint to verify SSE functionality.
    
    Returns:
        Simple SSE test stream
    """
    async def test_generator():
        """Generate test SSE events."""
        for i in range(5):
            yield {
                "event": "test",
                "data": json.dumps({
                    "message": f"Test event {i+1}",
                    "timestamp": "now"
                })
            }
            await asyncio.sleep(2)
    
    return EventSourceResponse(test_generator())


@router.get("/info")
async def get_sse_info():
    """
    Get information about SSE endpoints.
    
    Returns:
        SSE endpoint information
    """
    return {
        "status": "success",
        "data": {
            "group_endpoint": "/sse/agents/{group_name}?api_key={key}",
            "system_endpoint": "/sse/system?api_key={key}&groups={groups}",
            "test_endpoint": "/sse/test",
            "event_types": [
                "agent_status",
                "system_status", 
                "initial_status",
                "ping",
                "test"
            ],
            "connection_timeout": 30,
            "keepalive_interval": 30
        }
    }