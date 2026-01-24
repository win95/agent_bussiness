"""
Housekeeping department-specific staff models
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator

from .employee_base import EmployeeBase
from .common import ShiftSchedule, AvailabilityStatus, TaskPriority

class RoomAssignmentType(str, Enum):
    STANDARD = "standard"
    SUITE = "suite"
    DELUXE = "deluxe"
    VIP = "vip"
    CONNECTING = "connecting"
    HANDICAPPED = "handicapped"

class CleaningStatus(str, Enum):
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
    
    @validator('completed_time')
    def validate_completion(cls, v, values):
        if v and values.get('started_time'):
            if v <= values['started_time']:
                raise ValueError('Completion time must be after start time')
        return v

class HousekeepingSkills(BaseModel):
    """Housekeeping-specific skills and certifications"""
    expert_room_types: List[RoomAssignmentType] = []
    specialized_cleaning: List[str] = Field(default_factory=list, description="e.g., deep_cleaning, post_construction, biohazard")
    chemical_handling_certified: bool = False
    equipment_expertise: List[str] = Field(default_factory=list, description="e.g., carpet_extractors, steam_cleaners, pressure_washers")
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
    preferred_start_time: Optional[str] = Field(None, pattern=r'^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$')

class HousekeepingAssignment(BaseModel):
    """Current housekeeping assignment details"""
    assigned_rooms: List[str] = Field(default_factory=list)
    current_task: Optional[CleaningTask] = None
    queue_tasks: List[CleaningTask] = Field(default_factory=list)
    completed_tasks_today: List[CleaningTask] = Field(default_factory=list)
    supervisor_id: Optional[str] = None
    team_members: List[str] = Field(default_factory=list)
    cart_number: Optional[str] = None
    assigned_equipment: List[str] = Field(default_factory=list)
    floor_assignment: Optional[str] = None
    section_assignment: Optional[str] = None
    
    @property
    def current_workload(self) -> int:
        """Calculate current workload score"""
        score = 0
        for task in self.queue_tasks:
            multiplier = {
                TaskPriority.LOW: 1,
                TaskPriority.MEDIUM: 2,
                TaskPriority.HIGH: 3,
                TaskPriority.URGENT: 4
            }.get(task.priority, 2)
            score += task.estimated_duration_minutes * multiplier / 60
        return int(score)

class HousekeepingPerformance(BaseModel):
    """Housekeeping-specific performance metrics"""
    rooms_cleaned_today: int = 0
    rooms_cleaned_week: int = 0
    rooms_cleaned_month: int = 0
    average_cleaning_time: float = Field(ge=5.0, le=120.0)  # minutes per room
    quality_score_average: float = Field(ge=1.0, le=5.0)
    inspection_pass_rate: float = Field(ge=0.0, le=1.0)
    guest_satisfaction_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    rework_required_count: int = 0
    special_requests_completed: int = 0
    overtime_hours_week: float = 0.0
    perfect_rooms_count: int = 0  # rooms with 5.0 quality score
    team_collaboration_score: Optional[float] = Field(None, ge=1.0, le=5.0)

class HousekeepingStaff(EmployeeBase):
    """Complete housekeeping staff profile"""
    department: str = Field(default="housekeeping")
    job_title: str = Field(..., pattern=r'^(Housekeeper|Senior Housekeeper|Housekeeping Supervisor|Executive Housekeeper|Housekeeping Manager)$')
    
    # Housekeeping-specific attributes
    skills: HousekeepingSkills = Field(default_factory=lambda: HousekeepingSkills(
        expert_room_types=[],
        specialized_cleaning=[],
        chemical_handling_certified=False,
        equipment_expertise=[],
        quality_inspection_certified=False,
        supervisor_certified=False,
        training_completed=[],
        years_experience=0,
        average_rooms_per_shift=10.0,
        quality_rating=3.0
    ))
    preferences: HousekeepingPreferences = Field(default_factory=lambda: HousekeepingPreferences())
    current_assignment: HousekeepingAssignment = Field(default_factory=lambda: HousekeepingAssignment())
    performance: HousekeepingPerformance = Field(default_factory=lambda: HousekeepingPerformance())
    
    # Additional housekeeping fields
    uniform_size: Optional[str] = Field(None, pattern=r'^(XS|S|M|L|XL|XXL|3XL)$')
    locker_number: Optional[str] = None
    cpr_certified: bool = False
    first_aid_certified: bool = False
    physical_stamina_level: str = Field(default="medium", pattern=r'^(low|medium|high)$')
    can_lift_heavy: bool = True
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    @validator('job_title')
    def validate_job_title_skills(cls, v, values):
        """Ensure required skills match job title"""
        skills = values.get('skills')
        if not skills:
            return v
            
        if 'Supervisor' in v or 'Manager' in v or 'Executive' in v:
            if not skills.supervisor_certified:
                raise ValueError(f'{v} requires supervisor certification')
                
        if 'Executive' in v:
            if not skills.quality_inspection_certified:
                raise ValueError('Executive Housekeeper requires quality inspection certification')
                
        return v
    
    @property
    def efficiency_score(self) -> float:
        """Calculate overall housekeeping efficiency score (1-10)"""
        base_score = 5.0
        
        # Performance factors
        if self.performance.average_cleaning_time < 20:
            base_score += 1.5
        elif self.performance.average_cleaning_time < 30:
            base_score += 1.0
            
        if self.performance.quality_score_average >= 4.5:
            base_score += 2.0
        elif self.performance.quality_score_average >= 4.0:
            base_score += 1.5
        elif self.performance.quality_score_average >= 3.5:
            base_score += 1.0
            
        if self.performance.inspection_pass_rate >= 0.95:
            base_score += 1.5
        elif self.performance.inspection_pass_rate >= 0.90:
            base_score += 1.0
            
        # Skills factors
        if self.skills.years_experience >= 5:
            base_score += 0.5
        if self.skills.supervisor_certified:
            base_score += 0.5
        if self.skills.quality_inspection_certified:
            base_score += 0.5
            
        return min(10.0, max(1.0, base_score))
    
    @property
    def recommended_daily_rooms(self) -> int:
        """Calculate recommended number of rooms per day"""
        base = 12
        
        # Adjust based on experience
        if self.skills.years_experience >= 10:
            base += 4
        elif self.skills.years_experience >= 5:
            base += 2
        elif self.skills.years_experience < 2:
            base -= 2
            
        # Adjust based on efficiency
        if self.performance.average_cleaning_time < 15:
            base += 3
        elif self.performance.average_cleaning_time > 35:
            base -= 3
            
        # Adjust based on quality requirements
        if self.performance.quality_score_average >= 4.5:
            base -= 1  # High quality takes more time
            
        return max(5, min(25, base))
    
    def assign_room(self, room_number: str, assignment_type: RoomAssignmentType, 
                   priority: TaskPriority = TaskPriority.MEDIUM, 
                   special_instructions: Optional[str] = None) -> CleaningTask:
        """Assign a new cleaning task"""
        task = CleaningTask(
            task_id=f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{room_number}",
            room_number=room_number,
            assignment_type=assignment_type,
            priority=priority,
            estimated_duration_minutes=self._estimate_cleaning_time(assignment_type),
            assigned_time=datetime.utcnow(),
            special_instructions=special_instructions
        )
        
        self.current_assignment.queue_tasks.append(task)
        return task
    
    def _estimate_cleaning_time(self, room_type: RoomAssignmentType) -> int:
        """Estimate cleaning time based on room type and skills"""
        base_times = {
            RoomAssignmentType.STANDARD: 25,
            RoomAssignmentType.SUITE: 35,
            RoomAssignmentType.DELUXE: 40,
            RoomAssignmentType.VIP: 50,
            RoomAssignmentType.CONNECTING: 45,
            RoomAssignmentType.HANDICAPPED: 30
        }
        
        base_time = base_times.get(room_type, 30)
        
        # Adjust based on experience
        if self.skills.years_experience >= 10:
            base_time = int(base_time * 0.8)
        elif self.skills.years_experience >= 5:
            base_time = int(base_time * 0.9)
        elif self.skills.years_experience < 2:
            base_time = int(base_time * 1.2)
            
        # Adjust based on expertise
        if room_type in self.skills.expert_room_types:
            base_time = int(base_time * 0.85)
            
        return base_time

# Export list for easy importing
__all__ = [
    'HousekeepingStaff',
    'HousekeepingSkills',
    'HousekeepingPreferences', 
    'HousekeepingAssignment',
    'HousekeepingPerformance',
    'CleaningTask',
    'RoomAssignmentType',
    'CleaningStatus'
]