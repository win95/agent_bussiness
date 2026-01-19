# app/api/routes/websockets.py
"""
WebSocket API endpoints for real-time agent status updates.
Handles agent connections, manager connections, and real-time event distribution.
"""

import json
import asyncio
import logging
from typing import Optional, Dict, Any
from fastapi import WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import JSONResponse

from app.core.websocket_manager import websocket_manager
from app.core.api_key_manager import api_key_manager
# Defer event_bus import to avoid circular import
# from app.core.event_bus import event_bus
from app.core.redis_manager import redis_manager

logger = logging.getLogger(__name__)


class WebSocketRouter:
    """WebSocket router with authentication and connection management."""
    
    def __init__(self):
        self.connection_timeout = 300  # 5 minutes
        self.ping_interval = 30  # 30 seconds
    
    async def authenticate_websocket(self, websocket: WebSocket, api_key: str):
        """
        Authenticate a WebSocket connection using API key.
        
        Args:
            websocket: WebSocket connection
            api_key: API key for authentication
            
        Returns:
            API key information if valid, None otherwise
        """
        try:
            key_info = api_key_manager.validate_api_key(api_key)
            if not key_info:
                await websocket.close(code=4001, reason="Invalid API key")
                return None
            
            return key_info
            
        except Exception as e:
            logger.error(f"WebSocket authentication error: {e}")
            await websocket.close(code=4000, reason="Authentication failed")
            return None
    
    async def handle_agent_websocket(self, websocket: WebSocket, api_key: str):
        """
        Handle WebSocket connection for agents.
        
        Args:
            websocket: WebSocket connection
            api_key: Agent's API key
        """
        key_info = await self.authenticate_websocket(websocket, api_key)
        if not key_info:
            return
        
        if key_info.role != "agent":
            await websocket.close(code=4003, reason="Invalid role for agent endpoint")
            return
        
        # Connect to WebSocket manager
        connected = await websocket_manager.connect(
            websocket=websocket,
            api_key=api_key,
            role=key_info.role,
            agent_id=key_info.agent_id,
            groups=key_info.groups
        )
        
        if not connected:
            await websocket.close(code=4000, reason="Connection failed")
            return
        
        logger.info(f"Agent {key_info.agent_id} connected via WebSocket")
        
        try:
            # Send initial status to agent
            await self.send_agent_initial_status(websocket, key_info.agent_id)
            
            # Handle WebSocket messages
            while True:
                try:
                    message = await asyncio.wait_for(
                        websocket.receive_text(), 
                        timeout=self.connection_timeout
                    )
                    await self.handle_agent_message(websocket, key_info, message)
                    
                except asyncio.TimeoutError:
                    # Send ping to keep connection alive
                    ping_message = {"type": "ping", "timestamp": "now"}
                    await websocket.send_text(json.dumps(ping_message))
                    
        except WebSocketDisconnect:
            logger.info(f"Agent {key_info.agent_id} disconnected")
        except Exception as e:
            logger.error(f"Agent WebSocket error for {key_info.agent_id}: {e}")
        finally:
            await websocket_manager.disconnect(api_key)
    
    async def handle_manager_websocket(self, websocket: WebSocket, api_key: str):
        """
        Handle WebSocket connection for managers.
        
        Args:
            websocket: WebSocket connection
            api_key: Manager's API key
        """
        key_info = await self.authenticate_websocket(websocket, api_key)
        if not key_info:
            return
        
        if key_info.role != "manager":
            await websocket.close(code=4003, reason="Invalid role for manager endpoint")
            return
        
        # Connect to WebSocket manager
        connected = await websocket_manager.connect(
            websocket=websocket,
            api_key=api_key,
            role=key_info.role,
            groups=key_info.groups
        )
        
        if not connected:
            await websocket.close(code=4000, reason="Connection failed")
            return
        
        logger.info(f"Manager {key_info.agent_id} connected via WebSocket")
        
        try:
            # Send initial group status
            await self.send_manager_initial_status(websocket, key_info.groups)
            
            # Handle WebSocket messages
            while True:
                try:
                    message = await asyncio.wait_for(
                        websocket.receive_text(), 
                        timeout=self.connection_timeout
                    )
                    await self.handle_manager_message(websocket, key_info, message)
                    
                except asyncio.TimeoutError:
                    # Send ping to keep connection alive
                    ping_message = {"type": "ping", "timestamp": "now"}
                    await websocket.send_text(json.dumps(ping_message))
                    
        except WebSocketDisconnect:
            logger.info(f"Manager {key_info.agent_id} disconnected")
        except Exception as e:
            logger.error(f"Manager WebSocket error for {key_info.agent_id}: {e}")
        finally:
            await websocket_manager.disconnect(api_key)
    
    async def handle_external_websocket(self, websocket: WebSocket, api_key: str):
        """
        Handle WebSocket connection for external systems.
        
        Args:
            websocket: WebSocket connection
            api_key: External system's API key
        """
        key_info = await self.authenticate_websocket(websocket, api_key)
        if not key_info:
            return
        
        if key_info.role != "external":
            await websocket.close(code=4003, reason="Invalid role for external endpoint")
            return
        
        # Connect to WebSocket manager
        connected = await websocket_manager.connect(
            websocket=websocket,
            api_key=api_key,
            role=key_info.role,
            groups=key_info.groups
        )
        
        if not connected:
            await websocket.close(code=4000, reason="Connection failed")
            return
        
        logger.info(f"External system {key_info.agent_id} connected via WebSocket")
        
        try:
            # Send initial system status
            await self.send_external_initial_status(websocket, key_info.groups)
            
            # Handle WebSocket messages
            while True:
                try:
                    message = await asyncio.wait_for(
                        websocket.receive_text(), 
                        timeout=self.connection_timeout
                    )
                    await self.handle_external_message(websocket, key_info, message)
                    
                except asyncio.TimeoutError:
                    # Send ping to keep connection alive
                    ping_message = {"type": "ping", "timestamp": "now"}
                    await websocket.send_text(json.dumps(ping_message))
                    
        except WebSocketDisconnect:
            logger.info(f"External system {key_info.agent_id} disconnected")
        except Exception as e:
            logger.error(f"External WebSocket error for {key_info.agent_id}: {e}")
        finally:
            await websocket_manager.disconnect(api_key)
    
    async def send_agent_initial_status(self, websocket: WebSocket, agent_id: str):
        """
        Send initial status to newly connected agent.
        
        Args:
            websocket: WebSocket connection
            agent_id: Agent identifier
        """
        try:
            # Get current agent status from cache or Neo4j
            from app.core.event_bus import event_bus
            cached_status = await event_bus.get_agent_status_from_cache(agent_id)
            
            if cached_status:
                initial_message = {
                    "type": "initial_status",
                    "data": cached_status,
                    "timestamp": "now"
                }
                await websocket.send_text(json.dumps(initial_message))
            
        except Exception as e:
            logger.error(f"Failed to send initial status to agent {agent_id}: {e}")
    
    async def send_manager_initial_status(self, websocket: WebSocket, groups: list):
        """
        Send initial group status to newly connected manager.
        
        Args:
            websocket: WebSocket connection
            groups: List of groups manager has access to
        """
        try:
            from app.core.event_bus import event_bus
            initial_status = {"type": "initial_status", "data": {}}
            
            for group in groups:
                group_stats = await event_bus.get_group_stats(group)
                initial_status["data"][group] = group_stats
            
            initial_status["timestamp"] = "now"
            await websocket.send_text(json.dumps(initial_status))
            
        except Exception as e:
            logger.error(f"Failed to send initial status to manager: {e}")
    
    async def send_external_initial_status(self, websocket: WebSocket, groups: list):
        """
        Send initial system status to newly connected external system.
        
        Args:
            websocket: WebSocket connection
            groups: List of groups external system has access to
        """
        try:
            initial_status = {"type": "initial_status", "data": {}}
            
            # Get overall system stats
            for group in groups:
                group_stats = await event_bus.get_group_stats(group)
                initial_status["data"][group] = group_stats
            
            # Add connection stats
            connection_stats = await websocket_manager.get_connection_stats()
            initial_status["data"]["connections"] = connection_stats
            
            # Add Redis stats
            if redis_manager.is_connected:
                redis_stats = await redis_manager.get_stats()
                initial_status["data"]["redis"] = redis_stats
            
            initial_status["timestamp"] = "now"
            await websocket.send_text(json.dumps(initial_status))
            
        except Exception as e:
            logger.error(f"Failed to send initial status to external system: {e}")
    
    async def handle_agent_message(self, websocket: WebSocket, key_info, message: str):
        """
        Handle message from agent WebSocket connection.
        
        Args:
            websocket: WebSocket connection
            key_info: API key information
            message: Received message
        """
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "status_update_request":
                # Agent is requesting their current status
                cached_status = await event_bus.get_agent_status_from_cache(key_info.agent_id)
                
                response = {
                    "type": "status_update_response",
                    "data": cached_status or {"status": "unknown"},
                    "timestamp": "now"
                }
                await websocket.send_text(json.dumps(response))
            
            elif message_type == "pong":
                # Response to ping, update connection activity
                logger.debug(f"Received pong from agent {key_info.agent_id}")
            
            else:
                logger.warning(f"Unknown message type from agent {key_info.agent_id}: {message_type}")
                
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON from agent {key_info.agent_id}")
        except Exception as e:
            logger.error(f"Error handling message from agent {key_info.agent_id}: {e}")
    
    async def handle_manager_message(self, websocket: WebSocket, key_info, message: str):
        """
        Handle message from manager WebSocket connection.
        
        Args:
            websocket: WebSocket connection
            key_info: API key information
            message: Received message
        """
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "group_stats_request":
                # Manager requesting group statistics
                requested_groups = data.get("groups", key_info.groups)
                stats = {}
                
                for group in requested_groups:
                    if group in key_info.groups:  # Ensure manager has access
                        group_stats = await event_bus.get_group_stats(group)
                        stats[group] = group_stats
                
                response = {
                    "type": "group_stats_response",
                    "data": stats,
                    "timestamp": "now"
                }
                await websocket.send_text(json.dumps(response))
            
            elif message_type == "pong":
                logger.debug(f"Received pong from manager {key_info.agent_id}")
            
            else:
                logger.warning(f"Unknown message type from manager {key_info.agent_id}: {message_type}")
                
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON from manager {key_info.agent_id}")
        except Exception as e:
            logger.error(f"Error handling message from manager {key_info.agent_id}: {e}")
    
    async def handle_external_message(self, websocket: WebSocket, key_info, message: str):
        """
        Handle message from external system WebSocket connection.
        
        Args:
            websocket: WebSocket connection
            key_info: API key information
            message: Received message
        """
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "system_stats_request":
                # External system requesting overall system statistics
                stats = {}
                
                for group in key_info.groups:
                    group_stats = await event_bus.get_group_stats(group)
                    stats[group] = group_stats
                
                # Add connection and Redis stats
                connection_stats = await websocket_manager.get_connection_stats()
                redis_stats = await redis_manager.get_stats() if redis_manager.is_connected else {}
                
                response = {
                    "type": "system_stats_response",
                    "data": {
                        "groups": stats,
                        "connections": connection_stats,
                        "redis": redis_stats
                    },
                    "timestamp": "now"
                }
                await websocket.send_text(json.dumps(response))
            
            elif message_type == "pong":
                logger.debug(f"Received pong from external system {key_info.agent_id}")
            
            else:
                logger.warning(f"Unknown message type from external {key_info.agent_id}: {message_type}")
                
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON from external system {key_info.agent_id}")
        except Exception as e:
            logger.error(f"Error handling message from external {key_info.agent_id}: {e}")


# Create global WebSocket router instance
websocket_router = WebSocketRouter()