"""
Common models and enums used across all staff modules
Consolidated from multiple locations:
- models/staff/common.py
- domain/models/staff/common.py
- app/domain/models/staff/common.py
"""
from datetime import datetime, time
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field

class AvailabilityStatus(str, Enum):
    """Employee availability status"""
    AVAILABLE = "available"
    BUSY = "busy"
    ON_BREAK = "on_break"
    OFF_DUTY = "off_duty"
    ON_LEAVE = "on_leave"
    SICK = "sick"
    VACATION = "vacation"
    TRAINING = "training"
    UNAVAILABLE = "unavailable"

class TaskPriority(str, Enum):
    """Task priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"

class ShiftType(str, Enum):
    """Shift types"""
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    NIGHT = "night"
    OVERNIGHT = "overnight"
    SPLIT = "split"
    FLEXIBLE = "flexible"

class ShiftSchedule(BaseModel):
    """Shift schedule information"""
    shift_id: Optional[str] = None
    shift_type: ShiftType
    start_time: time
    end_time: time
    days_of_week: List[str] = Field(default_factory=list)  # ["monday", "tuesday", ...]
    effective_date: datetime
    end_date: Optional[datetime] = None
    recurring: bool = True
    
    @property
    def duration_hours(self) -> float:
        """Calculate shift duration in hours"""
        start_minutes = self.start_time.hour * 60 + self.start_time.minute
        end_minutes = self.end_time.hour * 60 + self.end_time.minute
        
        if end_minutes >= start_minutes:
            return (end_minutes - start_minutes) / 60
        else:  # Overnight shift
            return ((24 * 60 - start_minutes) + end_minutes) / 60
    
    @property
    def is_overnight(self) -> bool:
        """Check if shift is overnight"""
        return self.end_time < self.start_time

class WorkAssignment(BaseModel):
    """Generic work assignment"""
    assignment_id: str
    employee_id: str
    task_type: str
    task_description: str
    priority: TaskPriority
    assigned_time: datetime
    scheduled_start_time: Optional[datetime] = None
    scheduled_end_time: Optional[datetime] = None
    actual_start_time: Optional[datetime] = None
    actual_end_time: Optional[datetime] = None
    status: str = "assigned"  # assigned, in_progress, completed, cancelled
    location: Optional[str] = None
    assigned_by: Optional[str] = None
    notes: Optional[str] = None
    estimated_duration_minutes: Optional[int] = Field(None, ge=1, le=480)
    actual_duration_minutes: Optional[int] = Field(None, ge=1, le=480)
    
    @property
    def is_overdue(self) -> bool:
        """Check if assignment is overdue"""
        if not self.scheduled_end_time:
            return False
        return datetime.utcnow() > self.scheduled_end_time and self.status not in ["completed", "cancelled"]
    
    @property
    def is_completed(self) -> bool:
        """Check if assignment is completed"""
        return self.status == "completed"
    
    def start_assignment(self, start_time: Optional[datetime] = None):
        """Mark assignment as started"""
        self.actual_start_time = start_time or datetime.utcnow()
        self.status = "in_progress"
    
    def complete_assignment(self, end_time: Optional[datetime] = None):
        """Mark assignment as completed"""
        self.actual_end_time = end_time or datetime.utcnow()
        self.status = "completed"
        
        if self.actual_start_time:
            duration = self.actual_end_time - self.actual_start_time
            self.actual_duration_minutes = int(duration.total_seconds() / 60)

class PerformanceMetrics(BaseModel):
    """Generic performance metrics"""
    metric_id: Optional[str] = None
    employee_id: str
    period_start: datetime
    period_end: datetime
    total_tasks_completed: int = Field(ge=0)
    total_time_worked_minutes: int = Field(ge=0)
    average_task_time: float = Field(ge=0)
    quality_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    efficiency_score: Optional[float] = Field(None, ge=1.0, le=10.0)
    customer_satisfaction_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    attendance_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    teamwork_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    initiative_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    notes: Optional[str] = None
    goals_achieved: List[str] = Field(default_factory=list)
    areas_for_improvement: List[str] = Field(default_factory=list)
    
    @property
    def overall_score(self) -> float:
        """Calculate overall performance score"""
        scores = []
        if self.quality_score:
            scores.append(self.quality_score)
        if self.efficiency_score:
            scores.append(self.efficiency_score / 2)  # Convert to 5-point scale
        if self.customer_satisfaction_score:
            scores.append(self.customer_satisfaction_score)
        if self.attendance_score:
            scores.append(self.attendance_score)
        if self.teamwork_score:
            scores.append(self.teamwork_score)
        
        if not scores:
            return 0.0
        return sum(scores) / len(scores)

# Export list for easy importing
__all__ = [
    'AvailabilityStatus',
    'TaskPriority',
    'ShiftType',
    'ShiftSchedule',
    'WorkAssignment',
    'PerformanceMetrics'
]