# ai-pms-app/workflows/dynamic/rules/domain/staff_rules.py
"""
Staff coordination workflow rules
Converted from hotel reasoning engine to simplified workflow rules
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from ..core.structures import WorkflowRule, create_rule
from ..core.pattern_matching import SimplePatternMatcher

logger = logging.getLogger(__name__)


class StaffCoordinationRules:
    """Staff coordination rules for workflow decision making"""
    
    @staticmethod
    def get_staff_skill_matching_rule() -> WorkflowRule:
        """Rule for matching staff skills to service requirements"""
        return create_rule(
            id="staff_skill_matching",
            name="Staff Skill Matching",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "requires_skill"},
                    "subject": {"operator": "equals", "value": "service_request"}
                },
                {
                    "predicate": {"operator": "equals", "value": "has_capability"},
                    "subject": {"operator": "pattern", "value": "staff_*"}
                },
                {
                    "object": {
                        "operator": "and",
                        "conditions": [
                            {"proficiency": {"operator": "greater_than", "value": 0.7}},
                            {"skill_type": {"operator": "exists", "value": ""}}
                        ]
                    }
                }
            ],
            actions=[
                {
                    "type": "assign_staff",
                    "data": {
                        "selection_criteria": "skill_match",
                        "min_proficiency": 0.7
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "staff_assignment_method": "skill_matching",
                        "coordination_confidence": 0.85
                    }
                }
            ],
            priority=1,
            confidence=0.9,
            category="staff_coordination",
            description="Assign staff based on skill requirements and proficiency levels"
        )
    
    @staticmethod
    def get_staff_load_balancing_rule() -> WorkflowRule:
        """Rule for balancing staff workload"""
        return create_rule(
            id="staff_load_balancing",
            name="Staff Load Balancing",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "has_current_assignments"},
                    "subject": {"operator": "pattern", "value": "staff_*"}
                },
                {
                    "object": {
                        "operator": "greater_than",
                        "value": 3
                    }
                },
                {
                    "predicate": {"operator": "equals", "value": "has_available_capacity"},
                    "subject": {"operator": "pattern", "value": "staff_*"}
                },
                {
                    "predicate": {"operator": "equals", "value": "is_underutilized"},
                    "subject": {"operator": "pattern", "value": "staff_*"}
                }
            ],
            actions=[
                {
                    "type": "assign_staff",
                    "data": {
                        "selection_criteria": "load_balance",
                        "prefer_underutilized": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "staff_assignment_method": "load_balancing",
                        "workload_optimized": True
                    }
                }
            ],
            priority=2,
            confidence=0.7,
            category="staff_coordination",
            description="Distribute workload evenly among available staff"
        )
    
    @staticmethod
    def get_cross_department_coordination_rule() -> WorkflowRule:
        """Rule for coordinating across multiple departments"""
        return create_rule(
            id="cross_department_coordination",
            name="Cross-Department Coordination",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "involves_department"},
                    "subject": {"operator": "equals", "value": "workflow"}
                },
                {
                    "object": {
                        "operator": "in_list",
                        "value": ["FD", "HK", "MT", "CS", "SEC"]
                    }
                },
                {
                    "predicate": {"operator": "equals", "value": "requires_coordination"},
                    "subject": {"operator": "equals", "value": "workflow"}
                }
            ],
            actions=[
                {
                    "type": "route_request",
                    "data": {
                        "coordination_type": "cross_department",
                        "notify_all_departments": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "cross_department_coordination": True,
                        "coordination_protocol": "sequential"
                    }
                }
            ],
            priority=1,
            confidence=0.8,
            category="staff_coordination",
            description="Coordinate tasks across multiple hotel departments"
        )
    
    @staticmethod
    def get_emergency_response_rule() -> WorkflowRule:
        """Rule for emergency response prioritization"""
        return create_rule(
            id="emergency_response",
            name="Emergency Response Prioritization",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "is_emergency_type"},
                    "subject": {"operator": "equals", "value": "service_request"}
                },
                {
                    "object": {
                        "operator": "in_list",
                        "value": ["fire", "medical", "security", "safety"]
                    }
                },
                {
                    "predicate": {"operator": "equals", "value": "has_emergency_training"},
                    "subject": {"operator": "pattern", "value": "staff_*"}
                }
            ],
            actions=[
                {
                    "type": "assign_staff",
                    "data": {
                        "selection_criteria": "emergency_qualified",
                        "priority_level": 1
                    }
                },
                {
                    "type": "set_priority",
                    "data": {
                        "priority": 1,
                        "reason": "emergency_response"
                    }
                },
                {
                    "type": "route_request",
                    "data": {
                        "department": "SEC",
                        "escalation_required": True
                    }
                }
            ],
            priority=1,
            confidence=0.95,
            category="staff_coordination",
            description="Prioritize emergency requests with qualified staff"
        )
    
    @staticmethod
    def get_vip_guest_service_rule() -> WorkflowRule:
        """Rule for VIP guest service prioritization"""
        return create_rule(
            id="vip_guest_service",
            name="VIP Guest Service Priority",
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
                }
            ],
            actions=[
                {
                    "type": "assign_staff",
                    "data": {
                        "selection_criteria": "vip_service",
                        "prefer_experienced": True,
                        "min_experience_years": 2
                    }
                },
                {
                    "type": "set_priority",
                    "data": {
                        "priority": 1,
                        "reason": "vip_guest"
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "vip_service_protocol": True,
                        "enhanced_service_level": True
                    }
                }
            ],
            priority=1,
            confidence=0.9,
            category="staff_coordination",
            description="Provide priority service to VIP guests"
        )
    
    @staticmethod
    def get_staff_authority_delegation_rule() -> WorkflowRule:
        """Rule for delegating authority when needed"""
        return create_rule(
            id="staff_authority_delegation",
            name="Staff Authority Delegation",
            conditions=[
                {
                    "predicate": {"operator": "equals", "value": "requires_authority_level"},
                    "subject": {"operator": "equals", "value": "service_request"}
                },
                {
                    "object": {
                        "operator": "greater_than",
                        "value": 3
                    }
                },
                {
                    "predicate": {"operator": "equals", "value": "has_delegation_authority"},
                    "subject": {"operator": "pattern", "value": "staff_*"}
                }
            ],
            actions=[
                {
                    "type": "assign_staff",
                    "data": {
                        "selection_criteria": "authority_qualified",
                        "delegation_enabled": True
                    }
                },
                {
                    "type": "update_state",
                    "data": {
                        "authority_delegated": True,
                        "delegation_source": "staff_coordination_rules"
                    }
                }
            ],
            priority=2,
            confidence=0.8,
            category="staff_coordination",
            description="Delegate authority to qualified staff for high-level requests"
        )
    
    @staticmethod
    def get_all_staff_rules() -> List[WorkflowRule]:
        """Get all staff coordination rules"""
        return [
            StaffCoordinationRules.get_staff_skill_matching_rule(),
            StaffCoordinationRules.get_staff_load_balancing_rule(),
            StaffCoordinationRules.get_cross_department_coordination_rule(),
            StaffCoordinationRules.get_emergency_response_rule(),
            StaffCoordinationRules.get_vip_guest_service_rule(),
            StaffCoordinationRules.get_staff_authority_delegation_rule()
        ]
    
    @staticmethod
    def get_rules_by_category(category: str) -> List[WorkflowRule]:
        """Get staff rules by category"""
        all_rules = StaffCoordinationRules.get_all_staff_rules()
        return [rule for rule in all_rules if rule.category == category]
    
    @staticmethod
    def get_rules_by_priority(min_priority: int = 1, max_priority: int = 5) -> List[WorkflowRule]:
        """Get staff rules within priority range"""
        all_rules = StaffCoordinationRules.get_all_staff_rules()
        return [
            rule for rule in all_rules 
            if min_priority <= rule.priority <= max_priority
        ]