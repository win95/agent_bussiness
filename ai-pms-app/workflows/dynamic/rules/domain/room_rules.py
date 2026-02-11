# ai-pms-app/workflows/dynamic/rules/domain/room_rules.py
"""
Room management workflow rules
Converted from hotel reasoning engine to simplified workflow rules
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from ..core.structures import WorkflowRule, create_rule
from ..core.pattern_matching import SimplePatternMatcher

logger = logging.getLogger(__name__)


class RoomManagementRules:
    """Room management rules for workflow decision making"""
    
    @staticmethod
    def get_optimal_room_allocation_rule() -> WorkflowRule:
        """Rule for optimal room allocation based on guest preferences"""
        return create_rule(
            id="optimal_room_allocation",
            name="Optimal Room Allocation",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_room_preferences"},
                    "subject": {"operator": "equals", "value": "guest_profile"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_available_rooms"},
                    "subject": {"operator": "equals", "value": "hotel"}
                },
                {
                    "object": {
                        "operator": "greater_than",
                        "value": 0
                    }
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "department": "FD",
                        "action": "allocate_optimal_room"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "room_allocation_method": "preference_based",
                        "optimization_applied": True
                    }
                }
            ],
            priority=2,
            confidence=0.8,
            category="room_management",
            description="Allocate rooms based on guest preferences and availability"
        )
    
    @staticmethod
    def get_room_maintenance_priority_rule() -> WorkflowRule:
        """Rule for prioritizing room maintenance"""
        return create_rule(
            id="room_maintenance_priority",
            name="Room Maintenance Priority",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "requires_maintenance"},
                    "subject": {"operator": "pattern", "value": "room_*"}
                },
                {
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_maintenance_priority"},
                    "subject": {"operator": "pattern", "value": "room_*"}
                },
                {
                    "object": {
                        "operator": "greater_than",
                        "value": 2
                    }
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "department": "MT",
                        "action": "schedule_maintenance",
                        "priority": "high"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "maintenance_scheduled": True,
                        "room_status": "maintenance_pending"
                    }
                }
            ],
            priority=1,
            confidence=0.9,
            category="room_management",
            description="Prioritize maintenance for high-priority rooms"
        )
    
    @staticmethod
    def get_room_status_update_rule() -> WorkflowRule:
        """Rule for updating room status based on events"""
        return create_rule(
            id="room_status_update",
            name="Room Status Update",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_status_change"},
                    "subject": {"operator": "pattern", "value": "room_*"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "update_state",
                    "data": {
                        "room_status_updated": True,
                        "status_change_timestamp": datetime.utcnow().isoformat()
                    }
                }
            ],
            priority=3,
            confidence=0.7,
            category="room_management",
            description="Update room status based on housekeeping and guest events"
        )
    
    @staticmethod
    def get_room_upgrade_eligibility_rule() -> WorkflowRule:
        """Rule for determining room upgrade eligibility"""
        return create_rule(
            id="room_upgrade_eligibility",
            name="Room Upgrade Eligibility",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_current_booking"},
                    "subject": {"operator": "equals", "value": "guest"}
                },
                {
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_upgrade_rooms_available"},
                    "subject": {"operator": "equals", "value": "hotel"}
                },
                {
                    "object": {
                        "operator": "greater_than",
                        "value": 0
                    }
                },
                {
                    "predicate": {"operator": "equals", "value": "is_loyalty_tier"},
                    "subject": {"operator": "equals", "value": "guest"}
                },
                {
                    "object": {
                        "operator": "in_list",
                        "value": ["gold", "platinum"]
                    }
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "department": "FD",
                        "action": "process_upgrade_request"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "upgrade_eligibility_confirmed": True,
                        "upgrade_reason": "loyalty_tier"
                    }
                }
            ],
            priority=2,
            confidence=0.75,
            category="room_management",
            description="Check eligibility for room upgrades based on loyalty and availability"
        )
    
    @staticmethod
    def get_room_cleaning_priority_rule() -> WorkflowRule:
        """Rule for prioritizing room cleaning"""
        return create_rule(
            id="room_cleaning_priority",
            name="Room Cleaning Priority",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "requires_cleaning"},
                    "subject": {"operator": "pattern", "value": "room_*"}
                },
                {
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_checkin_time"},
                    "subject": {"operator": "pattern", "value": "room_*"}
                },
                {
                    "object": {
                        "operator": "less_than",
                        "value": 4  # hours
                    }
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "department": "HK",
                        "action": "priority_cleaning",
                        "time_sensitive": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "cleaning_priority_set": True,
                        "cleaning_time_constraint": True
                    }
                }
            ],
            priority=1,
            confidence=0.85,
            category="room_management",
            description="Prioritize cleaning for rooms with imminent check-ins"
        )
    
    @staticmethod
    def get_room_capacity_validation_rule() -> WorkflowRule:
        """Rule for validating room capacity against guest count"""
        return create_rule(
            id="room_capacity_validation",
            name="Room Capacity Validation",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_guest_count"},
                    "subject": {"operator": "equals", "value": "booking_request"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_room_capacity"},
                    "subject": {"operator": "pattern", "value": "room_*"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "validate_constraint",
                    "data": {
                        "constraint_type": "room_capacity",
                        "validation_required": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "capacity_validated": True,
                        "validation_result": "pending"
                    }
                }
            ],
            priority=4,
            confidence=0.9,
            category="room_management",
            description="Validate that room capacity matches guest count"
        )
    
    @staticmethod
    def get_all_room_rules() -> List[WorkflowRule]:
        """Get all room management rules"""
        return [
            RoomManagementRules.get_optimal_room_allocation_rule(),
            RoomManagementRules.get_room_maintenance_priority_rule(),
            RoomManagementRules.get_room_status_update_rule(),
            RoomManagementRules.get_room_upgrade_eligibility_rule(),
            RoomManagementRules.get_room_cleaning_priority_rule(),
            RoomManagementRules.get_room_capacity_validation_rule()
        ]
    
    @staticmethod
    def get_rules_by_priority(min_priority: int = 1, max_priority: int = 5) -> List[WorkflowRule]:
        """Get room management rules within priority range"""
        all_rules = RoomManagementRules.get_all_room_rules()
        return [
            rule for rule in all_rules 
            if min_priority <= rule.priority <= max_priority
        ]
    
    @staticmethod
    def get_rules_by_category(category: str) -> List[WorkflowRule]:
        """Get room management rules by category"""
        all_rules = RoomManagementRules.get_all_room_rules()
        return [rule for rule in all_rules if rule.category == category]