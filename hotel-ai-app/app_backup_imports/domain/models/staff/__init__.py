"""
Staff models module - Hotel AI Human-Employee Relationship Ontology

This module provides comprehensive models for hotel staff management across all departments.
It integrates with the real-time agent status system and provides a foundation for
workforce analytics and management.

Main Components:
- Department: Organizational hierarchy and structure
- Employee: Complete employee profiles with department-specific extensions
- Common: Shared models and enums across all departments
- Department-specific models: housekeeping, food_beverage, front_office

Usage:
    from app.models.staff import Employee, create_housekeeping_employee
    
    # Create a housekeeping employee
    employee = create_housekeeping_employee(
        employee_id="HK001",
        first_name="John",
        last_name="Doe",
        email="john.doe@hotel.com",
        phone="+1234567890",
        job_title="Housekeeper",
        hire_date="2024-01-15"
    )
"""

# Import the main models that should be used by external code
from .employee import (
    Employee,
    DepartmentType,
    create_housekeeping_employee,
    create_fb_employee,
    create_front_office_employee
)

from .department import (
    Department,
    DepartmentType,
    DepartmentStatus,
    DepartmentHead,
    create_department
)

from .employee_base import (
    EmployeeBase,
    EmploymentStatus,
    ContactInfo,
    EmergencyContact
)

from .common import (
    ShiftSchedule,
    AvailabilityStatus,
    TaskPriority,
    WorkAssignment,
    PerformanceMetrics
)

# Department-specific models for advanced usage
from .housekeeping_staff import (
    HousekeepingStaff,
    HousekeepingSkills,
    HousekeepingPreferences,
    HousekeepingAssignment,
    HousekeepingPerformance,
    CleaningTask,
    RoomAssignmentType,
    CleaningStatus
)

from .fb_staff import (
    FBStaff,
    ServiceSkills,
    KitchenSkills,
    FBAvailability,
    FBAssignment,
    FBPerformance,
    Order,
    MenuItem,
    ServiceRoleType,
    KitchenRoleType,
    ServiceAreaType,
    OrderType
)

from .front_office_staff import (
    FrontOfficeStaff,
    FrontOfficeSkills,
    FrontOfficeAssignment,
    FrontOfficePerformance,
    Reservation,
    GuestRequest,
    FrontOfficeRoleType,
    GuestRequestType,
    RoomType
)

# Export list for easy importing
__all__ = [
    # Main models (most commonly used)
    'Employee',
    'Department',
    'EmployeeBase',
    
    # Enums and types
    'DepartmentType',
    'DepartmentStatus',
    'EmploymentStatus',
    'AvailabilityStatus',
    'TaskPriority',
    
    # Factory functions
    'create_housekeeping_employee',
    'create_fb_employee',
    'create_front_office_employee',
    'create_department',
    
    # Common models
    'ShiftSchedule',
    'WorkAssignment',
    'PerformanceMetrics',
    'ContactInfo',
    'EmergencyContact',
    'DepartmentHead',
    
    # Housekeeping models
    'HousekeepingStaff',
    'HousekeepingSkills',
    'HousekeepingPreferences',
    'HousekeepingAssignment',
    'HousekeepingPerformance',
    'CleaningTask',
    'RoomAssignmentType',
    'CleaningStatus',
    
    # Food & Beverage models
    'FBStaff',
    'ServiceSkills',
    'KitchenSkills',
    'FBAvailability',
    'FBAssignment',
    'FBPerformance',
    'Order',
    'MenuItem',
    'ServiceRoleType',
    'KitchenRoleType',
    'ServiceAreaType',
    'OrderType',
    
    # Front Office models
    'FrontOfficeStaff',
    'FrontOfficeSkills',
    'FrontOfficeAssignment',
    'FrontOfficePerformance',
    'Reservation',
    'GuestRequest',
    'FrontOfficeRoleType',
    'GuestRequestType',
    'RoomType',
    
    # Neo4j and Real-time Integration
    'StaffNeo4jManager',
    'StaffEventEmitter',
    'StaffRealtimeManager',
    'RelationshipType',
    'NodeLabel',
    'StaffEventType'
]

# Convenience functions for quick employee creation
def create_employee(department: str, **kwargs) -> Employee:
    """
    Generic employee factory function that routes to the appropriate department-specific factory
    
    Args:
        department: Department type (housekeeping, food_beverage, front_office)
        **kwargs: Employee attributes
    
    Returns:
        Employee instance with department-specific data
    """
    if department == DepartmentType.HOUSEKEEPING:
        return create_housekeeping_employee(**kwargs)
    elif department == DepartmentType.FOOD_BEVERAGE:
        return create_fb_employee(**kwargs)
    elif department == DepartmentType.FRONT_OFFICE:
        return create_front_office_employee(**kwargs)
    else:
        raise ValueError(f"Unsupported department type: {department}")

# Add the generic factory to exports
__all__.append('create_employee')