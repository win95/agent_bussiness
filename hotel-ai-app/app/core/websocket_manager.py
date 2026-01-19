# app/core/websocket_manager.py
"""
WebSocket connection manager for real-time agent status updates.
Handles API key authentication, connection management, and message broadcasting.
"""

import json
import asyncio
import logging
from typing import Dict, List, Set, Optional, Any
from datetime import datetime, timedelta
from fastapi import WebSocket, WebSocketDisconnect
from app.core.config import settings

logger = logging.getLogger(__name__)


class ConnectionInfo:
    """Information about a WebSocket connection."""
    
    def __init__(self, websocket: WebSocket, api_key: str, role: str, 
                 agent_id: Optional[str] = None, groups: Optional[List[str]] = None):
        self.websocket = websocket
        self.api_key = api_key
        self.role = role
        self.agent_id = agent_id
        self.groups = groups or []
        self.connected_at = datetime.utcnow()
        self.last_ping = datetime.utcnow()


class WebSocketManager:
    """
    Manages WebSocket connections for real-time agent status updates.
    Handles authentication, connection pooling, and message routing.
    """
    
    def __init__(self):
        # Active connections by API key
        self.active_connections: Dict[str, ConnectionInfo] = {}
        
        # Groups for broadcasting (group_name -> set of api_keys)
        self.group_connections: Dict[str, Set[str]] = {}
        
        # Agent connections (agent_id -> api_key)
        self.agent_connections: Dict[str, str] = {}
        
        # External system connections
        self.external_connections: Dict[str, ConnectionInfo] = {}
        
        # Connection cleanup task
        self.cleanup_task: Optional[asyncio.Task] = None
        
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket, api_key: str, role: str, 
                     agent_id: Optional[str] = None, groups: Optional[List[str]] = None) -> bool:
        """
        Accept and authenticate a WebSocket connection.
        
        Args:
            websocket: The WebSocket connection
            api_key: API key for authentication
            role: User role (agent, manager, external)
            agent_id: Agent ID (for agent connections)
            groups: Group memberships (for manager connections)
            
        Returns:
            True if connection accepted, False otherwise
        """
        try:
            await websocket.accept()
            
            # Create connection info
            connection_info = ConnectionInfo(websocket, api_key, role, agent_id, groups)
            
            async with self._lock:
                # Store connection
                self.active_connections[api_key] = connection_info
                
                # Add to group subscriptions
                if groups:
                    for group in groups:
                        if group not in self.group_connections:
                            self.group_connections[group] = set()
                        self.group_connections[group].add(api_key)
                
                # Map agent to connection
                if agent_id:
                    self.agent_connections[agent_id] = api_key
                
                # External system tracking
                if role == "external":
                    self.external_connections[api_key] = connection_info
            
            # Start cleanup task if not already running
            if not self.cleanup_task or self.cleanup_task.done():
                self.cleanup_task = asyncio.create_task(self._cleanup_connections())
            
            logger.info(f"WebSocket connected: {api_key} (role: {role}, agent_id: {agent_id})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to accept WebSocket connection: {e}")
            await websocket.close(code=4000, reason="Connection failed")
            return False
    
    async def disconnect(self, api_key: str):
        """
        Remove a WebSocket connection.
        
        Args:
            api_key: API key of the connection to remove
        """
        async with self._lock:
            connection_info = self.active_connections.get(api_key)
            if not connection_info:
                return
            
            # Remove from active connections
            del self.active_connections[api_key]
            
            # Remove from groups
            for group in connection_info.groups:
                if group in self.group_connections:
                    self.group_connections[group].discard(api_key)
                    if not self.group_connections[group]:
                        del self.group_connections[group]
            
            # Remove agent mapping
            if connection_info.agent_id:
                self.agent_connections.pop(connection_info.agent_id, None)
            
            # Remove external connection
            if connection_info.role == "external":
                self.external_connections.pop(api_key, None)
        
        logger.info(f"WebSocket disconnected: {api_key}")
    
    async def send_to_agent(self, agent_id: str, message: Dict[str, Any]) -> bool:
        """
        Send a message to a specific agent.
        
        Args:
            agent_id: Target agent ID
            message: Message to send
            
        Returns:
            True if message sent successfully
        """
        async with self._lock:
            api_key = self.agent_connections.get(agent_id)
            if not api_key:
                logger.warning(f"No active connection for agent {agent_id}")
                return False
            
            connection_info = self.active_connections.get(api_key)
            if not connection_info:
                logger.warning(f"Connection info not found for agent {agent_id}")
                return False
            
            try:
                await connection_info.websocket.send_text(json.dumps(message))
                return True
            except Exception as e:
                logger.error(f"Failed to send message to agent {agent_id}: {e}")
                # Clean up broken connection
                await self.disconnect(api_key)
                return False
    
    async def broadcast_to_group(self, group_name: str, message: Dict[str, Any]) -> int:
        """
        Broadcast a message to all connections in a group.
        
        Args:
            group_name: Target group name
            message: Message to broadcast
            
        Returns:
            Number of connections message was sent to
        """
        sent_count = 0
        
        async with self._lock:
            api_keys = self.group_connections.get(group_name, set()).copy()
        
        for api_key in api_keys:
            connection_info = self.active_connections.get(api_key)
            if connection_info:
                try:
                    await connection_info.websocket.send_text(json.dumps(message))
                    sent_count += 1
                except Exception as e:
                    logger.error(f"Failed to send message to {api_key}: {e}")
                    await self.disconnect(api_key)
        
        return sent_count
    
    async def broadcast_to_external(self, message: Dict[str, Any]) -> int:
        """
        Broadcast a message to all external system connections.
        
        Args:
            message: Message to broadcast
            
        Returns:
            Number of connections message was sent to
        """
        sent_count = 0
        
        async with self._lock:
            external_keys = list(self.external_connections.keys())
        
        for api_key in external_keys:
            connection_info = self.external_connections.get(api_key)
            if connection_info:
                try:
                    await connection_info.websocket.send_text(json.dumps(message))
                    sent_count += 1
                except Exception as e:
                    logger.error(f"Failed to send message to external {api_key}: {e}")
                    await self.disconnect(api_key)
        
        return sent_count
    
    async def ping_all_connections(self) -> int:
        """
        Send ping to all connections to check if they're alive.
        
        Returns:
            Number of connections that received ping
        """
        ping_message = {"type": "ping", "timestamp": datetime.utcnow().isoformat()}
        sent_count = 0
        
        async with self._lock:
            connections = list(self.active_connections.items())
        
        for api_key, connection_info in connections:
            try:
                await connection_info.websocket.send_text(json.dumps(ping_message))
                connection_info.last_ping = datetime.utcnow()
                sent_count += 1
            except Exception as e:
                logger.error(f"Failed to ping {api_key}: {e}")
                await self.disconnect(api_key)
        
        return sent_count
    
    async def get_connection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about active connections.
        
        Returns:
            Connection statistics
        """
        async with self._lock:
            total_connections = len(self.active_connections)
            agent_connections = len(self.agent_connections)
            group_connections = len(self.group_connections)
            external_connections = len(self.external_connections)
            
            # Group breakdown
            group_stats = {}
            for group, api_keys in self.group_connections.items():
                group_stats[group] = len(api_keys)
            
            return {
                "total_connections": total_connections,
                "agent_connections": agent_connections,
                "group_connections": group_connections,
                "external_connections": external_connections,
                "group_stats": group_stats,
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _cleanup_connections(self):
        """
        Periodic cleanup of dead connections.
        Runs every 60 seconds.
        """
        while True:
            try:
                await asyncio.sleep(60)
                
                current_time = datetime.utcnow()
                timeout = timedelta(minutes=5)  # 5 minute timeout
                
                async with self._lock:
                    dead_connections = []
                    for api_key, connection_info in self.active_connections.items():
                        if current_time - connection_info.last_ping > timeout:
                            dead_connections.append(api_key)
                
                for api_key in dead_connections:
                    logger.info(f"Cleaning up dead connection: {api_key}")
                    await self.disconnect(api_key)
                
                if dead_connections:
                    logger.info(f"Cleaned up {len(dead_connections)} dead connections")
                    
            except Exception as e:
                logger.error(f"Error in connection cleanup: {e}")


# Global WebSocket manager instance
websocket_manager = WebSocketManager()