"""
Domain Aggregates for Event Sourcing

Implementation of specific aggregates for hotel operations using event sourcing.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import uuid

from .event_sourcing import (
    AggregateRoot, DomainEvent, EventMetadata, AggregateType, EventVersion
)

class StaffStatus(Enum):
    """Staff member status."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"

class TaskStatus(Enum):
    """Task status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class TaskPriority(Enum):
    """Task priority."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

@dataclass
class StaffMemberCreatedEvent(DomainEvent):
    """Event when staff member is created."""
    pass

@dataclass
class StaffMemberUpdatedEvent(DomainEvent):
    """Event when staff member is updated."""
    pass

@dataclass
class StaffStatusChangedEvent(DomainEvent):
    """Event when staff member status changes."""
    previous_status: StaffStatus
    new_status: StaffStatus
    reason: Optional[str] = None

@dataclass
class StaffPerformanceRecordedEvent(DomainEvent):
    """Event when staff performance is recorded."""
    performance_metrics: Dict[str, float]
    period: str
    evaluator_id: Optional[str] = None

@dataclass
class TaskCreatedEvent(DomainEvent):
    """Event when task is created."""
    task_id: str
    title: str
    description: str
    priority: TaskPriority
    due_date: Optional[datetime] = None
    assigned_to: Optional[str] = None

@dataclass
class TaskAssignedEvent(DomainEvent):
    """Event when task is assigned."""
    task_id: str
    assigned_to: str
    assigned_by: str
    assigned_at: datetime

@dataclass
class TaskStatusChangedEvent(DomainEvent):
    """Event when task status changes."""
    task_id: str
    previous_status: TaskStatus
    new_status: TaskStatus
    changed_by: str
    changed_at: datetime

class StaffMemberAggregate(AggregateRoot):
    """Staff member aggregate root."""
    
    def __init__(self, aggregate_id: str):
        super().__init__(aggregate_id, AggregateType.STAFF_MEMBER)
        self.name: str = ""
        self.email: str = ""
        self.position: str = ""
        self.department: str = ""
        self.status: StaffStatus = StaffStatus.ACTIVE
        self.hire_date: Optional[datetime] = None
        self.performance_records: List[Dict[str, Any]] = []
        self.active_tasks: List[str] = []
        self.created_at: Optional[datetime] = None
        self.updated_at: Optional[datetime] = None
    
    @classmethod
    def create(
        cls,
        name: str,
        email: str,
        position: str,
        department: str,
        hire_date: Optional[datetime] = None
    ) -> "StaffMemberAggregate":
        """Create new staff member."""
        aggregate = cls(str(uuid.uuid4()))
        
        event = StaffMemberCreatedEvent(
            metadata=EventMetadata(
                event_type="staff_member_created",
                timestamp=datetime.utcnow()
            ),
            data={
                "name": name,
                "email": email,
                "position": position,
                "department": department,
                "hire_date": hire_date.isoformat() if hire_date else None
            }
        )
        
        aggregate._add_event(event)
        return aggregate
    
    def update_details(
        self,
        name: Optional[str] = None,
        email: Optional[str] = None,
        position: Optional[str] = None,
        department: Optional[str] = None
    ):
        """Update staff member details."""
        update_data = {}
        
        if name is not None:
            update_data["name"] = name
        if email is not None:
            update_data["email"] = email
        if position is not None:
            update_data["position"] = position
        if department is not None:
            update_data["department"] = department
        
        if update_data:
            event = StaffMemberUpdatedEvent(
                metadata=EventMetadata(
                    event_type="staff_member_updated",
                    timestamp=datetime.utcnow()
                ),
                data=update_data
            )
            
            self._add_event(event)
    
    def change_status(self, new_status: StaffStatus, reason: Optional[str] = None):
        """Change staff member status."""
        previous_status = self.status
        
        if previous_status != new_status:
            event = StaffStatusChangedEvent(
                metadata=EventMetadata(
                    event_type="staff_status_changed",
                    timestamp=datetime.utcnow()
                ),
                data={
                    "previous_status": previous_status.value,
                    "new_status": new_status.value,
                    "reason": reason
                },
                previous_status=previous_status,
                new_status=new_status,
                reason=reason
            )
            
            self._add_event(event)
    
    def record_performance(
        self,
        performance_metrics: Dict[str, float],
        period: str,
        evaluator_id: Optional[str] = None
    ):
        """Record performance metrics."""
        event = StaffPerformanceRecordedEvent(
            metadata=EventMetadata(
                event_type="staff_performance_recorded",
                timestamp=datetime.utcnow()
            ),
            data={
                "performance_metrics": performance_metrics,
                "period": period,
                "evaluator_id": evaluator_id
            },
            performance_metrics=performance_metrics,
            period=period,
            evaluator_id=evaluator_id
        )
        
        self._add_event(event)
    
    def assign_task(self, task_id: str):
        """Assign task to staff member."""
        if task_id not in self.active_tasks:
            self.active_tasks.append(task_id)
    
    def remove_task(self, task_id: str):
        """Remove task from staff member."""
        if task_id in self.active_tasks:
            self.active_tasks.remove(task_id)
    
    def apply(self, event: DomainEvent, is_new: bool = True):
        """Apply event to aggregate."""
        if isinstance(event, StaffMemberCreatedEvent):
            self._apply_created(event)
        elif isinstance(event, StaffMemberUpdatedEvent):
            self._apply_updated(event)
        elif isinstance(event, StaffStatusChangedEvent):
            self._apply_status_changed(event)
        elif isinstance(event, StaffPerformanceRecordedEvent):
            self._apply_performance_recorded(event)
    
    def _apply_created(self, event: StaffMemberCreatedEvent):
        """Apply staff member created event."""
        data = event.data
        self.name = data["name"]
        self.email = data["email"]
        self.position = data["position"]
        self.department = data["department"]
        
        if data.get("hire_date"):
            self.hire_date = datetime.fromisoformat(data["hire_date"])
        
        self.created_at = event.metadata.timestamp
        self.updated_at = event.metadata.timestamp
    
    def _apply_updated(self, event: StaffMemberUpdatedEvent):
        """Apply staff member updated event."""
        data = event.data
        
        if "name" in data:
            self.name = data["name"]
        if "email" in data:
            self.email = data["email"]
        if "position" in data:
            self.position = data["position"]
        if "department" in data:
            self.department = data["department"]
        
        self.updated_at = event.metadata.timestamp
    
    def _apply_status_changed(self, event: StaffStatusChangedEvent):
        """Apply status changed event."""
        data = event.data
        self.status = StaffStatus(data["new_status"])
        self.updated_at = event.metadata.timestamp
    
    def _apply_performance_recorded(self, event: StaffPerformanceRecordedEvent):
        """Apply performance recorded event."""
        data = event.data
        performance_record = {
            "period": data["period"],
            "metrics": data["performance_metrics"],
            "evaluator_id": data.get("evaluator_id"),
            "recorded_at": event.metadata.timestamp.isoformat()
        }
        
        self.performance_records.append(performance_record)
        self.updated_at = event.metadata.timestamp

class TaskAggregate(AggregateRoot):
    """Task aggregate root."""
    
    def __init__(self, aggregate_id: str):
        super().__init__(aggregate_id, AggregateType.TASK)
        self.task_id: str = ""
        self.title: str = ""
        self.description: str = ""
        self.status: TaskStatus = TaskStatus.PENDING
        self.priority: TaskPriority = TaskPriority.NORMAL
        self.due_date: Optional[datetime] = None
        self.assigned_to: Optional[str] = None
        self.created_by: Optional[str] = None
        self.created_at: Optional[datetime] = None
        self.updated_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.assignment_history: List[Dict[str, Any]] = []
    
    @classmethod
    def create(
        cls,
        title: str,
        description: str,
        priority: TaskPriority = TaskPriority.NORMAL,
        due_date: Optional[datetime] = None,
        created_by: Optional[str] = None
    ) -> "TaskAggregate":
        """Create new task."""
        aggregate = cls(str(uuid.uuid4()))
        task_id = str(uuid.uuid4())
        
        event = TaskCreatedEvent(
            metadata=EventMetadata(
                event_type="task_created",
                timestamp=datetime.utcnow()
            ),
            data={
                "task_id": task_id,
                "title": title,
                "description": description,
                "priority": priority.value,
                "due_date": due_date.isoformat() if due_date else None,
                "created_by": created_by
            },
            task_id=task_id,
            title=title,
            description=description,
            priority=priority,
            due_date=due_date,
            created_by=created_by
        )
        
        aggregate._add_event(event)
        return aggregate
    
    def assign_to(self, assigned_to: str, assigned_by: str):
        """Assign task to staff member."""
        previous_assigned = self.assigned_to
        
        if previous_assigned != assigned_to:
            event = TaskAssignedEvent(
                metadata=EventMetadata(
                    event_type="task_assigned",
                    timestamp=datetime.utcnow()
                ),
                data={
                    "task_id": self.task_id,
                    "assigned_to": assigned_to,
                    "assigned_by": assigned_by,
                    "assigned_at": datetime.utcnow().isoformat()
                },
                task_id=self.task_id,
                assigned_to=assigned_to,
                assigned_by=assigned_by,
                assigned_at=datetime.utcnow()
            )
            
            self._add_event(event)
    
    def change_status(self, new_status: TaskStatus, changed_by: str):
        """Change task status."""
        previous_status = self.status
        
        if previous_status != new_status:
            event = TaskStatusChangedEvent(
                metadata=EventMetadata(
                    event_type="task_status_changed",
                    timestamp=datetime.utcnow()
                ),
                data={
                    "task_id": self.task_id,
                    "previous_status": previous_status.value,
                    "new_status": new_status.value,
                    "changed_by": changed_by,
                    "changed_at": datetime.utcnow().isoformat()
                },
                task_id=self.task_id,
                previous_status=previous_status,
                new_status=new_status,
                changed_by=changed_by,
                changed_at=datetime.utcnow()
            )
            
            self._add_event(event)
    
    def apply(self, event: DomainEvent, is_new: bool = True):
        """Apply event to aggregate."""
        if isinstance(event, TaskCreatedEvent):
            self._apply_created(event)
        elif isinstance(event, TaskAssignedEvent):
            self._apply_assigned(event)
        elif isinstance(event, TaskStatusChangedEvent):
            self._apply_status_changed(event)
    
    def _apply_created(self, event: TaskCreatedEvent):
        """Apply task created event."""
        data = event.data
        self.task_id = data["task_id"]
        self.title = data["title"]
        self.description = data["description"]
        self.priority = TaskPriority(data["priority"])
        self.created_by = data.get("created_by")
        
        if data.get("due_date"):
            self.due_date = datetime.fromisoformat(data["due_date"])
        
        self.created_at = event.metadata.timestamp
        self.updated_at = event.metadata.timestamp
    
    def _apply_assigned(self, event: TaskAssignedEvent):
        """Apply task assigned event."""
        data = event.data
        self.assigned_to = data["assigned_to"]
        
        # Add to assignment history
        assignment = {
            "assigned_to": data["assigned_to"],
            "assigned_by": data["assigned_by"],
            "assigned_at": data["assigned_at"]
        }
        self.assignment_history.append(assignment)
        
        self.updated_at = event.metadata.timestamp
    
    def _apply_status_changed(self, event: TaskStatusChangedEvent):
        """Apply status changed event."""
        data = event.data
        self.status = TaskStatus(data["new_status"])
        
        if self.status == TaskStatus.COMPLETED:
            self.completed_at = datetime.fromisoformat(data["changed_at"])
        
        self.updated_at = event.metadata.timestamp