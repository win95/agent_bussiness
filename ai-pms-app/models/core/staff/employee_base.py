"""
Base employee models and common structures
Consolidated from multiple locations:
- models/staff/employee_base.py
- domain/models/staff/employee_base.py  
- app/domain/models/staff/employee_base.py
"""
from datetime import date
from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field

class EmploymentStatus(str, Enum):
    """Employment status options"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    TERMINATED = "terminated"
    RETIRED = "retired"
    SUSPENDED = "suspended"

class ContactInfo(BaseModel):
    """Contact information for employees"""
    email: str = Field(..., pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    phone: str = Field(..., min_length=10, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None

class EmergencyContact(BaseModel):
    """Emergency contact information"""
    name: str = Field(..., min_length=1, max_length=100)
    relationship: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., min_length=10, max_length=20)
    email: Optional[str] = Field(None, pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    address: Optional[str] = None

class EmployeeBase(BaseModel):
    """Base employee model with common fields"""
    # Basic information
    employee_id: str = Field(..., description="Unique employee identifier")
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    preferred_name: Optional[str] = Field(None, max_length=100)
    
    # Contact information
    contact: ContactInfo
    
    # Personal information
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(None, pattern=r'^(male|female|other|prefer_not_to_say)$')
    national_id: Optional[str] = None  # SSN, etc.
    
    # Employment details
    employee_number: Optional[str] = None
    job_title: str = Field(..., min_length=1, max_length=100)
    department: str = Field(..., min_length=1, max_length=100)
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE
    employment_type: str = Field(..., pattern=r'^(full_time|part_time|contract|seasonal|intern)$')
    
    # Dates
    hire_date: date
    termination_date: Optional[date] = None
    last_review_date: Optional[date] = None
    next_review_date: Optional[date] = None
    
    # Compensation
    salary: Optional[float] = Field(None, ge=0)
    hourly_rate: Optional[float] = Field(None, ge=0)
    currency: str = "USD"
    
    # Emergency contacts
    emergency_contacts: List[EmergencyContact] = Field(default_factory=list)
    
    # Properties
    @property
    def full_name(self) -> str:
        """Get employee full name"""
        if self.middle_name:
            return f"{self.first_name} {self.middle_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"
    
    @property
    def display_name(self) -> str:
        """Get display name (preferred name if available)"""
        if self.preferred_name:
            return f"{self.preferred_name} {self.last_name}"
        return self.full_name
    
    @property
    def is_active(self) -> bool:
        """Check if employee is currently active"""
        return self.employment_status == EmploymentStatus.ACTIVE

# Export list for easy importing
__all__ = [
    'EmployeeBase',
    'EmploymentStatus',
    'ContactInfo',
    'EmergencyContact'
]