"""
Event Sourcing Implementation

Command Query Responsibility Segregation (CQRS) with Event Sourcing for the Hotel AI system.
"""

from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime, timedelta
import asyncio
import json
import uuid
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

class AggregateType(Enum):
    """Aggregate types for event sourcing."""
    STAFF_MEMBER = "staff_member"
    GUEST = "guest"
    RESERVATION = "reservation"
    ROOM = "room"
    TASK = "task"
    INVENTORY_ITEM = "inventory_item"

class EventVersion(Enum):
    """Event versioning for schema evolution."""
    V1 = "v1.0.0"
    V2 = "v2.0.0"
    V3 = "v3.0.0"

@dataclass
class EventDescriptor:
    """Event metadata descriptor."""
    event_type: str
    aggregate_type: AggregateType
    version: EventVersion = EventVersion.V1
    schema: Dict[str, Any] = field(default_factory=dict)
    upgraders: Dict[EventVersion, Callable] = field(default_factory=dict)

@dataclass
class EventMetadata:
    """Event metadata for tracking and auditing."""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    aggregate_id: str = ""
    aggregate_type: AggregateType = AggregateType.STAFF_MEMBER
    event_type: str = ""
    version: EventVersion = EventVersion.V1
    timestamp: datetime = field(default_factory=datetime.utcnow)
    causation_id: Optional[str] = None
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    sequence_number: int = 0
    snapshot_version: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class DomainEvent:
    """Base domain event."""
    metadata: EventMetadata
    data: Dict[str, Any]
    event_version: EventVersion = EventVersion.V1
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "metadata": {
                "event_id": self.metadata.event_id,
                "aggregate_id": self.metadata.aggregate_id,
                "aggregate_type": self.metadata.aggregate_type.value,
                "event_type": self.metadata.event_type,
                "version": self.metadata.version.value,
                "timestamp": self.metadata.timestamp.isoformat(),
                "causation_id": self.metadata.causation_id,
                "correlation_id": self.metadata.correlation_id,
                "user_id": self.metadata.user_id,
                "sequence_number": self.metadata.sequence_number,
                "snapshot_version": self.metadata.snapshot_version,
                "metadata": self.metadata.metadata
            },
            "data": self.data,
            "event_version": self.event_version.value
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DomainEvent":
        """Create event from dictionary."""
        metadata_data = data["metadata"]
        metadata = EventMetadata(
            event_id=metadata_data["event_id"],
            aggregate_id=metadata_data["aggregate_id"],
            aggregate_type=AggregateType(metadata_data["aggregate_type"]),
            event_type=metadata_data["event_type"],
            version=EventVersion(metadata_data["version"]),
            timestamp=datetime.fromisoformat(metadata_data["timestamp"]),
            causation_id=metadata_data.get("causation_id"),
            correlation_id=metadata_data.get("correlation_id"),
            user_id=metadata_data.get("user_id"),
            sequence_number=metadata_data.get("sequence_number", 0),
            snapshot_version=metadata_data.get("snapshot_version", 0),
            metadata=metadata_data.get("metadata", {})
        )
        
        return cls(
            metadata=metadata,
            data=data["data"],
            event_version=EventVersion(data.get("event_version", "v1.0.0"))
        )

@dataclass
class Command:
    """Base command for CQRS write side."""
    command_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    aggregate_id: str = ""
    command_type: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    user_id: Optional[str] = None
    correlation_id: Optional[str] = None
    expected_version: Optional[int] = None  # Optimistic concurrency
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Query:
    """Base query for CQRS read side."""
    query_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    query_type: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    user_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class AggregateRoot(ABC):
    """Base aggregate root for event sourcing."""
    
    def __init__(self, aggregate_id: str, aggregate_type: AggregateType):
        self.aggregate_id = aggregate_id
        self.aggregate_type = aggregate_type
        self.version = 0
        self.snapshot_version = 0
        self._uncommitted_events: List[DomainEvent] = []
        self._original_version = 0
    
    def get_uncommitted_events(self) -> List[DomainEvent]:
        """Get uncommitted events."""
        return self._uncommitted_events.copy()
    
    def mark_events_as_committed(self):
        """Mark events as committed."""
        self._uncommitted_events.clear()
        self._original_version = self.version
    
    def load_from_history(self, events: List[DomainEvent]):
        """Load aggregate from event history."""
        for event in events:
            self.apply(event, is_new=False)
            self.version = max(self.version, event.metadata.sequence_number)
    
    @abstractmethod
    def apply(self, event: DomainEvent, is_new: bool = True):
        """Apply event to aggregate."""
        pass
    
    def _add_event(self, event: DomainEvent):
        """Add event to uncommitted events."""
        event.metadata.aggregate_id = self.aggregate_id
        event.metadata.aggregate_type = self.aggregate_type
        event.metadata.sequence_number = self.version + 1
        event.metadata.snapshot_version = self.snapshot_version
        
        self.apply(event, is_new=True)
        self.version += 1
        self._uncommitted_events.append(event)

class ReadModel(ABC):
    """Base read model for CQRS query side."""
    
    def __init__(self):
        self.version = 0
    
    @abstractmethod
    async def apply(self, event: DomainEvent):
        """Apply event to read model."""
        pass
    
    def get_version(self) -> int:
        """Get read model version."""
        return self.version
    
    def set_version(self, version: int):
        """Set read model version."""
        self.version = version

class EventStore:
    """Event store for persistence and retrieval."""
    
    def __init__(self):
        self.events: Dict[str, List[DomainEvent]] = defaultdict(list)
        self.snapshots: Dict[str, Dict[str, Any]] = {}
        self.event_descriptors: Dict[str, EventDescriptor] = {}
    
    def register_event_descriptor(self, descriptor: EventDescriptor):
        """Register event descriptor for versioning."""
        key = f"{descriptor.aggregate_type.value}.{descriptor.event_type}"
        self.event_descriptors[key] = descriptor
        logger.info(f"Event descriptor registered: {key}")
    
    async def save_events(self, events: List[DomainEvent], expected_version: Optional[int] = None):
        """Save events to store with optimistic concurrency."""
        if not events:
            return
        
        aggregate_id = events[0].metadata.aggregate_id
        current_events = self.events[aggregate_id]
        
        # Check optimistic concurrency
        if expected_version is not None:
            actual_version = len(current_events)
            if actual_version != expected_version:
                raise ValueError(f"Concurrency conflict: expected {expected_version}, got {actual_version}")
        
        # Validate events
        for event in events:
            await self._validate_event(event)
        
        # Save events
        current_events.extend(events)
        logger.info(f"Saved {len(events)} events for aggregate {aggregate_id}")
    
    async def get_events(
        self,
        aggregate_id: str,
        from_version: Optional[int] = None,
        to_version: Optional[int] = None
    ) -> List[DomainEvent]:
        """Get events for aggregate."""
        events = self.events.get(aggregate_id, [])
        
        # Filter by version range
        if from_version is not None:
            events = [e for e in events if e.metadata.sequence_number >= from_version]
        
        if to_version is not None:
            events = [e for e in events if e.metadata.sequence_number <= to_version]
        
        return events
    
    async def get_events_by_type(
        self,
        event_type: str,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> List[DomainEvent]:
        """Get events by type across all aggregates."""
        all_events = []
        
        for events in self.events.values():
            for event in events:
                if event.metadata.event_type == event_type:
                    if from_date and event.metadata.timestamp < from_date:
                        continue
                    if to_date and event.metadata.timestamp > to_date:
                        continue
                    all_events.append(event)
        
        return sorted(all_events, key=lambda e: e.metadata.timestamp)
    
    async def save_snapshot(self, aggregate_id: str, snapshot_data: Dict[str, Any], version: int):
        """Save aggregate snapshot."""
        self.snapshots[aggregate_id] = {
            "data": snapshot_data,
            "version": version,
            "timestamp": datetime.utcnow()
        }
        logger.debug(f"Snapshot saved for aggregate {aggregate_id} at version {version}")
    
    async def get_snapshot(self, aggregate_id: str) -> Optional[Dict[str, Any]]:
        """Get aggregate snapshot."""
        return self.snapshots.get(aggregate_id)
    
    async def _validate_event(self, event: DomainEvent):
        """Validate event against descriptor."""
        key = f"{event.metadata.aggregate_type.value}.{event.metadata.event_type}"
        descriptor = self.event_descriptors.get(key)
        
        if descriptor:
            # Validate schema
            if descriptor.schema:
                # Simple schema validation (could use jsonschema for complex validation)
                for field, field_type in descriptor.schema.items():
                    if field not in event.data:
                        raise ValueError(f"Missing required field: {field}")
            
            # Check version and upgrade if needed
            if event.event_version != descriptor.version:
                if event.event_version in descriptor.upgraders:
                    # Upgrade event
                    upgrader = descriptor.upgraders[event.event_version]
                    event = upgrader(event)
                else:
                    raise ValueError(f"Unsupported event version: {event.event_version}")

class CommandBus:
    """Command bus for CQRS write side."""
    
    def __init__(self):
        self.handlers: Dict[str, Callable] = {}
        self.middleware: List[Callable] = []
    
    def register_handler(self, command_type: str, handler: Callable):
        """Register command handler."""
        self.handlers[command_type] = handler
        logger.info(f"Command handler registered: {command_type}")
    
    def add_middleware(self, middleware: Callable):
        """Add middleware to command processing pipeline."""
        self.middleware.append(middleware)
    
    async def dispatch(self, command: Command) -> List[DomainEvent]:
        """Dispatch command to handler."""
        handler = self.handlers.get(command.command_type)
        if not handler:
            raise ValueError(f"No handler for command type: {command.command_type}")
        
        # Apply middleware
        context = {"command": command}
        for middleware in self.middleware:
            context = await middleware(context)
        
        # Execute handler
        events = await handler(command)
        
        return events

class QueryBus:
    """Query bus for CQRS read side."""
    
    def __init__(self):
        self.handlers: Dict[str, Callable] = []
        self.middleware: List[Callable] = []
    
    def register_handler(self, query_type: str, handler: Callable):
        """Register query handler."""
        self.handlers[query_type] = handler
        logger.info(f"Query handler registered: {query_type}")
    
    def add_middleware(self, middleware: Callable):
        """Add middleware to query processing pipeline."""
        self.middleware.append(middleware)
    
    async def execute(self, query: Query) -> Any:
        """Execute query."""
        handler = self.handlers.get(query.query_type)
        if not handler:
            raise ValueError(f"No handler for query type: {query.query_type}")
        
        # Apply middleware
        context = {"query": query}
        for middleware in self.middleware:
            context = await middleware(context)
        
        # Execute handler
        result = await handler(query)
        
        return result

class EventProjector:
    """Event projector for updating read models."""
    
    def __init__(self, event_store: EventStore):
        self.event_store = event_store
        self.read_models: Dict[str, ReadModel] = {}
        self.projections: Dict[str, List[Callable]] = defaultdict(list)
    
    def register_read_model(self, name: str, read_model: ReadModel):
        """Register read model."""
        self.read_models[name] = read_model
        logger.info(f"Read model registered: {name}")
    
    def register_projection(self, event_type: str, projection_handler: Callable):
        """Register event projection."""
        self.projections[event_type].append(projection_handler)
    
    async def project_events(self, events: List[DomainEvent]):
        """Project events to read models."""
        for event in events:
            # Apply to all registered read models
            for read_model in self.read_models.values():
                await read_model.apply(event)
                read_model.set_version(event.metadata.sequence_number)
            
            # Apply specific projections
            event_type = event.metadata.event_type
            if event_type in self.projections:
                for projection in self.projections[event_type]:
                    await projection(event)
        
        logger.debug(f"Projected {len(events)} events to read models")
    
    async def rebuild_read_models(self, aggregate_id: Optional[str] = None):
        """Rebuild read models from event history."""
        if aggregate_id:
            events = await self.event_store.get_events(aggregate_id)
        else:
            # Get all events
            events = []
            for aggregate_events in self.event_store.events.values():
                events.extend(aggregate_events)
            events.sort(key=lambda e: e.metadata.timestamp)
        
        # Reset read models
        for read_model in self.read_models.values():
            read_model.version = 0
        
        # Project events
        await self.project_events(events)
        
        logger.info(f"Rebuilt read models from {len(events)} events")

# Global event sourcing components
event_store = EventStore()
command_bus = CommandBus()
query_bus = QueryBus()
event_projector = EventProjector(event_store)