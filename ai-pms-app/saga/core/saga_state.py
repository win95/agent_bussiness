# app/saga/core/saga_state.py
"""
SagaState - Transaction state tracking for distributed transactions
Manages saga execution state with Neo4j persistence
"""

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class SagaStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    ABORTED = "aborted"


class StepStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    SKIPPED = "skipped"


@dataclass
class StepState:
    """State of an individual saga step"""

    step_name: str
    status: StepStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    compensation_action: Optional[str] = None
    compensation_started_at: Optional[datetime] = None
    compensation_completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    result: Optional[Dict[str, Any]] = None
    compensation_result: Optional[Dict[str, Any]] = None


@dataclass
class SagaState:
    """Complete state of a saga transaction"""

    transaction_id: str
    saga_type: str
    status: SagaStatus
    initial_data: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    steps: List[StepState] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None
    compensation_started_at: Optional[datetime] = None
    compensation_completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    current_step_index: int = 0
    total_steps: int = 0

    def update_step_state(self, step_name: str, status: StepStatus, **kwargs):
        """Update state of a specific step"""
        # Find existing step or create new
        step = next((s for s in self.steps if s.step_name == step_name), None)

        if not step:
            step = StepState(step_name=step_name, status=status)
            self.steps.append(step)

        # Update step fields
        if status == StepStatus.RUNNING and not step.started_at:
            step.started_at = datetime.utcnow()
        elif status == StepStatus.COMPLETED and not step.completed_at:
            step.completed_at = datetime.utcnow()
        elif status == StepStatus.COMPENSATING and not step.compensation_started_at:
            step.compensation_started_at = datetime.utcnow()
        elif status == StepStatus.COMPENSATED and not step.compensation_completed_at:
            step.compensation_completed_at = datetime.utcnow()

        # Update step attributes
        step.status = status
        for key, value in kwargs.items():
            if hasattr(step, key):
                setattr(step, key, value)

        # Update saga timestamp
        self.updated_at = datetime.utcnow()

    def get_step_by_name(self, step_name: str) -> Optional[StepState]:
        """Get step state by name"""
        return next((s for s in self.steps if s.step_name == step_name), None)

    def get_completed_steps(self) -> List[StepState]:
        """Get all completed steps"""
        return [s for s in self.steps if s.status == StepStatus.COMPLETED]

    def get_failed_steps(self) -> List[StepState]:
        """Get all failed steps"""
        return [s for s in self.steps if s.status == StepStatus.FAILED]

    def get_compensated_steps(self) -> List[StepState]:
        """Get all compensated steps"""
        return [s for s in self.steps if s.status == StepStatus.COMPENSATED]

    def get_current_step(self) -> Optional[StepState]:
        """Get current executing step"""
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    def is_compensatable(self) -> bool:
        """Check if saga can be compensated"""
        completed_steps = self.get_completed_steps()
        return len(completed_steps) > 0 and self.status in [SagaStatus.FAILED, SagaStatus.COMPENSATING]

    def can_proceed(self) -> bool:
        """Check if saga can proceed to next step"""
        current_step = self.get_current_step()
        if not current_step:
            return False

        # Can proceed if current step is completed
        return current_step.status == StepStatus.COMPLETED

    def get_progress_percentage(self) -> float:
        """Calculate progress percentage"""
        if self.total_steps == 0:
            return 0.0

        completed_steps = len(self.get_completed_steps())
        return (completed_steps / self.total_steps) * 100

    def get_execution_summary(self) -> Dict[str, Any]:
        """Get summary of saga execution"""
        return {
            "transaction_id": self.transaction_id,
            "saga_type": self.saga_type,
            "status": self.status.value,
            "progress_percentage": self.get_progress_percentage(),
            "total_steps": self.total_steps,
            "completed_steps": len(self.get_completed_steps()),
            "failed_steps": len(self.get_failed_steps()),
            "compensated_steps": len(self.get_compensated_steps()),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "duration_seconds": (self.updated_at - self.created_at).total_seconds(),
            "current_step": self.current_step_index,
            "error_message": self.error_message,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j storage"""
        return {
            "transaction_id": self.transaction_id,
            "saga_type": self.saga_type,
            "status": self.status.value,
            "initial_data": self.initial_data,
            "context": self.context,
            "steps": [
                {
                    "step_name": s.step_name,
                    "status": s.status.value,
                    "started_at": s.started_at.isoformat() if s.started_at else None,
                    "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                    "compensation_action": s.compensation_action,
                    "compensation_started_at": (
                        s.compensation_started_at.isoformat() if s.compensation_started_at else None
                    ),
                    "compensation_completed_at": (
                        s.compensation_completed_at.isoformat() if s.compensation_completed_at else None
                    ),
                    "error_message": s.error_message,
                    "retry_count": s.retry_count,
                    "max_retries": s.max_retries,
                    "result": s.result,
                    "compensation_result": s.compensation_result,
                }
                for s in self.steps
            ],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "failed_at": self.failed_at.isoformat() if self.failed_at else None,
            "compensation_started_at": (
                self.compensation_started_at.isoformat() if self.compensation_started_at else None
            ),
            "compensation_completed_at": (
                self.compensation_completed_at.isoformat() if self.compensation_completed_at else None
            ),
            "error_message": self.error_message,
            "current_step_index": self.current_step_index,
            "total_steps": self.total_steps,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SagaState":
        """Create from dictionary (Neo4j retrieval)"""
        saga = cls(
            transaction_id=data["transaction_id"],
            saga_type=data["saga_type"],
            status=SagaStatus(data["status"]),
            initial_data=data.get("initial_data", {}),
            context=data.get("context", {}),
            total_steps=data.get("total_steps", 0),
        )

        # Restore timestamps
        if data.get("created_at"):
            saga.created_at = datetime.fromisoformat(data["created_at"])
        if data.get("updated_at"):
            saga.updated_at = datetime.fromisoformat(data["updated_at"])
        if data.get("completed_at"):
            saga.completed_at = datetime.fromisoformat(data["completed_at"])
        if data.get("failed_at"):
            saga.failed_at = datetime.fromisoformat(data["failed_at"])
        if data.get("compensation_started_at"):
            saga.compensation_started_at = datetime.fromisoformat(data["compensation_started_at"])
        if data.get("compensation_completed_at"):
            saga.compensation_completed_at = datetime.fromisoformat(data["compensation_completed_at"])

        # Restore steps
        saga.steps = []
        for step_data in data.get("steps", []):
            step = StepState(step_name=step_data["step_name"], status=StepStatus(step_data["status"]))

            # Restore step timestamps
            if step_data.get("started_at"):
                step.started_at = datetime.fromisoformat(step_data["started_at"])
            if step_data.get("completed_at"):
                step.completed_at = datetime.fromisoformat(step_data["completed_at"])
            if step_data.get("compensation_started_at"):
                step.compensation_started_at = datetime.fromisoformat(step_data["compensation_started_at"])
            if step_data.get("compensation_completed_at"):
                step.compensation_completed_at = datetime.fromisoformat(step_data["compensation_completed_at"])

            # Restore other attributes
            step.compensation_action = step_data.get("compensation_action")
            step.error_message = step_data.get("error_message")
            step.retry_count = step_data.get("retry_count", 0)
            step.max_retries = step_data.get("max_retries", 3)
            step.result = step_data.get("result")
            step.compensation_result = step_data.get("compensation_result")

            saga.steps.append(step)

        # Restore other attributes
        saga.error_message = data.get("error_message")
        saga.current_step_index = data.get("current_step_index", 0)

        return saga
