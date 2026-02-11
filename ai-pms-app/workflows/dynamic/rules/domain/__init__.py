# ai-pms-app/workflows/dynamic/rules/domain/__init__.py
"""
Domain-specific workflow rules
Converted from hotel reasoning engine to simplified workflow rules
"""

from .staff_rules import StaffCoordinationRules
from .guest_rules import GuestServiceRules
from .room_rules import RoomManagementRules
from .reservation_rules import ReservationRules

__all__ = [
    'StaffCoordinationRules',
    'GuestServiceRules', 
    'RoomManagementRules',
    'ReservationRules'
]