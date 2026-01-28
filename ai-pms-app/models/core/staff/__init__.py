"""
Unified Staff Models
Consolidated from all duplicate locations into single source of truth.

This module provides comprehensive staff modeling with department-specific specializations:
- Employee: Main staff model with composition
- Department: Organizational hierarchy model
- EmploymentStatus: Staff employment states
- Department-specific models: Housekeeping, Food & Beverage, Front Office
"""

# Core imports
from .employee_base import EmployeeBase, EmploymentStatus, ContactInfo, EmergencyContact
from .department import Department, DepartmentType, DepartmentStatus, DepartmentHead, create_department
from .common import (
    AvailabilityStatus, TaskPriority, ShiftType, ShiftSchedule, 
    WorkAssignment, PerformanceMetrics
)

# Department-specific imports
from .housekeeping_staff import HousekeepingStaff, HousekeepingSkills, HousekeepingAssignment, HousekeepingPerformance
from .fb_staff import FBStaff, ServiceSkills, KitchenSkills, FBAvailability, FBAssignment, FBPerformance
from .front_office_staff import FrontOfficeStaff, FrontOfficeSkills, FrontOfficeAssignment, FrontOfficePerformance

# Main unified imports
from .employee import (
    Employee, create_housekeeping_employee, create_fb_employee, create_front_office_employee
)

__all__ = [
    # Core base models
    'EmployeeBase', 'EmploymentStatus', 'ContactInfo', 'EmergencyContact',
    
    # Department models
    'Department', 'DepartmentType', 'DepartmentStatus', 'DepartmentHead', 'create_department',
    
    # Common models
    'AvailabilityStatus', 'TaskPriority', 'ShiftType', 'ShiftSchedule',
    'WorkAssignment', 'PerformanceMetrics',
    
    # Department-specific models
    'HousekeepingStaff', 'HousekeepingSkills', 'HousekeepingAssignment', 'HousekeepingPerformance',
    'FBStaff', 'ServiceSkills', 'KitchenSkills', 'FBAvailability', 'FBAssignment', 'FBPerformance',
    'FrontOfficeStaff', 'FrontOfficeSkills', 'FrontOfficeAssignment', 'FrontOfficePerformance',
    
    # Unified main model
    'Employee',
    
    # Factory functions
    'create_housekeeping_employee', 'create_fb_employee', 'create_front_office_employee',
]