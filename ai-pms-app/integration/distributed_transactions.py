"""
Distributed Transaction Manager with Saga Orchestration

Advanced saga pattern implementation for managing distributed transactions across services.
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
import asyncio
import uuid
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class SagaState(Enum):
    """Saga execution states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPENSATING = "compensating"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"

class StepState(Enum):
    """Saga step execution states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATED = "compensated"

class TransactionType(Enum):
    """Transaction types."""
    RESERVATION_BOOKING = "reservation_booking"
    ROOM_ASSIGNMENT = "room_assignment"
    PAYMENT_PROCESSING = "payment_processing"
    STAFF_ASSIGNMENT = "staff_assignment"
    INVENTORY_UPDATE = "inventory_update"
    NOTIFICATION_SEND = "notification_send"

@dataclass
class SagaStep:
    """Saga step definition."""
    step_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    step_type: TransactionType = TransactionType.RESERVATION_BOOKING
    service: str = ""
    endpoint: str = ""
    method: str = "POST"
    payload: Dict[str, Any] = field(default_factory=dict)
    compensation_payload: Optional[Dict[str, Any]] = None
    timeout: int = 30
    retry_count: int = 3
    retry_delay: float = 1.0
    compensation_endpoint: Optional[str] = None
    compensation_method: str = "DELETE"
    state: StepState = StepState.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    response_data: Optional[Dict[str, Any]] = None

@dataclass
class SagaOrchestration:
    """Saga orchestration instance."""
    saga_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None
    user_id: Optional[str] = None
    state: SagaState = SagaState.PENDING
    steps: List[SagaStep] = field(default_factory=list)
    current_step_index: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    compensation_data: Dict[str, Any] = field(default_factory=dict)

class CompensationAction:
    """Compensation action definition."""
    
    def __init__(
        self,
        step_id: str,
        service: str,
        endpoint: str,
        method: str = "DELETE",
        payload: Optional[Dict[str, Any]] = None,
        timeout: int = 30
    ):
        self.step_id = step_id
        self.service = service
        self.endpoint = endpoint
        self.method = method
        self.payload = payload or {}
        self.timeout = timeout

class SagaOrchestrator:
    """Saga orchestrator for managing distributed transactions."""
    
    def __init__(self, service_mesh, event_bus):
        self.service_mesh = service_mesh
        self.event_bus = event_bus
        self.active_sagas: Dict[str, SagaOrchestration] = {}
        self.saga_templates: Dict[str, List[SagaStep]] = {}
        self.compensation_actions: Dict[str, List[CompensationAction]] = {}
        self.running = False
        self.orchestration_task: Optional[asyncio.Task] = None
        
        # Register default saga templates
        self._register_default_templates()
    
    def _register_default_templates(self):
        """Register default saga templates."""
        # Reservation booking saga
        reservation_steps = [
            SagaStep(
                name="check_availability",
                step_type=TransactionType.RESERVATION_BOOKING,
                service="operations",
                endpoint="/api/operations/check-availability",
                method="POST",
                timeout=10
            ),
            SagaStep(
                name="create_reservation",
                step_type=TransactionType.RESERVATION_BOOKING,
                service="operations",
                endpoint="/api/operations/reservations",
                method="POST",
                compensation_endpoint="/api/operations/reservations/{reservation_id}",
                compensation_method="DELETE",
                timeout=15
            ),
            SagaStep(
                name="assign_room",
                step_type=TransactionType.ROOM_ASSIGNMENT,
                service="operations",
                endpoint="/api/operations/room-assignments",
                method="POST",
                compensation_endpoint="/api/operations/room-assignments/{assignment_id}",
                compensation_method="DELETE",
                timeout=10
            ),
            SagaStep(
                name="process_payment",
                step_type=TransactionType.PAYMENT_PROCESSING,
                service="revenue-management",
                endpoint="/api/revenue/payments",
                method="POST",
                compensation_endpoint="/api/revenue/payments/{payment_id}/refund",
                compensation_method="POST",
                timeout=30
            ),
            SagaStep(
                name="send_confirmation",
                step_type=TransactionType.NOTIFICATION_SEND,
                service="guest-experience",
                endpoint="/api/guest/notifications",
                method="POST",
                timeout=10
            )
        ]
        
        self.saga_templates["reservation_booking"] = reservation_steps
    
    async def start_saga(
        self,
        template_name: str,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **step_payloads
    ) -> str:
        """Start a new saga orchestration."""
        if template_name not in self.saga_templates:
            raise ValueError(f"Unknown saga template: {template_name}")
        
        # Create saga orchestration
        saga = SagaOrchestration(
            name=template_name,
            description=f"Saga orchestration for {template_name}",
            correlation_id=correlation_id,
            user_id=user_id,
            metadata=metadata or {}
        )
        
        # Create steps from template
        template_steps = self.saga_templates[template_name]
        for step_template in template_steps:
            step = SagaStep(
                name=step_template.name,
                step_type=step_template.step_type,
                service=step_template.service,
                endpoint=step_template.endpoint,
                method=step_template.method,
                compensation_endpoint=step_template.compensation_endpoint,
                compensation_method=step_template.compensation_method,
                timeout=step_template.timeout,
                payload=step_payloads.get(step_template.name, step_template.payload)
            )
            saga.steps.append(step)
        
        # Store saga
        self.active_sagas[saga.saga_id] = saga
        
        # Start execution
        asyncio.create_task(self._execute_saga(saga))
        
        logger.info(f"Started saga: {saga.saga_id} ({template_name})")
        return saga.saga_id
    
    async def _execute_saga(self, saga: SagaOrchestration):
        """Execute saga orchestration."""
        try:
            saga.state = SagaState.RUNNING
            saga.started_at = datetime.utcnow()
            
            # Publish saga started event
            await self._publish_saga_event(saga, "saga_started")
            
            # Execute steps
            for i, step in enumerate(saga.steps):
                saga.current_step_index = i
                step.state = StepState.RUNNING
                step.started_at = datetime.utcnow()
                
                try:
                    # Execute step
                    success = await self._execute_step(saga, step)
                    
                    if success:
                        step.state = StepState.COMPLETED
                        step.completed_at = datetime.utcnow()
                        
                        # Publish step completed event
                        await self._publish_step_event(saga, step, "step_completed")
                        
                        # Store compensation data
                        self._store_compensation_data(saga, step)
                        
                    else:
                        step.state = StepState.FAILED
                        saga.error_message = f"Step {step.name} failed"
                        
                        # Publish step failed event
                        await self._publish_step_event(saga, step, "step_failed")
                        
                        # Start compensation
                        await self._start_compensation(saga)
                        return
                        
                except Exception as e:
                    step.state = StepState.FAILED
                    step.error_message = str(e)
                    saga.error_message = f"Step {step.name} failed: {str(e)}"
                    
                    # Publish step failed event
                    await self._publish_step_event(saga, step, "step_failed")
                    
                    # Start compensation
                    await self._start_compensation(saga)
                    return
            
            # All steps completed
            saga.state = SagaState.COMPLETED
            saga.completed_at = datetime.utcnow()
            
            # Publish saga completed event
            await self._publish_saga_event(saga, "saga_completed")
            
            logger.info(f"Saga completed: {saga.saga_id}")
            
        except Exception as e:
            saga.state = SagaState.FAILED
            saga.error_message = str(e)
            saga.completed_at = datetime.utcnow()
            
            # Publish saga failed event
            await self._publish_saga_event(saga, "saga_failed")
            
            logger.error(f"Saga failed: {saga.saga_id} - {str(e)}")
        
        finally:
            # Clean up after delay
            await asyncio.sleep(3600)  # Keep for 1 hour
            self.active_sagas.pop(saga.saga_id, None)
    
    async def _execute_step(self, saga: SagaOrchestration, step: SagaStep) -> bool:
        """Execute individual saga step."""
        retry_count = 0
        
        while retry_count <= step.retry_count:
            try:
                # Prepare headers
                headers = {
                    "X-Correlation-ID": saga.correlation_id or saga.saga_id,
                    "X-Causation-ID": saga.causation_id,
                    "X-User-ID": saga.user_id or "",
                    "X-Saga-ID": saga.saga_id,
                    "X-Step-ID": step.step_id
                }
                
                # Make service call
                response = await self.service_mesh.call_service(
                    service_name=step.service,
                    method=step.method,
                    path=step.endpoint,
                    headers=headers,
                    data=step.payload,
                    timeout=step.timeout
                )
                
                # Check response
                if response["status_code"] < 400:
                    step.response_data = response.get("data")
                    return True
                else:
                    step.error_message = f"HTTP {response['status_code']}: {response.get('data', 'Unknown error')}"
                    
            except Exception as e:
                step.error_message = str(e)
                logger.warning(f"Step execution failed (attempt {retry_count + 1}): {step.name} - {str(e)}")
            
            retry_count += 1
            if retry_count <= step.retry_count:
                await asyncio.sleep(step.retry_delay * (2 ** (retry_count - 1)))  # Exponential backoff
        
        return False
    
    async def _start_compensation(self, saga: SagaOrchestration):
        """Start compensation process."""
        saga.state = SagaState.COMPENSATING
        
        # Publish compensation started event
        await self._publish_saga_event(saga, "compensation_started")
        
        # Compensate in reverse order
        for i in range(saga.current_step_index - 1, -1, -1):
            step = saga.steps[i]
            
            # Only compensate completed steps
            if step.state != StepState.COMPLETED:
                continue
            
            # Skip steps without compensation
            if not step.compensation_endpoint:
                continue
            
            step.state = StepState.COMPENSATING
            
            try:
                success = await self._execute_compensation(saga, step)
                
                if success:
                    step.state = StepState.COMPENSATED
                    
                    # Publish compensation completed event
                    await self._publish_step_event(saga, step, "step_compensated")
                else:
                    step.error_message = "Compensation failed"
                    
                    # Publish compensation failed event
                    await self._publish_step_event(saga, step, "step_compensation_failed")
                    
            except Exception as e:
                step.state = StepState.FAILED
                step.error_message = f"Compensation error: {str(e)}"
                
                # Publish compensation failed event
                await self._publish_step_event(saga, step, "step_compensation_failed")
                
                logger.error(f"Compensation failed: {step.name} - {str(e)}")
        
        saga.state = SagaState.FAILED
        saga.completed_at = datetime.utcnow()
        
        # Publish compensation completed event
        await self._publish_saga_event(saga, "compensation_completed")
        
        logger.info(f"Compensation completed: {saga.saga_id}")
    
    async def _execute_compensation(self, saga: SagaOrchestration, step: SagaStep) -> bool:
        """Execute compensation for a step."""
        # Prepare compensation payload
        compensation_payload = step.compensation_payload
        
        # Use response data if no specific compensation payload
        if not compensation_payload and step.response_data:
            compensation_payload = step.response_data
        
        # Extract ID from response data
        if step.compensation_endpoint and "{reservation_id}" in step.compensation_endpoint:
            reservation_id = step.response_data.get("reservation_id") if step.response_data else None
            if reservation_id:
                step.compensation_endpoint = step.compensation_endpoint.replace("{reservation_id}", reservation_id)
        
        # Prepare headers
        headers = {
            "X-Correlation-ID": saga.correlation_id or saga.saga_id,
            "X-Causation-ID": saga.causation_id,
            "X-User-ID": saga.user_id or "",
            "X-Saga-ID": saga.saga_id,
            "X-Step-ID": step.step_id,
            "X-Compensation": "true"
        }
        
        try:
            # Make compensation call
            response = await self.service_mesh.call_service(
                service_name=step.service,
                method=step.compensation_method,
                path=step.compensation_endpoint,
                headers=headers,
                data=compensation_payload,
                timeout=step.timeout
            )
            
            return response["status_code"] < 400
            
        except Exception as e:
            logger.error(f"Compensation call failed: {step.name} - {str(e)}")
            return False
    
    def _store_compensation_data(self, saga: SagaOrchestration, step: SagaStep):
        """Store compensation data for step."""
        if step.response_data:
            saga.compensation_data[step.step_id] = {
                "step_name": step.name,
                "service": step.service,
                "endpoint": step.endpoint,
                "response_data": step.response_data,
                "compensated_at": None
            }
    
    async def _publish_saga_event(self, saga: SagaOrchestration, event_type: str):
        """Publish saga event to event bus."""
        from .enhanced_event_bus import Event, EventPriority
        
        event = Event(
            type=f"saga.{event_type}",
            source="saga_orchestrator",
            data={
                "saga_id": saga.saga_id,
                "saga_name": saga.name,
                "state": saga.state.value,
                "correlation_id": saga.correlation_id,
                "user_id": saga.user_id,
                "error_message": saga.error_message,
                "metadata": saga.metadata,
                "total_steps": len(saga.steps),
                "current_step": saga.current_step_index
            },
            priority=EventPriority.NORMAL,
            correlation_id=saga.correlation_id
        )
        
        await self.event_bus.publish(event)
    
    async def _publish_step_event(self, saga: SagaOrchestration, step: SagaStep, event_type: str):
        """Publish step event to event bus."""
        from .enhanced_event_bus import Event, EventPriority
        
        event = Event(
            type=f"saga_step.{event_type}",
            source="saga_orchestrator",
            data={
                "saga_id": saga.saga_id,
                "saga_name": saga.name,
                "step_id": step.step_id,
                "step_name": step.name,
                "step_type": step.step_type.value,
                "step_state": step.state.value,
                "service": step.service,
                "endpoint": step.endpoint,
                "error_message": step.error_message,
                "response_data": step.response_data,
                "started_at": step.started_at.isoformat() if step.started_at else None,
                "completed_at": step.completed_at.isoformat() if step.completed_at else None
            },
            priority=EventPriority.NORMAL,
            correlation_id=saga.correlation_id
        )
        
        await self.event_bus.publish(event)
    
    def get_saga_status(self, saga_id: str) -> Optional[Dict[str, Any]]:
        """Get saga orchestration status."""
        saga = self.active_sagas.get(saga_id)
        if not saga:
            return None
        
        return {
            "saga_id": saga.saga_id,
            "name": saga.name,
            "description": saga.description,
            "state": saga.state.value,
            "correlation_id": saga.correlation_id,
            "user_id": saga.user_id,
            "current_step_index": saga.current_step_index,
            "total_steps": len(saga.steps),
            "created_at": saga.created_at.isoformat(),
            "started_at": saga.started_at.isoformat() if saga.started_at else None,
            "completed_at": saga.completed_at.isoformat() if saga.completed_at else None,
            "error_message": saga.error_message,
            "steps": [
                {
                    "step_id": step.step_id,
                    "name": step.name,
                    "state": step.state.value,
                    "service": step.service,
                    "endpoint": step.endpoint,
                    "error_message": step.error_message,
                    "started_at": step.started_at.isoformat() if step.started_at else None,
                    "completed_at": step.completed_at.isoformat() if step.completed_at else None
                }
                for step in saga.steps
            ]
        }
    
    def get_active_sagas(self) -> List[Dict[str, Any]]:
        """Get all active saga orchestrations."""
        return [
            {
                "saga_id": saga.saga_id,
                "name": saga.name,
                "state": saga.state.value,
                "current_step": saga.current_step_index,
                "total_steps": len(saga.steps),
                "created_at": saga.created_at.isoformat(),
                "started_at": saga.started_at.isoformat() if saga.started_at else None
            }
            for saga in self.active_sagas.values()
        ]
    
    async def abort_saga(self, saga_id: str, reason: str = "Manual abort"):
        """Manually abort a saga orchestration."""
        saga = self.active_sagas.get(saga_id)
        if not saga:
            raise ValueError(f"Saga not found: {saga_id}")
        
        if saga.state in [SagaState.COMPLETED, SagaState.FAILED, SagaState.ABORTED]:
            raise ValueError(f"Saga already {saga.state.value}: {saga_id}")
        
        saga.state = SagaState.ABORTED
        saga.error_message = reason
        saga.completed_at = datetime.utcnow()
        
        # Start compensation for completed steps
        if saga.current_step_index > 0:
            await self._start_compensation(saga)
        
        # Publish abort event
        await self._publish_saga_event(saga, "saga_aborted")
        
        logger.info(f"Saga aborted: {saga_id} - {reason}")

# Global saga orchestrator instance
saga_orchestrator: Optional[SagaOrchestrator] = None

async def get_saga_orchestrator():
    """Get global saga orchestrator instance."""
    global saga_orchestrator
    if saga_orchestrator is None:
        from .service_mesh import service_mesh
        from .enhanced_event_bus import enhanced_event_bus
        saga_orchestrator = SagaOrchestrator(service_mesh, enhanced_event_bus)
    return saga_orchestrator