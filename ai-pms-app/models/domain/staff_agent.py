# app/models/domain/staff_agent.py
"""
Pydantic models for StaffAgent entities with department-specific validation.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field, validator, EmailStr
from pydantic.config import ConfigDict


class StaffAgentStatus(str, Enum):
    """Staff agent status enumeration"""
    READY = "ready"
    BUSY = "busy"
    OFFLINE = "offline"
    COORDINATING = "coordinating"
    TRAINING = "training"
    BREAK = "break"


class Department(str, Enum):
    """Department enumeration"""
    FRONT_OFFICE = "front_office"
    HOUSEKEEPING = "housekeeping"
    MAINTENANCE = "maintenance"
    FOOD_BEVERAGE = "food_beverage"
    SECURITY = "security"
    MANAGEMENT = "management"
    RESERVATIONS = "reservations"
    CONCIERGE = "concierge"


class StaffRole(str, Enum):
    """Staff role enumeration"""
    AGENT = "agent"
    SUPERVISOR = "supervisor"
    MANAGER = "manager"
    DIRECTOR = "director"
    SPECIALIST = "specialist"
    TRAINEE = "trainee"


class SkillLevel(str, Enum):
    """Skill level enumeration"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class StaffAgent(BaseModel):
    """
    Staff agent entity model with department-specific validation.
    """
    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        arbitrary_types_allowed=True,
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    # Core fields
    id: str = Field(..., description="Unique staff agent identifier")
    employee_id: str = Field(..., description="Employee ID from HR system")
    first_name: str = Field(..., min_length=1, max_length=50, description="First name")
    last_name: str = Field(..., min_length=1, max_length=50, description="Last name")
    email: EmailStr = Field(..., description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    
    # Department and role
    department: Department = Field(..., description="Department")
    role: StaffRole = Field(..., description="Staff role")
    supervisor_id: Optional[str] = Field(None, description="Supervisor agent ID")
    
    # Status and activity
    status: StaffAgentStatus = Field(StaffAgentStatus.OFFLINE, description="Current status")
    current_task_id: Optional[str] = Field(None, description="Currently assigned task ID")
    last_active_at: Optional[datetime] = Field(None, description="Last activity timestamp")
    shift_start: Optional[str] = Field(None, description="Shift start time (HH:MM)")
    shift_end: Optional[str] = Field(None, description="Shift end time (HH:MM)")
    
    # Skills and competencies
    skills: Dict[str, SkillLevel] = Field(default_factory=dict, description="Skills and levels")
    certifications: List[str] = Field(default_factory=list, description="Professional certifications")
    training_completed: List[str] = Field(default_factory=list, description="Completed training modules")
    
    # Performance metrics
    tasks_completed_today: int = Field(0, description="Tasks completed today")
    tasks_completed_week: int = Field(0, description="Tasks completed this week")
    average_task_duration: Optional[float] = Field(None, description="Average task duration in minutes")
    customer_satisfaction_score: Optional[float] = Field(None, ge=0, le=5, description="Customer satisfaction score")
    
    # Permissions and access
    permissions: List[str] = Field(default_factory=list, description="System permissions")
    system_access_level: int = Field(1, ge=1, le=5, description="System access level")
    
    # Metadata
    hire_date: Optional[datetime] = Field(None, description="Hire date")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    @validator('first_name', 'last_name')
    def validate_names(cls, v):
        """Validate name fields"""
        if not v or not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip().title()
    
    @validator('employee_id')
    def validate_employee_id(cls, v):
        """Validate employee ID"""
        if not v or not v.strip():
            raise ValueError('Employee ID cannot be empty')
        return v.strip()
    
    @validator('shift_start', 'shift_end')
    def validate_shift_times(cls, v):
        """Validate shift time format"""
        if v:
            try:
                datetime.strptime(v, '%H:%M')
            except ValueError:
                raise ValueError('Shift time must be in HH:MM format')
        return v
    
    @validator('skills')
    def validate_skills(cls, v):
        """Validate skills dictionary"""
        if v is None:
            return {}
        # Ensure all values are valid SkillLevel
        for skill, level in v.items():
            if not isinstance(level, SkillLevel) and level not in [e.value for e in SkillLevel]:
                raise ValueError(f'Invalid skill level: {level}')
        return v
    
    @validator('customer_satisfaction_score')
    def validate_satisfaction_score(cls, v):
        """Validate customer satisfaction score"""
        if v is not None and (v < 0 or v > 5):
            raise ValueError('Customer satisfaction score must be between 0 and 5')
        return v
    
    @validator('metadata')
    def validate_metadata(cls, v):
        """Validate metadata"""
        if v is None:
            return {}
        return v
    
    @property
    def full_name(self) -> str:
        """Get full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def is_on_shift(self) -> bool:
        """Check if agent is currently on shift"""
        if not self.shift_start or not self.shift_end:
            return True  # Assume always on shift if no times set
        
        now = datetime.utcnow().time()
        start = datetime.strptime(self.shift_start, '%H:%M').time()
        end = datetime.strptime(self.shift_end, '%H:%M').time()
        
        if start <= end:
            return start <= now <= end
        else:  # Overnight shift
            return now >= start or now <= end
    
    def model_dump(self, **kwargs) -> Dict[str, Any]:
        """Custom serialization for Neo4j storage"""
        data = super().model_dump(**kwargs)
        
        # Convert enums to strings
        enum_fields = ['status', 'department', 'role']
        for field in enum_fields:
            if field in data and hasattr(data[field], 'value'):
                data[field] = data[field].value
        
        # Convert skill levels to strings
        if 'skills' in data:
            data['skills'] = {
                skill: level.value if hasattr(level, 'value') else level
                for skill, level in data['skills'].items()
            }
        
        # Convert datetime to ISO format
        datetime_fields = ['created_at', 'updated_at', 'last_active_at', 'hire_date']
        for field in datetime_fields:
            if field in data and isinstance(data[field], datetime):
                data[field] = data[field].isoformat()
        
        return data


class StaffAgentCreate(BaseModel):
    """Model for creating new staff agents"""
    employee_id: str = Field(..., min_length=1)
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    email: EmailStr
    phone: Optional[str] = None
    department: Department
    role: StaffRole
    supervisor_id: Optional[str] = None
    shift_start: Optional[str] = None
    shift_end: Optional[str] = None
    skills: Dict[str, SkillLevel] = Field(default_factory=dict)
    certifications: List[str] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)
    hire_date: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class StaffAgentUpdate(BaseModel):
    """Model for updating staff agents"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department: Optional[Department] = None
    role: Optional[StaffRole] = None
    supervisor_id: Optional[str] = None
    status: Optional[StaffAgentStatus] = None
    current_task_id: Optional[str] = None
    shift_start: Optional[str] = None
    shift_end: Optional[str] = None
    skills: Optional[Dict[str, SkillLevel]] = None
    certifications: Optional[List[str]] = None
    training_completed: Optional[List[str]] = None
    permissions: Optional[List[str]] = None
    system_access_level: Optional[int] = Field(None, ge=1, le=5)
    customer_satisfaction_score: Optional[float] = Field(None, ge=0, le=5)
    metadata: Optional[Dict[str, Any]] = None


class StaffAgentQuery(BaseModel):
    """Model for staff agent queries"""
    department: Optional[Department] = None
    role: Optional[StaffRole] = None
    status: Optional[StaffAgentStatus] = None
    supervisor_id: Optional[str] = None
    has_skill: Optional[str] = None
    is_on_shift: Optional[bool] = None
    min_satisfaction_score: Optional[float] = Field(None, ge=0, le=5)