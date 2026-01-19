# app/infrastructure/realtime_ontology_event_bus.py
"""
Real-Time Ontology Event Bus
Enhanced event bus with Kafka integration, schema validation, and backpressure handling

Key features:
- Kafka integration for reliable event streaming
- Schema validation and evolution
- Priority-based event routing
- Backpressure handling and flow control
- Event replay and recovery capabilities
"""

import asyncio
import logging
import json
import time
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import uuid
import aiokafka
from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from aiokafka.errors import KafkaError, KafkaConnectionError

from app.knowledge.ontology_models import OntologyUpdate, UpdateType, UpdatePriority
from app.core.config import settings

logger = logging.getLogger(__name__)

class EventType(str, Enum):
    """Real-time ontology event types"""
    ONTOLOGY_UPDATE = "ontology.update"
    FEATURE_DISCOVERED = "ontology.feature.discovered"
    SCHEMA_CHANGE = "ontology.schema.change"
    VALIDATION_REQUIRED = "ontology.validation.required"
    VALIDATION_COMPLETE = "ontology.validation.complete"
    UPDATE_APPLIED = "ontology.update.applied"
    UPDATE_FAILED = "ontology.update.failed"
    CONSISTENCY_CHECK = "ontology.consistency.check"
    ROLLBACK_REQUIRED = "ontology.rollback.required"

class EventPriority(str, Enum):
    """Event priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"

class BackpressureStrategy(Enum):
    """Backpressure handling strategies"""
    DROP_OLDEST = "drop_oldest"
    DROP_NEWEST = "drop_newest"
    BUFFER = "buffer"
    THROTTLE = "throttle"

@dataclass
class OntologyEvent:
    """Standardized ontology event structure"""
    id: str
    event_type: EventType
    priority: EventPriority
    data: Dict[str, Any]
    source: str
    timestamp: datetime
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    max_retries: int = 3
    
    def __post_init__(self):
        """Generate ID if not provided"""
        if not self.id:
            self.id = str(uuid.uuid4())

@dataclass
class EventSchema:
    """Event schema definition"""
    event_type: str
    version: str
    required_fields: List[str]
    optional_fields: List[str]
    validation_rules: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class EventSubscription:
    """Event subscription configuration"""
    id: str
    event_types: List[EventType]
    priority_filter: Optional[EventPriority] = None
    callback: Callable[[OntologyEvent], None]
    filter_conditions: Dict[str, Any] = field(default_factory=dict)
    active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)

class EventValidationError(Exception):
    """Event validation error"""
    pass

class RealTimeOntologyEventBus:
    """
    Enhanced event bus for real-time ontology updates
    Supports Kafka integration, schema validation, and intelligent routing
    """
    
    def __init__(
        self,
        kafka_bootstrap_servers: List[str] = None,
        kafka_topic: str = "ontology-events",
        max_buffer_size: int = 10000,
        backpressure_strategy: BackpressureStrategy = BackpressureStrategy.BUFFER,
        enable_replay: bool = True,
        schema_registry_enabled: bool = True
    ):
        # Kafka configuration
        self.kafka_bootstrap_servers = kafka_bootstrap_servers or ["localhost:9092"]
        self.kafka_topic = kafka_topic
        
        # Event handling
        self.max_buffer_size = max_buffer_size
        self.backpressure_strategy = backpressure_strategy
        self.enable_replay = enable_replay
        self.schema_registry_enabled = schema_registry_enabled
        
        # Event processing
        self.event_buffer: asyncio.Queue = asyncio.Queue(maxsize=max_buffer_size)
        self.priority_queues: Dict[EventPriority, asyncio.Queue] = {
            EventPriority.CRITICAL: asyncio.Queue(maxsize=1000),
            EventPriority.HIGH: asyncio.Queue(maxsize=2000),
            EventPriority.NORMAL: asyncio.Queue(maxsize=3000),
            EventPriority.LOW: asyncio.Queue(maxsize=4000)
        }
        
        # Subscriptions
        self.subscriptions: Dict[str, EventSubscription] = {}
        self.event_handlers: Dict[EventType, List[str]] = {}
        
        # Schema registry
        self.schemas: Dict[str, EventSchema] = {}
        
        # Kafka components
        self.producer: Optional[AIOKafkaProducer] = None
        self.consumer: Optional[AIOKafkaConsumer] = None
        
        # Processing state
        self._running = False
        self._processing_task: Optional[asyncio.Task] = None
        self._kafka_task: Optional[asyncio.Task] = None
        
        # Metrics
        self.metrics = {
            "events_published": 0,
            "events_processed": 0,
            "events_failed": 0,
            "buffer_full_count": 0,
            "backpressure_activated": 0,
            "schema_validation_failures": 0,
            "average_processing_time_ms": 0.0
        }
        
        logger.info("RealTimeOntologyEventBus initialized")
    
    async def initialize(self) -> bool:
        """Initialize event bus and Kafka components"""
        try:
            # Initialize Kafka producer
            self.producer = AIOKafkaProducer(
                bootstrap_servers=self.kafka_bootstrap_servers,
                value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',
                retries=3,
                retry_backoff_ms=100,
                request_timeout_ms=30000,
                compression_type='gzip'
            )
            
            # Initialize Kafka consumer for replay
            if self.enable_replay:
                self.consumer = AIOKafkaConsumer(
                    self.kafka_topic,
                    bootstrap_servers=self.kafka_bootstrap_servers,
                    group_id="ontology-event-bus",
                    auto_offset_reset='earliest',
                    value_deserializer=lambda v: json.loads(v.decode('utf-8'))
                )
            
            # Register default schemas
            await self._register_default_schemas()
            
            # Start processing
            self._running = True
            self._processing_task = asyncio.create_task(self._process_events())
            self._kafka_task = asyncio.create_task(self._kafka_consumer_loop())
            
            logger.info("RealTimeOntologyEventBus initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize RealTimeOntologyEventBus: {e}")
            return False
    
    async def shutdown(self):
        """Shutdown event bus gracefully"""
        self._running = False
        
        if self._processing_task:
            self._processing_task.cancel()
        
        if self._kafka_task:
            self._kafka_task.cancel()
        
        if self.producer:
            await self.producer.stop()
        
        if self.consumer:
            await self.consumer.stop()
        
        logger.info("RealTimeOntologyEventBus shutdown complete")
    
    async def publish_event(
        self,
        event_type: EventType,
        data: Dict[str, Any],
        source: str = "system",
        priority: EventPriority = EventPriority.NORMAL,
        correlation_id: Optional[str] = None,
        causation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Publish event to the event bus"""
        try:
            # Create event
            event = OntologyEvent(
                id=str(uuid.uuid4()),
                event_type=event_type,
                priority=priority,
                data=data,
                source=source,
                timestamp=datetime.utcnow(),
                correlation_id=correlation_id,
                causation_id=causation_id,
                metadata=metadata or {}
            )
            
            # Validate event schema
            if self.schema_registry_enabled:
                await self._validate_event(event)
            
            # Handle backpressure
            if self._should_apply_backpressure(priority):
                await self._handle_backpressure(event)
            else:
                # Add to appropriate priority queue
                await self._queue_event(event)
            
            # Publish to Kafka
            await self._publish_to_kafka(event)
            
            self.metrics["events_published"] += 1
            return True
            
        except Exception as e:
            logger.error(f"Failed to publish event: {e}")
            self.metrics["events_failed"] += 1
            return False
    
    async def publish_ontology_update(
        self,
        update: OntologyUpdate,
        source: str = "system"
    ) -> bool:
        """Publish ontology update event"""
        return await self.publish_event(
            event_type=EventType.ONTOLOGY_UPDATE,
            data=update.to_dict(),
            source=source,
            priority=self._map_update_priority(update.priority),
            correlation_id=update.id,
            metadata={"update_type": update.update_type.value}
        )
    
    async def subscribe(
        self,
        event_types: List[EventType],
        callback: Callable[[OntologyEvent], None],
        priority_filter: Optional[EventPriority] = None,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> str:
        """Subscribe to events"""
        subscription_id = str(uuid.uuid4())
        
        subscription = EventSubscription(
            id=subscription_id,
            event_types=event_types,
            callback=callback,
            priority_filter=priority_filter,
            filter_conditions=filter_conditions or {}
        )
        
        self.subscriptions[subscription_id] = subscription
        
        # Update event handlers mapping
        for event_type in event_types:
            if event_type not in self.event_handlers:
                self.event_handlers[event_type] = []
            self.event_handlers[event_type].append(subscription_id)
        
        logger.info(f"Subscription {subscription_id} created for events: {[et.value for et in event_types]}")
        return subscription_id
    
    async def unsubscribe(self, subscription_id: str) -> bool:
        """Unsubscribe from events"""
        if subscription_id in self.subscriptions:
            subscription = self.subscriptions[subscription_id]
            subscription.active = False
            
            # Remove from event handlers
            for event_type in subscription.event_types:
                if event_type in self.event_handlers:
                    self.event_handlers[event_type].remove(subscription_id)
            
            del self.subscriptions[subscription_id]
            logger.info(f"Subscription {subscription_id} removed")
            return True
        
        return False
    
    async def _register_default_schemas(self):
        """Register default event schemas"""
        # Ontology update schema
        self.schemas[EventType.ONTOLOGY_UPDATE.value] = EventSchema(
            event_type=EventType.ONTOLOGY_UPDATE.value,
            version="1.0",
            required_fields=["id", "update_type", "entities", "relationships"],
            optional_fields=["discovered_features", "schema_changes", "validation_rules"],
            validation_rules={
                "id": {"type": "string", "required": True},
                "update_type": {"type": "string", "required": True, "enum": [t.value for t in UpdateType]},
                "confidence": {"type": "number", "min": 0.0, "max": 1.0}
            }
        )
        
        # Feature discovery schema
        self.schemas[EventType.FEATURE_DISCOVERED.value] = EventSchema(
            event_type=EventType.FEATURE_DISCOVERED.value,
            version="1.0",
            required_fields=["id", "name", "feature_type", "confidence"],
            optional_fields=["description", "source_data", "related_entities"],
            validation_rules={
                "confidence": {"type": "number", "min": 0.0, "max": 1.0},
                "feature_type": {"type": "string", "enum": ["entity", "relationship", "property"]}
            }
        )
    
    async def _validate_event(self, event: OntologyEvent):
        """Validate event against schema"""
        schema = self.schemas.get(event.event_type.value)
        if not schema:
            logger.warning(f"No schema found for event type: {event.event_type.value}")
            return
        
        # Validate required fields
        for field in schema.required_fields:
            if field not in event.data:
                raise EventValidationError(f"Required field '{field}' missing from event {event.id}")
        
        # Apply validation rules
        for field, rule in schema.validation_rules.items():
            if field in event.data:
                value = event.data[field]
                
                if rule.get("type") == "number":
                    try:
                        num_value = float(value)
                        if "min" in rule and num_value < rule["min"]:
                            raise EventValidationError(f"Field '{field}' value {num_value} below minimum {rule['min']}")
                        if "max" in rule and num_value > rule["max"]:
                            raise EventValidationError(f"Field '{field}' value {num_value} above maximum {rule['max']}")
                    except (ValueError, TypeError):
                        raise EventValidationError(f"Field '{field}' must be a number")
                
                if "enum" in rule and value not in rule["enum"]:
                    raise EventValidationError(f"Field '{field}' value '{value}' not in allowed enum: {rule['enum']}")
    
    async def _queue_event(self, event: OntologyEvent):
        """Queue event based on priority"""
        queue = self.priority_queues[event.priority]
        
        try:
            await queue.put(event)
        except asyncio.QueueFull:
            # Handle queue full based on backpressure strategy
            await self._handle_queue_full(queue, event)
    
    async def _handle_backpressure(self, event: OntologyEvent):
        """Handle backpressure scenarios"""
        self.metrics["backpressure_activated"] += 1
        
        if self.backpressure_strategy == BackpressureStrategy.DROP_OLDEST:
            # Drop oldest event from the lowest priority queue
            lowest_queue = self.priority_queues[EventPriority.LOW]
            if not lowest_queue.empty():
                await lowest_queue.get()
                await self._queue_event(event)
        
        elif self.backpressure_strategy == BackpressureStrategy.DROP_NEWEST:
            # Drop the new event
            logger.warning(f"Dropping event {event.id} due to backpressure")
            return
        
        elif self.backpressure_strategy == BackpressureStrategy.THROTTLE:
            # Throttle by waiting
            await asyncio.sleep(0.1)
            await self._queue_event(event)
        
        elif self.backpressure_strategy == BackpressureStrategy.BUFFER:
            # Try to buffer by waiting for space
            timeout = 5.0
            try:
                await asyncio.wait_for(self._queue_event(event), timeout=timeout)
            except asyncio.TimeoutError:
                logger.warning(f"Event {event.id} timeout due to backpressure")
    
    async def _handle_queue_full(self, queue: asyncio.Queue, event: OntologyEvent):
        """Handle full queue scenario"""
        self.metrics["buffer_full_count"] += 1
        
        if self.backpressure_strategy == BackpressureStrategy.DROP_OLDEST:
            try:
                await queue.get_nowait()
                await queue.put_nowait(event)
            except asyncio.QueueEmpty:
                pass
        
        elif self.backpressure_strategy == BackpressureStrategy.DROP_NEWEST:
            logger.warning(f"Dropping event {event.id} - queue full")
        
        elif self.backpressure_strategy in [BackpressureStrategy.BUFFER, BackpressureStrategy.THROTTLE]:
            # Wait for space with timeout
            try:
                await asyncio.wait_for(queue.put(event), timeout=1.0)
            except asyncio.TimeoutError:
                logger.warning(f"Event {event.id} timeout - queue full")
    
    async def _publish_to_kafka(self, event: OntologyEvent):
        """Publish event to Kafka"""
        if not self.producer:
            return
        
        try:
            event_data = {
                "id": event.id,
                "event_type": event.event_type.value,
                "priority": event.priority.value,
                "data": event.data,
                "source": event.source,
                "timestamp": event.timestamp.isoformat(),
                "correlation_id": event.correlation_id,
                "causation_id": event.causation_id,
                "metadata": event.metadata
            }
            
            await self.producer.send_and_wait(
                topic=self.kafka_topic,
                value=event_data,
                key=event.event_type.value
            )
            
        except Exception as e:
            logger.error(f"Failed to publish event {event.id} to Kafka: {e}")
    
    async def _process_events(self):
        """Process events from priority queues"""
        while self._running:
            try:
                # Get events from priority queues (high to low)
                event = await self._get_next_event()
                if event:
                    await self._process_single_event(event)
                else:
                    await asyncio.sleep(0.01)  # Small delay when no events
                
            except Exception as e:
                logger.error(f"Error processing events: {e}")
                await asyncio.sleep(1)
    
    async def _get_next_event(self) -> Optional[OntologyEvent]:
        """Get next event from priority queues"""
        # Check queues in priority order
        priorities = [EventPriority.CRITICAL, EventPriority.HIGH, EventPriority.NORMAL, EventPriority.LOW]
        
        for priority in priorities:
            queue = self.priority_queues[priority]
            try:
                return queue.get_nowait()
            except asyncio.QueueEmpty:
                continue
        
        return None
    
    async def _process_single_event(self, event: OntologyEvent):
        """Process single event and notify subscribers"""
        start_time = time.time()
        
        try:
            # Get relevant subscriptions
            relevant_subscriptions = self._get_relevant_subscriptions(event)
            
            # Notify subscribers
            tasks = []
            for subscription_id in relevant_subscriptions:
                subscription = self.subscriptions.get(subscription_id)
                if subscription and subscription.active:
                    # Apply filter conditions
                    if self._matches_filter(event, subscription.filter_conditions):
                        task = asyncio.create_task(self._notify_subscriber(subscription, event))
                        tasks.append(task)
            
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            
            self.metrics["events_processed"] += 1
            
        except Exception as e:
            logger.error(f"Error processing event {event.id}: {e}")
            self.metrics["events_failed"] += 1
        
        finally:
            # Update processing time
            processing_time = (time.time() - start_time) * 1000
            self.metrics["average_processing_time_ms"] = (
                (self.metrics["average_processing_time_ms"] * (self.metrics["events_processed"] - 1) + processing_time)
                / self.metrics["events_processed"]
            )
    
    def _get_relevant_subscriptions(self, event: OntologyEvent) -> List[str]:
        """Get subscriptions relevant for this event"""
        relevant = []
        
        subscription_ids = self.event_handlers.get(event.event_type, [])
        for sub_id in subscription_ids:
            subscription = self.subscriptions.get(sub_id)
            if subscription and subscription.active:
                # Check priority filter
                if subscription.priority_filter and event.priority != subscription.priority_filter:
                    continue
                relevant.append(sub_id)
        
        return relevant
    
    def _matches_filter(self, event: OntologyEvent, filter_conditions: Dict[str, Any]) -> bool:
        """Check if event matches filter conditions"""
        if not filter_conditions:
            return True
        
        # Simple key-value matching for now
        for key, value in filter_conditions.items():
            if key == "source" and event.source != value:
                return False
            elif key in event.data and event.data[key] != value:
                return False
        
        return True
    
    async def _notify_subscriber(self, subscription: EventSubscription, event: OntologyEvent):
        """Notify subscriber with event"""
        try:
            if asyncio.iscoroutinefunction(subscription.callback):
                await subscription.callback(event)
            else:
                subscription.callback(event)
        except Exception as e:
            logger.error(f"Error notifying subscriber {subscription.id}: {e}")
    
    async def _kafka_consumer_loop(self):
        """Kafka consumer loop for event replay"""
        if not self.consumer:
            return
        
        try:
            await self.consumer.start()
            logger.info("Kafka consumer started")
            
            async for message in self.consumer:
                try:
                    # Process replayed events
                    event_data = message.value
                    event = OntologyEvent(
                        id=event_data["id"],
                        event_type=EventType(event_data["event_type"]),
                        priority=EventPriority(event_data["priority"]),
                        data=event_data["data"],
                        source=event_data["source"],
                        timestamp=datetime.fromisoformat(event_data["timestamp"]),
                        correlation_id=event_data.get("correlation_id"),
                        causation_id=event_data.get("causation_id"),
                        metadata=event_data.get("metadata", {})
                    )
                    
                    # Process replayed event
                    await self._process_single_event(event)
                    
                except Exception as e:
                    logger.error(f"Error processing Kafka message: {e}")
        
        except Exception as e:
            logger.error(f"Kafka consumer error: {e}")
    
    def _map_update_priority(self, update_priority: UpdatePriority) -> EventPriority:
        """Map UpdatePriority to EventPriority"""
        mapping = {
            UpdatePriority.CRITICAL: EventPriority.CRITICAL,
            UpdatePriority.HIGH: EventPriority.HIGH,
            UpdatePriority.NORMAL: EventPriority.NORMAL,
            UpdatePriority.LOW: EventPriority.LOW
        }
        return mapping.get(update_priority, EventPriority.NORMAL)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics"""
        return {
            **self.metrics,
            "queue_sizes": {
                priority.value: queue.qsize()
                for priority, queue in self.priority_queues.items()
            },
            "active_subscriptions": len([s for s in self.subscriptions.values() if s.active]),
            "registered_schemas": len(self.schemas),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """Get detailed queue status"""
        return {
            "buffer_size": self.event_buffer.qsize(),
            "max_buffer_size": self.max_buffer_size,
            "priority_queues": {
                priority.value: {
                    "size": queue.qsize(),
                    "max_size": queue._maxsize if hasattr(queue, '_maxsize') else 'unlimited'
                }
                for priority, queue in self.priority_queues.items()
            },
            "backpressure_activated": self.metrics["backpressure_activated"],
            "events_processed_per_second": self.metrics["events_processed"] / max(1, time.time() - getattr(self, '_start_time', time.time()))
        }

# Global event bus instance
realtime_ontology_event_bus = RealTimeOntologyEventBus()