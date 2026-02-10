"""
Simplified Staff management models for API testing
Basic model definitions for employee and department data
"""

from datetime import datetime
from typing import Dict, Any
from enum import Enum


class DepartmentType(str, Enum):
    FRONT_OFFICE = "FRONT_OFFICE"
    HOUSEKEEPING = "HOUSEKEEPING"
    FOOD_BEVERAGE = "FOOD_BEVERAGE"


class AvailabilityStatus(str, Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    OFF_DUTY = "off_duty"
    UNAVAILABLE = "unavailable"


class EmploymentStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    TERMINATED = "terminated"


class Employee:
    """Simplified employee class for staff management"""

    def __init__(
        self,
        employee_id: str,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        department: str,
        job_title: str,
        hire_date: str,
        availability_status: str = "available",
        employment_status: str = "active",
    ):
        self.employee_id = employee_id
        self.first_name = first_name
        self.last_name = last_name
        self.full_name = f"{first_name} {last_name}"
        self.email = email
        self.phone = phone
        self.department = department
        self.job_title = job_title
        self.hire_date = hire_date
        self.availability_status = availability_status
        self.employment_status = employment_status
        self.efficiency_score = 85.0
        self.current_workload = 1
        self.performance_rating = "good"
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def assign_task(self, task_data: Dict[str, Any]) -> bool:
        """Simplified task assignment"""
        try:
            if self.current_workload >= 10:
                return False
            self.current_workload += 1
            self.updated_at = datetime.utcnow()
            return True
        except Exception:
            return False

    def update_performance_metrics(self):
        """Simplified performance update"""
        if self.efficiency_score >= 90:
            self.performance_rating = "excellent"
        elif self.efficiency_score >= 80:
            self.performance_rating = "good"
        elif self.efficiency_score >= 70:
            self.performance_rating = "average"
        else:
            self.performance_rating = "poor"
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """Convert employee to dictionary"""
        return {
            "employee_id": self.employee_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "department": self.department,
            "job_title": self.job_title,
            "hire_date": self.hire_date,
            "availability_status": self.availability_status,
            "employment_status": self.employment_status,
            "efficiency_score": self.efficiency_score,
            "current_workload": self.current_workload,
            "performance_rating": self.performance_rating,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Department:
    """Simplified department class for staff management"""

    def __init__(
        self,
        department_id: str,
        name: str,
        department_type: str,
        status: str = "active",
        budgeted_positions: int = 10,
        staffing_level: int = 8,
    ):
        self.department_id = department_id
        self.name = name
        self.department_type = department_type
        self.status = status
        self.budgeted_positions = budgeted_positions
        self.staffing_level = staffing_level
        self.filled_positions = staffing_level
        self.display_name = name
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """Convert department to dictionary"""
        return {
            "department_id": self.department_id,
            "name": self.name,
            "display_name": self.display_name,
            "department_type": self.department_type,
            "status": self.status,
            "budgeted_positions": self.budgeted_positions,
            "staffing_level": self.staffing_level,
            "filled_positions": self.filled_positions,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


def create_housekeeping_employee(**kwargs) -> Employee:
    """Create a housekeeping employee"""
    employee = Employee(**kwargs)
    employee.job_title = "Housekeeping Attendant"
    return employee


def create_fb_employee(**kwargs) -> Employee:
    """Create a food & beverage employee"""
    employee = Employee(**kwargs)
    employee.job_title = "Restaurant Server"
    return employee


def create_front_office_employee(**kwargs) -> Employee:
    """Create a front office employee"""
    employee = Employee(**kwargs)
    employee.job_title = "Front Desk Agent"
    return employee


def create_department(**kwargs) -> Department:
    """Create a new department"""
    return Department(**kwargs)
