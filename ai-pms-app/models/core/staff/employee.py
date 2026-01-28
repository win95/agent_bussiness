"""
Unified Employee Model
Consolidated from multiple duplicate locations:
- models/staff/employee.py
- domain/models/staff/employee.py  
- app/domain/models/staff/employee.py

This is the main Employee model that should be used throughout the application.
It consolidates all duplicate implementations into a single source of truth.
"""
from datetime import datetime, date
from typing import List, Optional, Dict, Any, Union
from enum import Enum
from pydantic import BaseModel, Field, validator

from .employee_base import EmployeeBase, EmploymentStatus
from .department import Department, DepartmentType
from .common import ShiftSchedule, AvailabilityStatus, TaskPriority
from .housekeeping_staff import HousekeepingStaff
from .fb_staff import FBStaff
from .front_office_staff import FrontOfficeStaff

class Employee(BaseModel):
    """
    Unified Employee model representing all hotel staff
    Consolidates all duplicate implementations into single source of truth
    Uses composition to include department-specific details
    """
    # Base employee information (flattened from EmployeeBase)
    employee_id: str = Field(..., description="Unique employee identifier")
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    preferred_name: Optional[str] = Field(None, max_length=100)
    email: str = Field(..., pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    phone: str = Field(..., min_length=10, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    
    # Personal details
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(None, pattern=r'^(male|female|other|prefer_not_to_say)$')
    national_id: Optional[str] = None
    
    # Employment details
    employee_number: Optional[str] = None
    department: DepartmentType
    job_title: str
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE
    employment_type: str = Field(..., pattern=r'^(full_time|part_time|contract|seasonal|intern)$')
    hire_date: date
    termination_date: Optional[date] = None
    last_review_date: Optional[date] = None
    next_review_date: Optional[date] = None
    
    # Compensation
    salary: Optional[float] = Field(None, ge=0)
    hourly_rate: Optional[float] = Field(None, ge=0)
    currency: str = "USD"
    
    # Work schedule
    shift_schedule: Optional[ShiftSchedule] = None
    availability_status: AvailabilityStatus = AvailabilityStatus.AVAILABLE
    
    # Department-specific data (only one should be populated based on department)
    housekeeping_data: Optional[HousekeepingStaff] = None
    fb_data: Optional[FBStaff] = None
    front_office_data: Optional[FrontOfficeStaff] = None
    
    # Common fields (simplified versions)
    skills: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    performance_rating: float = Field(ge=1.0, le=5.0, default=3.0)
    current_workload: int = Field(default=0, ge=0)
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)
    
    # Emergency contacts
    emergency_contacts: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    last_updated_by: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }
        use_enum_values = True
    
    @validator('termination_date')
    def validate_termination_date(cls, v, values):
        if v and 'hire_date' in values and v <= values['hire_date']:
            raise ValueError('Termination date must be after hire date')
        return v
    
    @property
    def full_name(self) -> str:
        """Get employee full name"""
        if self.middle_name:
            return f"{self.first_name} {self.middle_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"
    
    @property
    def is_active(self) -> bool:
        """Check if employee is currently active"""
        return self.employment_status == EmploymentStatus.ACTIVE
    
    @property
    def display_name(self) -> str:
        """Get display name with title"""
        if self.preferred_name:
            return f"{self.preferred_name} {self.last_name[0]}."
        return f"{self.first_name} {self.last_name[0]}."
    
    def get_department_specific_data(self) -> Optional[Union[HousekeepingStaff, FBStaff, FrontOfficeStaff]]:
        """Get department-specific data for this employee"""
        if self.department == DepartmentType.HOUSEKEEPING:
            return self.housekeeping_data
        elif self.department == DepartmentType.FOOD_BEVERAGE:
            return self.fb_data
        elif self.department == DepartmentType.FRONT_OFFICE:
            return self.front_office_data
        return None
    
    def update_performance_metrics(self):
        """Update performance metrics based on department-specific data"""
        dept_data = self.get_department_specific_data()
        if not dept_data:
            return
        
        # Update efficiency score
        self.efficiency_score = dept_data.efficiency_score
        
        # Update current workload
        if hasattr(dept_data, 'current_assignment'):
            self.current_workload = dept_data.current_assignment.current_workload
        
        # Update performance rating
        if hasattr(dept_data, 'performance'):
            perf = dept_data.performance
            # Create a weighted average of performance metrics
            metrics = []
            if hasattr(perf, 'customer_satisfaction_score'):
                metrics.append(perf.customer_satisfaction_score)
            if hasattr(perf, 'quality_score_average'):
                metrics.append(perf.quality_score_average)
            if hasattr(perf, 'inspection_pass_rate'):
                metrics.append(perf.inspection_pass_rate * 5)  # Convert to 5-point scale
            
            if metrics:
                self.performance_rating = sum(metrics) / len(metrics)
    
    def add_skill(self, skill: str):
        """Add a skill to employee"""
        if skill not in self.skills:
            self.skills.append(skill)
            self.updated_at = datetime.utcnow()
    
    def add_certification(self, certification: str):
        """Add a certification to employee"""
        if certification not in self.certifications:
            self.certifications.append(certification)
            self.updated_at = datetime.utcnow()
    
    def update_status(self, status: EmploymentStatus, updated_by: str):
        """Update employment status"""
        self.employment_status = status
        self.last_updated_by = updated_by
        self.updated_at = datetime.utcnow()
        
        if status == EmploymentStatus.TERMINATED:
            self.termination_date = date.today()
    
    def assign_task(self, task_data: Dict[str, Any]) -> bool:
        """Assign a task based on department"""
        dept_data = self.get_department_specific_data()
        if not dept_data:
            return False
        
        # Department-specific task assignment logic would go here
        # This is a placeholder for the actual implementation
        self.current_workload += 1
        self.updated_at = datetime.utcnow()
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with department-specific data flattened"""
        result = self.dict(exclude={'housekeeping_data', 'fb_data', 'front_office_data'})
        
        # Add department-specific data flattened
        dept_data = self.get_department_specific_data()
        if dept_data:
            dept_dict = dept_data.dict()
            # Remove common fields that are already in the main model
            for field in ['employee_id', 'first_name', 'last_name', 'email', 'phone', 
                         'department', 'job_title', 'employment_status']:
                dept_dict.pop(field, None)
            result.update({f"dept_{k}": v for k, v in dept_dict.items()})
        
        return result

# Factory functions for creating employees
def create_housekeeping_employee(**kwargs) -> Employee:
    """Factory function to create a housekeeping employee"""
    from .housekeeping_staff import HousekeepingStaff
    
    housekeeping_data = HousekeepingStaff(**{k: v for k, v in kwargs.items() 
                                             if k in HousekeepingStaff.__fields__})
    return Employee(
        department=DepartmentType.HOUSEKEEPING,
        housekeeping_data=housekeeping_data,
        **{k: v for k, v in kwargs.items() if k not in HousekeepingStaff.__fields__}
    )

def create_fb_employee(**kwargs) -> Employee:
    """Factory function to create a food & beverage employee"""
    from .fb_staff import FBStaff
    
    fb_data = FBStaff(**{k: v for k, v in kwargs.items() 
                        if k in FBStaff.__fields__})
    return Employee(
        department=DepartmentType.FOOD_BEVERAGE,
        fb_data=fb_data,
        **{k: v for k, v in kwargs.items() if k not in FBStaff.__fields__}
    )

def create_front_office_employee(**kwargs) -> Employee:
    """Factory function to create a front office employee"""
    from .front_office_staff import FrontOfficeStaff
    
    front_office_data = FrontOfficeStaff(**{k: v for k, v in kwargs.items() 
                                           if k in FrontOfficeStaff.__fields__})
    return Employee(
        department=DepartmentType.FRONT_OFFICE,
        front_office_data=front_office_data,
        **{k: v for k, v in kwargs.items() if k not in FrontOfficeStaff.__fields__}
    )

# Export list for easy importing
__all__ = [
    'Employee',
    'create_housekeeping_employee',
    'create_fb_employee', 
    'create_front_office_employee'
]