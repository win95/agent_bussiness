"""
Housekeeping department-specific staff models
Consolidated from multiple locations:
- models/staff/housekeeping_staff.py
- domain/models/staff/housekeeping_staff.py
- app/domain/models/staff/housekeeping_staff.py
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator
from .common import TaskPriority


class RoomAssignmentType(str, Enum):
    """Room assignment types for housekeeping"""

    STANDARD = "standard"
    SUITE = "suite"
    DELUXE = "deluxe"
    VIP = "vip"
    CONNECTING = "connecting"
    HANDICAPPED = "handicapped"


class CleaningStatus(str, Enum):
    """Cleaning task status"""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    INSPECTION_REQUIRED = "inspection_required"
    COMPLETED = "completed"
    REJECTED = "rejected"


class CleaningTask(BaseModel):
    """Individual cleaning task"""

    task_id: str
    room_number: str
    assignment_type: RoomAssignmentType
    priority: TaskPriority
    estimated_duration_minutes: int = Field(ge=1, le=480)
    actual_duration_minutes: Optional[int] = Field(None, ge=1, le=480)
    status: CleaningStatus = CleaningStatus.NOT_STARTED
    assigned_time: datetime
    started_time: Optional[datetime] = None
    completed_time: Optional[datetime] = None
    quality_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    inspector_id: Optional[str] = None
    notes: Optional[str] = None
    special_instructions: Optional[str] = None
    guest_preferences: Optional[Dict[str, Any]] = None

    @validator("completed_time")
    def validate_completion(cls, v, values):
        if v and values.get("started_time"):
            if v <= values["started_time"]:
                raise ValueError("Completion time must be after start time")
        return v


class HousekeepingSkills(BaseModel):
    """Housekeeping-specific skills and certifications"""

    expert_room_types: List[RoomAssignmentType] = []
    specialized_cleaning: List[str] = Field(
        default_factory=list, description="e.g., deep_cleaning, post_construction, biohazard"
    )
    chemical_handling_certified: bool = False
    equipment_expertise: List[str] = Field(
        default_factory=list, description="e.g., carpet_extractors, steam_cleaners, pressure_washers"
    )
    quality_inspection_certified: bool = False
    supervisor_certified: bool = False
    training_completed: List[str] = Field(default_factory=list)
    years_experience: int = Field(ge=0, le=50)
    average_rooms_per_shift: float = Field(ge=1.0, le=50.0)
    quality_rating: float = Field(ge=1.0, le=5.0, default=3.0)


class HousekeepingPreferences(BaseModel):
    """Housekeeping-specific work preferences"""

    preferred_room_types: List[RoomAssignmentType] = []
    preferred_floor_numbers: List[int] = Field(default_factory=list)
    avoid_room_types: List[RoomAssignmentType] = []
    max_consecutive_rooms: int = Field(default=5, ge=1, le=20)
    prefers_team_work: bool = True
    willing_to_train_new: bool = False
    flexible_for_overtime: bool = False
    preferred_start_time: Optional[str] = Field(None, pattern=r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$")


class HousekeepingAssignment(BaseModel):
    """Current housekeeping assignment details"""

    assigned_rooms: List[str] = Field(default_factory=list)
    current_task: Optional[CleaningTask] = None
    queue_tasks: List[CleaningTask] = Field(default_factory=list)
    current_workload: float = Field(default=0, ge=0)  # Weighted by room type and difficulty
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)
    quality_average: Optional[float] = Field(None, ge=1.0, le=5.0)
    inspection_pass_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    rooms_completed_today: int = Field(default=0, ge=0)
    rooms_completed_this_week: int = Field(default=0, ge=0)
    guest_satisfaction_average: Optional[float] = Field(None, ge=1.0, le=5.0)
    team_members: List[str] = Field(default_factory=list)  # For team assignments
    shift_leader_id: Optional[str] = None

    def update_workload(self, task_complexity_factor: float = 1.0):
        """Update workload based on task complexity"""
        base_room_count = len(self.assigned_rooms)
        self.current_workload = base_room_count * task_complexity_factor

    def add_task_to_queue(self, task: CleaningTask):
        """Add a task to the queue"""
        self.queue_tasks.append(task)

    def complete_task(self, task_id: str, quality_score: float):
        """Mark a task as completed and update metrics"""
        # Remove from queue
        self.queue_tasks = [t for t in self.queue_tasks if t.task_id != task_id]
        self.rooms_completed_today += 1
        self.rooms_completed_this_week += 1

        # Update quality average
        if self.quality_average is None:
            self.quality_average = quality_score
        else:
            self.quality_average = (self.quality_average + quality_score) / 2


class HousekeepingStaff(BaseModel):
    """Complete housekeeping staff profile"""

    employee_id: str
    housekeeping_skills: HousekeepingSkills
    preferences: Optional[HousekeepingPreferences] = None
    current_assignment: Optional[HousekeepingAssignment] = None
    performance: Optional[Dict[str, Any]] = None  # Performance metrics
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)

    @property
    def is_team_leader(self) -> bool:
        """Check if staff member is team leader"""
        if self.current_assignment:
            return self.current_assignment.shift_leader_id == self.employee_id
        return False

    @property
    def current_workload(self) -> float:
        """Get current workload from assignment"""
        if self.current_assignment:
            return self.current_assignment.current_workload
        return 0.0


# Export list for easy importing
__all__ = [
    "RoomAssignmentType",
    "CleaningStatus",
    "CleaningTask",
    "HousekeepingSkills",
    "HousekeepingPreferences",
    "HousekeepingAssignment",
    "HousekeepingStaff",
]
