"""
Core business models module
Central location for all domain-specific business models
"""

from .staff import (
    Employee,
    Department,
    DepartmentType,
    EmploymentStatus,
    create_housekeeping_employee,
    create_fb_employee,
    create_front_office_employee,
)
from .guest import Guest, GuestStatus, GuestType
from .room import Room, RoomStatus, RoomType

__all__ = [
    "Employee",
    "Department",
    "DepartmentType",
    "EmploymentStatus",
    "Guest",
    "GuestStatus",
    "GuestType",
    "Room",
    "RoomStatus",
    "RoomType",
    "create_housekeeping_employee",
    "create_fb_employee",
    "create_front_office_employee",
]
