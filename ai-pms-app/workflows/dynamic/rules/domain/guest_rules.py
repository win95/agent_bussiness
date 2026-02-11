# ai-pms-app/workflows/dynamic/rules/domain/guest_rules.py
"""
Guest service workflow rules
Converted from hotel reasoning engine to simplified workflow rules
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from ..core.structures import WorkflowRule, create_rule
from ..core.pattern_matching import SimplePatternMatcher

logger = logging.getLogger(__name__)


class GuestServiceRules:
    """Guest service rules for workflow decision making"""
    
    @staticmethod
    def get_vip_guest_priority_rule() -> WorkflowRule:
        """Rule for prioritizing VIP guests"""
        return create_rule(
            id="vip_guest_priority",
            name="VIP Guest Priority Service",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "is_vip_guest"},
                    "subject": {"operator": "equals", "value": "guest"}
                },
                {
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_service_request"},
                    "subject": {"operator": "equals", "value": "guest"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "set_priority",
                    "data": {
                        "priority": 1,
                        "reason": "vip_guest"
                    }
                },
                {
                    "type": "route_request",
                    "data": {
                        "department": "FD",
                        "priority_handling": "vip_protocol"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "vip_service_active": True,
                        "enhanced_service_level": True
                    }
                }
            ],
            priority=1,
            confidence=0.9,
            category="guest_service",
            description="Provide priority service to VIP guests"
        )
    
    @staticmethod
    def get_loyalty_tier_upgrade_rule() -> WorkflowRule:
        """Rule for room upgrade opportunities based on loyalty tier"""
        return create_rule(
            id="loyalty_upgrade_opportunity",
            name="Loyalty Tier Room Upgrade",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "is_loyalty_tier"},
                    "subject": {"operator": "equals", "value": "guest"}
                },
                {
                    "object": {
                        "operator": "in_list",
                        "value": ["gold", "platinum"]
                    }
                },
                {
                    "predicate": {"operator": "equals", "value": "has_standard_room"},
                    "subject": {"operator": "equals", "value": "guest_booking"}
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
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "department": "FD",
                        "action": "offer_upgrade"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "upgrade_offered": True,
                        "upgrade_reason": "loyalty_tier"
                    }
                }
            ],
            priority=3,
            confidence=0.75,
            category="guest_service",
            description="Offer room upgrades to high-tier loyalty guests"
        )
    
    @staticmethod
    def get_service_request_routing_rule() -> WorkflowRule:
        """Rule for routing service requests to appropriate departments"""
        return create_rule(
            id="service_request_routing",
            name="Service Request Routing",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_service_type"},
                    "subject": {"operator": "equals", "value": "service_request"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "routing_logic": "service_type_based"
                    }
                }
            ],
            priority=2,
            confidence=0.8,
            category="guest_service",
            description="Route service requests based on type and priority"
        )
    
    @staticmethod
    def get_guest_satisfaction_rule() -> WorkflowRule:
        """Rule for maintaining guest satisfaction"""
        return create_rule(
            id="guest_satisfaction",
            name="Guest Satisfaction Monitoring",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_satisfaction_score"},
                    "subject": {"operator": "equals", "value": "guest"}
                },
                {
                    "object": {
                        "operator": "less_than",
                        "value": 0.8
                    }
                },
                {
                    "predicate": {"operator": "equals", "value": "requires_follow_up"},
                    "subject": {"operator": "equals", "value": "guest_interaction"}
                }
            ],
            actions=[
                {
                    "type": "set_priority",
                    "data": {
                        "priority": 2,
                        "reason": "satisfaction_recovery"
                    }
                },
                {
                    "type": "route_request",
                    "data": {
                        "department": "CS",
                        "action": "guest_recovery"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "satisfaction_protocol_active": True,
                        "follow_up_required": True
                    }
                }
            ],
            priority=4,
            confidence=0.7,
            category="guest_service",
            description="Monitor and improve guest satisfaction scores"
        )
    
    @staticmethod
    def get_personalized_service_rule() -> WorkflowRule:
        """Rule for providing personalized guest services"""
        return create_rule(
            id="personalized_service",
            name="Personalized Guest Service",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_preferences"},
                    "subject": {"operator": "equals", "value": "guest_profile"}
                },
                {
                    "object": {"operator": "exists", "value": ""}
                }
            },
                {
                    "predicate": {"operator": "equals", "value": "has_stay_history"},
                    "subject": {"operator": "equals", "value": "guest"}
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
                    "type": "update_state",
                    "data": {
                        "personalization_active": True,
                        "service_customization": True
                    }
                }
            ],
            priority=3,
            confidence=0.8,
            category="guest_service",
            description="Provide personalized services based on guest preferences and history"
        )
    
    @staticmethod
    def get_emergency_service_rule() -> WorkflowRule:
        """Rule for emergency service requests"""
        return create_rule(
            id="emergency_service",
            name="Emergency Service Protocol",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "is_emergency_type"},
                    "subject": {"operator": "equals", "value": "service_request"}
                },
                {
                    "object": {
                        "operator": "in_list",
                        "value": ["medical", "safety", "security", "maintenance_critical"]
                    }
                }
            ],
            actions=[
                {
                    "type": "set_priority",
                    "data": {
                        "priority": 1,
                        "reason": "emergency_service"
                    }
                },
                {
                    "type": "route_request",
                    "data": {
                        "department": "SEC",
                        "priority": "emergency",
                        "escalation_immediate": True
                    }
                },
                {
                    "type": "assign_staff",
                    "data": {
                        "selection_criteria": "emergency_qualified",
                        "response_time_target": 2  # minutes
                    }
                }
            ],
            priority=1,
            confidence=0.95,
            category="guest_service",
            description="Immediate response to emergency service requests"
        )
    
    @staticmethod
    def get_all_guest_rules() -> List[WorkflowRule]:
        """Get all guest service rules"""
        return [
            GuestServiceRules.get_vip_guest_priority_rule(),
            GuestServiceRules.get_loyalty_tier_upgrade_rule(),
            GuestServiceRules.get_service_request_routing_rule(),
            GuestServiceRules.get_guest_satisfaction_rule(),
            GuestServiceRules.get_personalized_service_rule(),
            GuestServiceRules.get_emergency_service_rule()
        ]
    
    @staticmethod
    def get_rules_by_priority(min_priority: int = 1, max_priority: int = 5) -> List[WorkflowRule]:
        """Get guest service rules within priority range"""
        all_rules = GuestServiceRules.get_all_guest_rules()
        return [
            rule for rule in all_rules 
            if min_priority <= rule.priority <= max_priority
        ]
    
    @staticmethod
    def get_rules_by_category(category: str) -> List[WorkflowRule]:
        """Get guest service rules by category"""
        all_rules = GuestServiceRules.get_all_guest_rules()
        return [rule for rule in all_rules if rule.category == category]