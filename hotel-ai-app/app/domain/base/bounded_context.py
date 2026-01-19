# app/domain/base/bounded_context.py
"""
Bounded Context - Domain-Driven Design Foundation
Implements bounded contexts for hotel business domains with proper isolation and consistency
"""

import logging
from typing import Dict, Any, List, Optional
from abc import ABC, abstractmethod
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)

class BoundedContextName(Enum):
    RESERVATION = "reservation"
    ROOM_MANAGEMENT = "room_management"
    GUEST_EXPERIENCE = "guest_experience"
    REVENUE_MANAGEMENT = "revenue_management"
    OPERATIONAL_EXCELLENCE = "operational_excellence"

@dataclass
class DomainEvent:
    """Domain event for bounded context communication"""
    event_id: str
    context_name: str
    aggregate_id: str
    event_type: str
    event_data: Dict[str, Any]
    occurred_at: datetime
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None

@dataclass
class AggregateRoot:
    """Base class for domain aggregates"""
    aggregate_id: str
    version: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    uncommitted_events: List[DomainEvent] = field(default_factory=list)
    
    def add_domain_event(self, event_type: str, event_data: Dict[str, Any]):
        """Add domain event to aggregate"""
        event = DomainEvent(
            event_id=f"{self.aggregate_id}_{len(self.uncommitted_events)}_{datetime.utcnow().timestamp()}",
            context_name=self.__class__.__module__.split('.')[-1],
            aggregate_id=self.aggregate_id,
            event_type=event_type,
            event_data=event_data,
            occurred_at=datetime.utcnow()
        )
        self.uncommitted_events.append(event)
    
    def mark_changes_committed(self):
        """Mark changes as committed and clear uncommitted events"""
        self.version += 1
        self.updated_at = datetime.utcnow()
        self.uncommitted_events.clear()

class BoundedContext(ABC):
    """Abstract base for bounded contexts"""
    
    def __init__(self, name: str):
        self.name = name
        self.aggregates = {}
        self.event_bus = None
    
    @abstractmethod
    async def get_aggregate(self, aggregate_id: str) -> Optional[AggregateRoot]:
        """Get aggregate by ID"""
        pass
    
    @abstractmethod
    async def save_aggregate(self, aggregate: AggregateRoot) -> bool:
        """Save aggregate to persistence"""
        pass
    
    @abstractmethod
    async def publish_events(self, events: List[DomainEvent]) -> bool:
        """Publish domain events"""
        pass
    
    async def load_aggregate(self, aggregate_id: str, aggregate_class: type) -> Optional[AggregateRoot]:
        """Load aggregate from persistence"""
        try:
            aggregate = await self.get_aggregate(aggregate_id)
            if not aggregate:
                return None
            
            # Load events and rebuild aggregate state
            aggregate_events = await self._get_aggregate_events(aggregate_id)
            for event in aggregate_events:
                self._apply_event_to_aggregate(aggregate, event)
            
            aggregate.mark_changes_committed()
            return aggregate
            
        except Exception as e:
            logger.error(f"Failed to load aggregate {aggregate_id}: {str(e)}")
            return None
    
    async def _get_aggregate_events(self, aggregate_id: str) -> List[DomainEvent]:
        """Get all events for aggregate from persistence"""
        # This would integrate with event store
        return []
    
    def _apply_event_to_aggregate(self, aggregate: AggregateRoot, event: DomainEvent):
        """Apply event to aggregate state"""
        # This would use reflection to call appropriate method
        handler_method = f"apply_{event.event_type.lower()}"
        if hasattr(aggregate, handler_method):
            method = getattr(aggregate, handler_method)
            method(event.event_data)
        else:
            logger.warning(f"No handler for event type {event.event_type} on {aggregate.__class__.__name__}")

class Repository(ABC):
    """Abstract repository for bounded context"""
    
    def __init__(self, bounded_context: BoundedContext):
        self.bounded_context = bounded_context
    
    @abstractmethod
    async def get_by_id(self, aggregate_id: str) -> Optional[AggregateRoot]:
        """Get aggregate by ID"""
        pass
    
    @abstractmethod
    async def save(self, aggregate: AggregateRoot) -> bool:
        """Save aggregate"""
        pass
    
    @abstractmethod
    async def find_by_criteria(self, criteria: Dict[str, Any]) -> List[AggregateRoot]:
        """Find aggregates by criteria"""
        pass
    
    async def commit_events(self, aggregate: AggregateRoot) -> bool:
        """Commit events and publish them"""
        try:
            # Save aggregate
            save_success = await self.save(aggregate)
            if not save_success:
                return False
            
            # Publish events
            events_to_publish = aggregate.uncommitted_events.copy()
            await self.bounded_context.publish_events(events_to_publish)
            
            # Mark changes as committed
            aggregate.mark_changes_committed()
            
            logger.info(f"Committed {len(events_to_publish)} events for aggregate {aggregate.aggregate_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to commit events for aggregate {aggregate.aggregate_id}: {str(e)}")
            return False

class DomainService(ABC):
    """Abstract base for domain services"""
    
    def __init__(self, bounded_context: BoundedContext, repository: Repository):
        self.bounded_context = bounded_context
        self.repository = repository
    
    async def execute_command(self, command: Any) -> Optional[Any]:
        """Execute domain command and return result"""
        try:
            # Validate command
            validation_result = await self.validate_command(command)
            if not validation_result.is_valid:
                raise ValueError(validation_result.error)
            
            # Load aggregate
            aggregate_id = getattr(command, 'aggregate_id', None)
            if not aggregate_id:
                raise ValueError("Command must include aggregate_id")
            
            aggregate = await self.bounded_context.load_aggregate(aggregate_id, self.get_aggregate_class())
            if not aggregate:
                raise ValueError(f"Aggregate {aggregate_id} not found")
            
            # Execute command logic
            result = await self.execute_command_logic(aggregate, command)
            
            # Commit changes
            await self.repository.commit_events(aggregate)
            
            return result
            
        except Exception as e:
            logger.error(f"Command execution failed: {str(e)}")
            raise
    
    @abstractmethod
    async def validate_command(self, command: Any) -> Any:
        """Validate command before execution"""
        pass
    
    @abstractmethod
    async def execute_command_logic(self, aggregate: AggregateRoot, command: Any) -> Any:
        """Execute the actual command logic"""
        pass
    
    @abstractmethod
    def get_aggregate_class(self) -> type:
        """Get the aggregate class for this service"""
        pass

class EventStore(ABC):
    """Abstract event store for domain events"""
    
    @abstractmethod
    async def save_events(self, events: List[DomainEvent]) -> bool:
        """Save domain events"""
        pass
    
    @abstractmethod
    async def get_events(self, aggregate_id: str, from_version: int = 0) -> List[DomainEvent]:
        """Get events for aggregate"""
        pass
    
    @abstractmethod
    async def get_all_events(self, context_name: str, from_timestamp: Optional[datetime] = None) -> List[DomainEvent]:
        """Get all events for context"""
        pass

class CommandResult:
    """Result of command execution"""
    
    def __init__(self, is_valid: bool = True, error: str = None, data: Any = None):
        self.is_valid = is_valid
        self.error = error
        self.data = data

class EventBus(ABC):
    """Abstract event bus for domain events"""
    
    @abstractmethod
    async def publish(self, event: DomainEvent) -> bool:
        """Publish single domain event"""
        pass
    
    @abstractmethod
    async def publish_batch(self, events: List[DomainEvent]) -> bool:
        """Publish multiple domain events"""
        pass