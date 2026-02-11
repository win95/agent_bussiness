# ai-pms-app/workflows/dynamic/rules/domain/reservation_rules.py
"""
Reservation workflow rules
Extracted and converted from reservation service business rules
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, date, timedelta

from ..core.structures import WorkflowRule, create_rule
from ..core.pattern_matching import SimplePatternMatcher

logger = logging.getLogger(__name__)


class ReservationRules:
    """Reservation business rules for workflow decision making"""
    
    @staticmethod
    def validate_date_range(checkin: str, checkout: str) -> Tuple[bool, Optional[str]]:
        """Validate hotel date range constraints"""
        try:
            checkin_date = date.fromisoformat(checkin)
            checkout_date = date.fromisoformat(checkout)
            today = date.today()
            
            # Check-in date cannot be in the past
            if checkin_date < today:
                return False, "Check-in date cannot be in the past"
            
            # Check-out date must be after check-in date
            if checkout_date <= checkin_date:
                return False, "Check-out date must be after check-in date"
            
            # Maximum stay limit (30 days)
            if (checkout_date - checkin_date).days > 30:
                return False, "Maximum stay duration is 30 days"
            
            # Booking window (max 1 year in advance)
            if (checkin_date - today).days > 365:
                return False, "Booking date cannot be more than 1 year in advance"
            
            return True, None
            
        except ValueError as e:
            return False, f"Invalid date format: {e}"
    
    @staticmethod
    def validate_guest_count(count: int) -> Tuple[bool, Optional[str]]:
        """Validate guest count constraints"""
        if count < 1:
            return False, "At least 1 guest is required"
        elif count > 10:
            return False, "Maximum 10 guests allowed per booking"
        return True, None
    
    @staticmethod
    def get_date_validation_rule() -> WorkflowRule:
        """Rule for validating reservation dates"""
        return create_rule(
            id="reservation_date_validation",
            name="Reservation Date Validation",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_checkin_date"},
                    "subject": {"operator": "equals", "value": "reservation_request"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_checkout_date"},
                    "subject": {"operator": "equals", "value": "reservation_request"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "validate_constraint",
                    "data": {
                        "constraint_type": "date_range",
                        "validation_method": "business_rules"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "date_validation_required": True,
                        "validation_category": "reservation"
                    }
                }
            ],
            priority=1,
            confidence=0.95,
            category="reservation",
            description="Validate reservation date range against business constraints"
        )
    
    @staticmethod
    def get_guest_count_validation_rule() -> WorkflowRule:
        """Rule for validating guest count"""
        return create_rule(
            id="guest_count_validation",
            name="Guest Count Validation",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_guest_count"},
                    "subject": {"operator": "equals", "value": "reservation_request"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "validate_constraint",
                    "data": {
                        "constraint_type": "guest_count",
                        "max_allowed": 10,
                        "min_required": 1
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "guest_count_validated": True,
                        "occupancy_constraints_checked": True
                    }
                }
            ],
            priority=2,
            confidence=0.9,
            category="reservation",
            description="Validate guest count against occupancy limits"
        )
    
    @staticmethod
    def get_room_type_validation_rule() -> WorkflowRule:
        """Rule for validating room type availability"""
        return create_rule(
            id="room_type_validation",
            name="Room Type Validation",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_room_type"},
                    "subject": {"operator": "equals", "value": "reservation_request"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_available_rooms"},
                    "subject": {"operator": "equals", "value": "hotel"}
                },
                {
                    "object": {"operator": "greater_than", "value": 0}
                }
            ],
            actions=[
                {
                    "type": "validate_constraint",
                    "data": {
                        "constraint_type": "room_type",
                        "check_availability": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "room_type_validated": True,
                        "availability_confirmed": True
                    }
                }
            ],
            priority=2,
            confidence=0.85,
            category="reservation",
            description="Validate room type against available inventory"
        )
    
    @staticmethod
    def get_pricing_validation_rule() -> WorkflowRule:
        """Rule for validating pricing and payment"""
        return create_rule(
            id="pricing_validation",
            name="Pricing Validation",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_pricing_calculated"},
                    "subject": {"operator": "equals", "value": "reservation"}
                },
                {
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_payment_method"},
                    "subject": {"operator": "equals", "value": "guest"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "validate_constraint",
                    "data": {
                        "constraint_type": "pricing",
                        "validate_payment": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "pricing_validated": True,
                        "payment_method_verified": True
                    }
                }
            ],
            priority=3,
            confidence=0.8,
            category="reservation",
            description="Validate pricing calculations and payment methods"
        )
    
    @staticmethod
    def get_cancellation_policy_rule() -> WorkflowRule:
        """Rule for applying cancellation policies"""
        return create_rule(
            id="cancellation_policy",
            name="Cancellation Policy Application",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_cancellation_terms"},
                    "subject": {"operator": "equals", "value": "reservation"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "update_state",
                    "data": {
                        "cancellation_policy_applied": True,
                        "policy_terms_confirmed": True
                    }
                }
            ],
            priority=4,
            confidence=0.7,
            category="reservation",
            description="Apply appropriate cancellation policies to reservations"
        )
    
    @staticmethod
    def get_group_reservation_rule() -> WorkflowRule:
        """Rule for handling group reservations"""
        return create_rule(
            id="group_reservation_handling",
            name="Group Reservation Processing",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "is_group_reservation"},
                    "subject": {"operator": "equals", "value": "reservation_request"}
                },
                {
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_multiple_rooms"},
                    "subject": {"operator": "equals", "value": "reservation_request"}
                },
                {
                    "object": {
                        "operator": "greater_than",
                        "value": 1
                    }
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "department": "FD",
                        "action": "group_reservation_processing",
                        "special_handling": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "group_processing_active": True,
                        "block_reservation_created": True
                    }
                }
            ],
            priority=2,
            confidence=0.8,
            category="reservation",
            description="Special processing for group reservations"
        )
    
    @staticmethod
    def get_all_reservation_rules() -> List[WorkflowRule]:
        """Get all reservation business rules"""
        return [
            ReservationRules.get_date_validation_rule(),
            ReservationRules.get_guest_count_validation_rule(),
            ReservationRules.get_room_type_validation_rule(),
            ReservationRules.get_pricing_validation_rule(),
            ReservationRules.get_cancellation_policy_rule(),
            ReservationRules.get_group_reservation_rule()
        ]
    
    @staticmethod
    def validate_reservation_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate complete reservation data"""
        errors = []
        
        # Validate dates
        if "checkin_date" in data and "checkout_date" in data:
            valid, error = ReservationRules.validate_date_range(
                data["checkin_date"], data["checkout_date"]
            )
            if not valid and error:
                errors.append(error)
        
        # Validate guest count
        if "adults" in data:
            total_guests = data.get("adults", 0) + data.get("children", 0)
            valid, error = ReservationRules.validate_guest_count(total_guests)
            if not valid and error:
                errors.append(error)
        
        # Validate email format
        if "guest_email" in data:
            email = data["guest_email"]
            import re
            pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
            if not re.match(pattern, email):
                errors.append("Invalid email format")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def get_rules_by_priority(min_priority: int = 1, max_priority: int = 5) -> List[WorkflowRule]:
        """Get reservation rules within priority range"""
        all_rules = ReservationRules.get_all_reservation_rules()
        return [
            rule for rule in all_rules 
            if min_priority <= rule.priority <= max_priority
        ]
    
    @staticmethod
    def get_rules_by_category(category: str) -> List[WorkflowRule]:
        """Get reservation rules by category"""
        all_rules = ReservationRules.get_all_reservation_rules()
        return [rule for rule in all_rules if rule.category == category]