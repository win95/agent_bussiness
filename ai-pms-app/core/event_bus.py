# app/core/event_bus.py
"""
Event bus for real-time agent status updates.
Bridges Redis pub/sub with WebSocket connections and manages event routing.
"""

import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

try:
    from core.redis_manager import redis_manager
except ImportError:
    # Fallback to simple Redis manager
    from core.redis_manager_simple import simple_redis_manager as redis_manager
from core.websocket_manager import websocket_manager
from core.api_key_manager import api_key_manager
# from api.routes.sse import sse_manager  # Module not available - commented out
sse_manager = None  # Fallback when SSE module is not available

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """Types of agent status events."""
    AGENT_STATUS_CHANGED = "agent.status.changed"
    AGENT_TASK_ASSIGNED = "agent.task.assigned"
    AGENT_TASK_COMPLETED = "agent.task.completed"
    AGENT_GROUP_JOINED = "agent.group.joined"
    AGENT_GROUP_LEFT = "agent.group.left"
    AGENT_CREATED = "agent.created"
    AGENT_DELETED = "agent.deleted"


class EventPriority(str, Enum):
    """Event priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AgentEvent:
    """Standardized agent event structure."""
    event_type: EventType
    agent_id: str
    agent_name: Optional[str]
    group: Optional[str]
    groups: List[str]
    status: Optional[str]
    previous_status: Optional[str]
    task_id: Optional[str]
    priority: Optional[str]
    timestamp: datetime
    metadata: Dict[str, Any]
    source: str  # Source of the event (workflow, api, etc.)


class EventBus:
    """
    Central event bus for agent status updates.
    Handles event creation, validation, and distribution.
    """
    
    def __init__(self):
        self.redis_channels = {
            "agent_events": "hotel_ai:agent_events",
            "status_changes": "hotel_ai:status_changes", 
            "task_updates": "hotel_ai:task_updates",
            "external_stream": "hotel_ai:external_stream"
        }
        
        self.event_handlers: Dict[EventType, List[Callable]] = {}
        
        # Redis subscription callback
        self._redis_callback_registered = False
    
    async def start(self):
        """Start the event bus and register Redis subscriptions."""
        try:
            # Connect to Redis if not already connected
            if not redis_manager.is_connected:
                await redis_manager.connect()
            
            # Subscribe to agent events channel
            await redis_manager.subscribe(
                self.redis_channels["agent_events"],
                self._handle_redis_event
            )
            
            self._redis_callback_registered = True
            logger.info("Event bus started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start event bus: {e}")
    
    async def stop(self):
        """Stop the event bus."""
        # Cleanup handled by Redis manager
        logger.info("Event bus stopped")
    
    async def create_agent_event(
        self,
        event_type: EventType,
        agent_id: str,
        agent_name: Optional[str] = None,
        group: Optional[str] = None,
        groups: Optional[List[str]] = None,
        status: Optional[str] = None,
        previous_status: Optional[str] = None,
        task_id: Optional[str] = None,
        priority: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        source: str = "system"
    ) -> AgentEvent:
        """
        Create and validate an agent event.
        
        Args:
            event_type: Type of event
            agent_id: Agent identifier
            agent_name: Agent display name
            group: Primary group (if applicable)
            groups: All group memberships
            status: Current status (if applicable)
            previous_status: Previous status (if applicable)
            task_id: Task identifier (if applicable)
            priority: Task priority (if applicable)
            metadata: Additional event metadata
            source: Event source identifier
            
        Returns:
            Created agent event
        """
        event = AgentEvent(
            event_type=event_type,
            agent_id=agent_id,
            agent_name=agent_name,
            group=group,
            groups=groups or [],
            status=status,
            previous_status=previous_status,
            task_id=task_id,
            priority=priority,
            timestamp=datetime.utcnow(),
            metadata=metadata or {},
            source=source
        )
        
        # Validate event
        await self._validate_event(event)
        
        return event
    
    async def publish_event(self, event: AgentEvent) -> bool:
        """
        Publish an event to the event bus.
        
        Args:
            event: Event to publish
            
        Returns:
            True if published successfully
        """
        try:
            # Convert event to dictionary
            event_dict = {
                "event_type": event.event_type.value,
                "agent_id": event.agent_id,
                "agent_name": event.agent_name,
                "group": event.group,
                "groups": event.groups,
                "status": event.status,
                "previous_status": event.previous_status,
                "task_id": event.task_id,
                "priority": event.priority,
                "timestamp": event.timestamp.isoformat(),
                "metadata": event.metadata,
                "source": event.source
            }
            
            # Publish to Redis
            success = await redis_manager.publish(
                self.redis_channels["agent_events"],
                event_dict
            )
            
            if success:
                logger.info(f"Published event: {event.event_type.value} for agent {event.agent_id}")
                # Also cache agent status for quick lookup
                await self._cache_agent_status(event)
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to publish event: {e}")
            return False
    
    async def publish_status_change(
        self,
        agent_id: str,
        agent_name: Optional[str],
        previous_status: str,
        new_status: str,
        groups: List[str],
        task_id: Optional[str] = None,
        source: str = "system"
    ) -> bool:
        """
        Convenience method to publish agent status change.
        
        Args:
            agent_id: Agent identifier
            agent_name: Agent display name
            previous_status: Previous status
            new_status: New status
            groups: Agent group memberships
            task_id: Current task ID (if applicable)
            source: Event source
            
        Returns:
            True if published successfully
        """
        event = await self.create_agent_event(
            event_type=EventType.AGENT_STATUS_CHANGED,
            agent_id=agent_id,
            agent_name=agent_name,
            groups=groups,
            group=groups[0] if groups else None,
            status=new_status,
            previous_status=previous_status,
            task_id=task_id,
            source=source
        )
        
        return await self.publish_event(event)
    
    async def publish_task_assignment(
        self,
        agent_id: str,
        agent_name: Optional[str],
        task_id: str,
        priority: str,
        groups: List[str],
        source: str = "workflow"
    ) -> bool:
        """
        Convenience method to publish task assignment.
        
        Args:
            agent_id: Agent identifier
            agent_name: Agent display name
            task_id: Assigned task ID
            priority: Task priority
            groups: Agent group memberships
            source: Event source
            
        Returns:
            True if published successfully
        """
        event = await self.create_agent_event(
            event_type=EventType.AGENT_TASK_ASSIGNED,
            agent_id=agent_id,
            agent_name=agent_name,
            groups=groups,
            group=groups[0] if groups else None,
            task_id=task_id,
            priority=priority,
            metadata={"assigned_at": datetime.utcnow().isoformat()},
            source=source
        )
        
        return await self.publish_event(event)
    
    async def publish_task_completion(
        self,
        agent_id: str,
        agent_name: Optional[str],
        task_id: str,
        groups: List[str],
        source: str = "workflow"
    ) -> bool:
        """
        Convenience method to publish task completion.
        
        Args:
            agent_id: Agent identifier
            agent_name: Agent display name
            task_id: Completed task ID
            groups: Agent group memberships
            source: Event source
            
        Returns:
            True if published successfully
        """
        event = await self.create_agent_event(
            event_type=EventType.AGENT_TASK_COMPLETED,
            agent_id=agent_id,
            agent_name=agent_name,
            groups=groups,
            group=groups[0] if groups else None,
            task_id=task_id,
            metadata={"completed_at": datetime.utcnow().isoformat()},
            source=source
        )
        
        return await self.publish_event(event)
    
    def _handle_redis_event(self, redis_data: Dict[str, Any]):
        """
        Handle events received from Redis and route to WebSocket connections.
        
        Args:
            redis_data: Redis message data
        """
        try:
            event_data = redis_data.get("data", {})
            event_type = event_data.get("event_type")
            agent_id = event_data.get("agent_id")
            
            if not event_type or not agent_id:
                logger.warning("Invalid event data received from Redis")
                return
            
            # Create async task for WebSocket and SSE routing
            asyncio.create_task(self._route_event_to_connections(event_data, event_type, agent_id))
            
        except Exception as e:
            logger.error(f"Error handling Redis event: {e}")
    
    async def _route_event_to_connections(self, event_data: Dict[str, Any], event_type: str, agent_id: str):
        """Route event to WebSocket and SSE connections."""
        try:
            # Send to specific agent (if agent is connected)
            message_to_agent = {
                "type": event_type,
                "data": event_data,
                "timestamp": event_data.get("timestamp"),
                "recipient": "agent"
            }
            
            await websocket_manager.send_to_agent(agent_id, message_to_agent)
            
            # Send to group members (managers, external systems)
            if event_data.get("group"):
                group_message = {
                    "type": event_type,
                    "data": event_data,
                    "timestamp": event_data.get("timestamp"),
                    "recipient": "group"
                }
                
                await websocket_manager.broadcast_to_group(
                    event_data["group"], 
                    group_message
                )
            
            # Send to external systems (WebSocket)
            external_message = {
                "type": event_type,
                "data": event_data,
                "timestamp": event_data.get("timestamp"),
                "recipient": "external"
            }
            
            await websocket_manager.broadcast_to_external(external_message)
            
            # Send to SSE connections
            target_groups = [event_data.get("group")] if event_data.get("group") else None
            await sse_manager.broadcast_to_connections(event_data, target_groups)
            
            # Log event routing
            logger.info(f"Routed {event_type} event for agent {agent_id}")
            
        except Exception as e:
            logger.error(f"Error routing event to connections: {e}")
    
    async def _validate_event(self, event: AgentEvent):
        """
        Validate an agent event.
        
        Args:
            event: Event to validate
        """
        if not event.agent_id:
            raise ValueError("Agent ID is required")
        
        if not event.event_type:
            raise ValueError("Event type is required")
        
        # Status change validation
        if event.event_type == EventType.AGENT_STATUS_CHANGED:
            if not event.status:
                raise ValueError("Status is required for status change events")
        
        # Task assignment validation
        if event.event_type == EventType.AGENT_TASK_ASSIGNED:
            if not event.task_id:
                raise ValueError("Task ID is required for task assignment events")
    
    async def _cache_agent_status(self, event: AgentEvent):
        """
        Cache agent status information in Redis for quick lookup.
        
        Args:
            event: Event to cache
        """
        try:
            if event.status:
                cache_key = f"agent_status:{event.agent_id}"
                await redis_manager.cache_set(
                    cache_key,
                    {
                        "status": event.status,
                        "timestamp": event.timestamp.isoformat(),
                        "task_id": event.task_id,
                        "group": event.group,
                        "groups": event.groups
                    },
                    ttl=3600  # 1 hour TTL
                )
            
            # Also cache group member count
            if event.groups:
                for group in event.groups:
                    group_key = f"group_stats:{group}"
                    # Increment/decement group counters based on event type
                    if event.event_type == EventType.AGENT_STATUS_CHANGED:
                        if event.status == "ready":
                            await redis_manager.increment_counter(f"{group_key}:ready")
                        elif event.status == "busy":
                            await redis_manager.increment_counter(f"{group_key}:busy")
                            await redis_manager.increment_counter(f"{group_key}:ready", -1)
                        elif event.status == "offline":
                            if event.previous_status == "ready":
                                await redis_manager.increment_counter(f"{group_key}:ready", -1)
                            elif event.previous_status == "busy":
                                await redis_manager.increment_counter(f"{group_key}:busy", -1)
                            await redis_manager.increment_counter(f"{group_key}:offline")
        
        except Exception as e:
            logger.error(f"Failed to cache agent status: {e}")
    
    async def get_agent_status_from_cache(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """
        Get agent status from cache.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            Cached agent status or None
        """
        try:
            cache_key = f"agent_status:{agent_id}"
            return await redis_manager.cache_get(cache_key)
        except Exception as e:
            logger.error(f"Failed to get cached status for {agent_id}: {e}")
            return None
    
    async def get_group_stats(self, group_name: str) -> Dict[str, int]:
        """
        Get group statistics from cache.
        
        Args:
            group_name: Group name
            
        Returns:
            Group statistics
        """
        try:
            group_key = f"group_stats:{group_name}"
            
            stats = await redis_manager.cache_get_many([
                f"{group_key}:ready",
                f"{group_key}:busy", 
                f"{group_key}:offline"
            ])
            
            return {
                "ready": stats.get(f"{group_key}:ready", 0),
                "busy": stats.get(f"{group_key}:busy", 0),
                "offline": stats.get(f"{group_key}:offline", 0)
            }
            
        except Exception as e:
            logger.error(f"Failed to get group stats for {group_name}: {e}")
            return {"ready": 0, "busy": 0, "offline": 0}
    
    def register_event_handler(self, event_type: EventType, handler: Callable):
        """
        Register a custom event handler.
        
        Args:
            event_type: Event type to handle
            handler: Handler function
        """
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        
        self.event_handlers[event_type].append(handler)
        logger.info(f"Registered handler for {event_type}")


# Global event bus instance
event_bus = EventBus()