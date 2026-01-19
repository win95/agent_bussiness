"""
Event Bus Integration with Streaming Capabilities

Enhanced event-driven architecture with streaming, sagas, and advanced routing.
"""

from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime, timedelta
import asyncio
import json
import uuid
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict
import aiokafka
import aio_pika
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class EventPriority(Enum):
    """Event priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"

class EventStatus(Enum):
    """Event processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRY = "retry"

class SagaStatus(Enum):
    """Saga execution status."""
    STARTED = "started"
    COMPENSATING = "compensating"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class Event:
    """Event message structure."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: str = ""
    source: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    priority: EventPriority = EventPriority.NORMAL
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    delay_until: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    status: EventStatus = EventStatus.PENDING
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "id": self.id,
            "type": self.type,
            "source": self.source,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority.value,
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "delay_until": self.delay_until.isoformat() if self.delay_until else None,
            "metadata": self.metadata,
            "status": self.status.value
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Event":
        """Create event from dictionary."""
        event = cls()
        event.id = data["id"]
        event.type = data["type"]
        event.source = data["source"]
        event.data = data["data"]
        event.timestamp = datetime.fromisoformat(data["timestamp"])
        event.priority = EventPriority(data["priority"])
        event.correlation_id = data.get("correlation_id")
        event.causation_id = data.get("causation_id")
        event.retry_count = data.get("retry_count", 0)
        event.max_retries = data.get("max_retries", 3)
        event.delay_until = datetime.fromisoformat(data["delay_until"]) if data.get("delay_until") else None
        event.metadata = data.get("metadata", {})
        event.status = EventStatus(data.get("status", "pending"))
        return event

@dataclass
class SagaStep:
    """Saga step definition."""
    name: str
    action: Callable
    compensation: Optional[Callable] = None
    retry_count: int = 0
    max_retries: int = 3
    timeout: int = 30

@dataclass
class Saga:
    """Saga workflow definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    steps: List[SagaStep] = field(default_factory=list)
    correlation_id: Optional[str] = None
    status: SagaStatus = SagaStatus.STARTED
    current_step: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    compensation_data: Dict[str, Any] = field(default_factory=dict)

class EventRouter:
    """Event routing and filtering."""
    
    def __init__(self):
        self.routes: Dict[str, List[Callable]] = defaultdict(list)
        self.global_filters: List[Callable] = []
        self.priority_queues: Dict[EventPriority, asyncio.Queue] = {
            priority: asyncio.Queue() for priority in EventPriority
        }
    
    def subscribe(self, event_type: str, handler: Callable):
        """Subscribe to event type."""
        self.routes[event_type].append(handler)
        logger.info(f"Subscribed handler for event type: {event_type}")
    
    def unsubscribe(self, event_type: str, handler: Callable):
        """Unsubscribe from event type."""
        if event_type in self.routes:
            try:
                self.routes[event_type].remove(handler)
                logger.info(f"Unsubscribed handler for event type: {event_type}")
            except ValueError:
                pass
    
    def add_global_filter(self, filter_func: Callable):
        """Add global event filter."""
        self.global_filters.append(filter_func)
    
    async def route_event(self, event: Event) -> List[Callable]:
        """Route event to appropriate handlers."""
        handlers = []
        
        # Apply global filters
        for filter_func in self.global_filters:
            if not await filter_func(event):
                return handlers
        
        # Find handlers for event type
        if event.type in self.routes:
            handlers.extend(self.routes[event.type])
        
        # Add wildcard handlers
        if "*" in self.routes:
            handlers.extend(self.routes["*"])
        
        return handlers
    
    async def enqueue_event(self, event: Event):
        """Enqueue event in priority queue."""
        await self.priority_queues[event.priority].put(event)

class EventStore:
    """Event persistence and replay."""
    
    def __init__(self, storage_type: str = "memory"):
        self.storage_type = storage_type
        self.events: List[Event] = []
        self.snapshots: Dict[str, Dict[str, Any]] = {}
    
    async def save_event(self, event: Event):
        """Save event to storage."""
        if self.storage_type == "memory":
            self.events.append(event)
        # Could add database storage here
        
        logger.debug(f"Event saved: {event.id}")
    
    async def get_events(
        self,
        event_type: Optional[str] = None,
        source: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: Optional[int] = None
    ) -> List[Event]:
        """Get events with filtering."""
        events = self.events
        
        # Apply filters
        if event_type:
            events = [e for e in events if e.type == event_type]
        
        if source:
            events = [e for e in events if e.source == source]
        
        if from_date:
            events = [e for e in events if e.timestamp >= from_date]
        
        if to_date:
            events = [e for e in events if e.timestamp <= to_date]
        
        # Sort by timestamp
        events.sort(key=lambda e: e.timestamp)
        
        # Apply limit
        if limit:
            events = events[:limit]
        
        return events
    
    async def create_snapshot(self, aggregate_id: str, data: Dict[str, Any]):
        """Create aggregate snapshot."""
        self.snapshots[aggregate_id] = {
            "data": data,
            "timestamp": datetime.utcnow(),
            "event_count": len([
                e for e in self.events
                if e.data.get("aggregate_id") == aggregate_id
            ])
        }
    
    async def get_snapshot(self, aggregate_id: str) -> Optional[Dict[str, Any]]:
        """Get aggregate snapshot."""
        return self.snapshots.get(aggregate_id)

class EnhancedEventBus:
    """Enhanced event bus with streaming and sagas."""
    
    def __init__(self):
        self.router = EventRouter()
        self.store = EventStore()
        self.sagas: Dict[str, Saga] = {}
        self.running = False
        self.processor_tasks: List[asyncio.Task] = []
        self.retry_queue = asyncio.Queue()
        self.dead_letter_queue = asyncio.Queue()
        self.metrics: Dict[str, Any] = {
            "events_processed": 0,
            "events_failed": 0,
            "sagas_completed": 0,
            "sagas_failed": 0
        }
        
        # Streaming configuration
        self.kafka_producer: Optional[aiokafka.AIOKafkaProducer] = None
        self.rabbitmq_connection: Optional[aio_pika.Connection] = None
        self.rabbitmq_channel: Optional[aio_pika.Channel] = None
        
        # Thread pool for heavy processing
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def start(self):
        """Start event bus."""
        self.running = True
        
        # Start processor tasks
        for priority in EventPriority:
            task = asyncio.create_task(self._process_events(priority))
            self.processor_tasks.append(task)
        
        # Start retry processor
        retry_task = asyncio.create_task(self._process_retries())
        self.processor_tasks.append(retry_task)
        
        # Start dead letter processor
        dlq_task = asyncio.create_task(self._process_dead_letters())
        self.processor_tasks.append(dlq_task)
        
        # Initialize streaming (optional)
        await self._initialize_streaming()
        
        logger.info("Enhanced event bus started")
    
    async def stop(self):
        """Stop event bus."""
        self.running = False
        
        # Cancel processor tasks
        for task in self.processor_tasks:
            task.cancel()
        
        # Close streaming connections
        await self._close_streaming()
        
        # Close thread pool
        self.executor.shutdown(wait=True)
        
        logger.info("Enhanced event bus stopped")
    
    async def _initialize_streaming(self):
        """Initialize streaming connections."""
        # Kafka setup (optional)
        try:
            self.kafka_producer = aiokafka.AIOKafkaProducer(
                bootstrap_servers='localhost:9092',
                value_serializer=lambda v: json.dumps(v).encode()
            )
            await self.kafka_producer.start()
            logger.info("Kafka producer initialized")
        except Exception as e:
            logger.warning(f"Kafka initialization failed: {e}")
        
        # RabbitMQ setup (optional)
        try:
            self.rabbitmq_connection = await aio_pika.connect_robust(
                "amqp://guest:guest@localhost/"
            )
            self.rabbitmq_channel = await self.rabbitmq_connection.channel()
            await self.rabbitmq_channel.declare_queue("events", durable=True)
            logger.info("RabbitMQ connection initialized")
        except Exception as e:
            logger.warning(f"RabbitMQ initialization failed: {e}")
    
    async def _close_streaming(self):
        """Close streaming connections."""
        if self.kafka_producer:
            await self.kafka_producer.stop()
        
        if self.rabbitmq_connection:
            await self.rabbitmq_connection.close()
    
    async def publish(self, event: Event, stream: bool = True):
        """Publish event."""
        # Save to store
        await self.store.save_event(event)
        
        # Route to handlers
        await self.router.enqueue_event(event)
        
        # Stream to external systems
        if stream:
            await self._stream_event(event)
        
        logger.info(f"Event published: {event.type} ({event.id})")
    
    async def _stream_event(self, event: Event):
        """Stream event to external systems."""
        event_data = event.to_dict()
        
        # Stream to Kafka
        if self.kafka_producer:
            try:
                await self.kafka_producer.send_and_wait(
                    f"events.{event.type}",
                    event_data
                )
            except Exception as e:
                logger.error(f"Kafka streaming failed: {e}")
        
        # Stream to RabbitMQ
        if self.rabbitmq_channel:
            try:
                await self.rabbitmq_channel.default_exchange.publish(
                    aio_pika.Message(
                        json.dumps(event_data).encode(),
                        content_type="application/json"
                    ),
                    routing_key="events"
                )
            except Exception as e:
                logger.error(f"RabbitMQ streaming failed: {e}")
    
    async def subscribe(self, event_type: str, handler: Callable):
        """Subscribe to event type."""
        self.router.subscribe(event_type, handler)
    
    async def unsubscribe(self, event_type: str, handler: Callable):
        """Unsubscribe from event type."""
        self.router.unsubscribe(event_type, handler)
    
    async def _process_events(self, priority: EventPriority):
        """Process events from priority queue."""
        queue = self.router.priority_queues[priority]
        
        while self.running:
            try:
                # Wait for event with timeout
                event = await asyncio.wait_for(queue.get(), timeout=1.0)
                
                # Check if delayed
                if event.delay_until and event.delay_until > datetime.utcnow():
                    await queue.put(event)  # Put back
                    await asyncio.sleep(0.1)
                    continue
                
                # Process event
                await self._handle_event(event)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing events: {e}")
    
    async def _handle_event(self, event: Event):
        """Handle single event."""
        try:
            event.status = EventStatus.PROCESSING
            handlers = await self.router.route_event(event)
            
            if handlers:
                # Execute handlers in parallel
                tasks = [self._execute_handler(handler, event) for handler in handlers]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Check for failures
                failures = [r for r in results if isinstance(r, Exception)]
                if failures:
                    await self._handle_event_failure(event, failures[0])
                else:
                    event.status = EventStatus.COMPLETED
                    self.metrics["events_processed"] += 1
            else:
                event.status = EventStatus.COMPLETED
                self.metrics["events_processed"] += 1
            
        except Exception as e:
            await self._handle_event_failure(event, e)
    
    async def _execute_handler(self, handler: Callable, event: Event):
        """Execute event handler."""
        if asyncio.iscoroutinefunction(handler):
            return await handler(event)
        else:
            # Run in thread pool for sync handlers
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(self.executor, handler, event)
    
    async def _handle_event_failure(self, event: Event, error: Exception):
        """Handle event processing failure."""
        logger.error(f"Event processing failed: {event.id} - {error}")
        
        event.retry_count += 1
        
        if event.retry_count <= event.max_retries:
            # Schedule retry with exponential backoff
            delay = timedelta(seconds=2 ** event.retry_count)
            event.delay_until = datetime.utcnow() + delay
            event.status = EventStatus.RETRY
            
            await self.retry_queue.put(event)
        else:
            # Move to dead letter queue
            event.status = EventStatus.FAILED
            await self.dead_letter_queue.put(event)
            self.metrics["events_failed"] += 1
    
    async def _process_retries(self):
        """Process retry queue."""
        while self.running:
            try:
                event = await asyncio.wait_for(self.retry_queue.get(), timeout=1.0)
                await self.router.enqueue_event(event)
                logger.info(f"Retrying event: {event.id}")
            except asyncio.TimeoutError:
                continue
    
    async def _process_dead_letters(self):
        """Process dead letter queue."""
        while self.running:
            try:
                event = await asyncio.wait_for(self.dead_letter_queue.get(), timeout=1.0)
                logger.error(f"Event moved to dead letter queue: {event.id}")
                # Could add dead letter handling here
            except asyncio.TimeoutError:
                continue
    
    async def start_saga(self, saga: Saga) -> str:
        """Start saga workflow."""
        self.sagas[saga.id] = saga
        asyncio.create_task(self._execute_saga(saga))
        logger.info(f"Saga started: {saga.name} ({saga.id})")
        return saga.id
    
    async def _execute_saga(self, saga: Saga):
        """Execute saga workflow."""
        try:
            for i, step in enumerate(saga.steps):
                saga.current_step = i
                saga.updated_at = datetime.utcnow()
                
                try:
                    # Execute step
                    result = await self._execute_saga_step(step)
                    saga.compensation_data[step.name] = result
                    
                except Exception as e:
                    logger.error(f"Saga step failed: {step.name} - {e}")
                    saga.status = SagaStatus.COMPENSATING
                    
                    # Execute compensations
                    await self._execute_compensations(saga, i)
                    self.metrics["sagas_failed"] += 1
                    return
            
            saga.status = SagaStatus.COMPLETED
            self.metrics["sagas_completed"] += 1
            logger.info(f"Saga completed: {saga.name}")
            
        except Exception as e:
            saga.status = SagaStatus.FAILED
            self.metrics["sagas_failed"] += 1
            logger.error(f"Saga failed: {saga.name} - {e}")
    
    async def _execute_saga_step(self, step: SagaStep) -> Any:
        """Execute single saga step."""
        if asyncio.iscoroutinefunction(step.action):
            return await asyncio.wait_for(
                step.action(),
                timeout=step.timeout
            )
        else:
            loop = asyncio.get_event_loop()
            return await asyncio.wait_for(
                loop.run_in_executor(self.executor, step.action),
                timeout=step.timeout
            )
    
    async def _execute_compensations(self, saga: Saga, failed_step: int):
        """Execute compensation actions."""
        # Execute compensations in reverse order
        for i in range(failed_step - 1, -1, -1):
            step = saga.steps[i]
            if step.compensation:
                try:
                    compensation_data = saga.compensation_data.get(step.name)
                    
                    if asyncio.iscoroutinefunction(step.compensation):
                        await step.compensation(compensation_data)
                    else:
                        loop = asyncio.get_event_loop()
                        await loop.run_in_executor(
                            self.executor,
                            step.compensation,
                            compensation_data
                        )
                    
                    logger.info(f"Compensation executed: {step.name}")
                    
                except Exception as e:
                    logger.error(f"Compensation failed: {step.name} - {e}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get event bus metrics."""
        return {
            **self.metrics,
            "active_sagas": len([s for s in self.sagas.values() if s.status in [SagaStatus.STARTED, SagaStatus.COMPENSATING]]),
            "queue_sizes": {
                priority.value: queue.qsize()
                for priority, queue in self.router.priority_queues.items()
            },
            "retry_queue_size": self.retry_queue.qsize(),
            "dead_letter_queue_size": self.dead_letter_queue.qsize()
        }

# Global enhanced event bus instance
enhanced_event_bus = EnhancedEventBus()