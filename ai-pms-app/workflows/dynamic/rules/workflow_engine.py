# ai-pms-app/workflows/dynamic/rules/workflow_engine.py
"""
Main workflow rule engine integration
Coordinates all domain rules and provides unified interface for workflow decision making
"""

import logging
import time
from typing import List, Dict, Any, Optional, Union
from datetime import datetime

from .core.structures import WorkflowFact, WorkflowRule, RuleResult, RuleEvaluationContext, extract_facts_from_state
from .core.inference_engine import SimpleInferenceEngine
from .domain.staff_rules import StaffCoordinationRules
from .domain.guest_rules import GuestServiceRules
from .domain.room_rules import RoomManagementRules
from .domain.reservation_rules import ReservationRules

logger = logging.getLogger(__name__)


class WorkflowRuleEngine:
    """Main workflow rule engine that coordinates all domain rules"""
    
    def __init__(self):
        self.inference_engine = SimpleInferenceEngine()
        self.staff_rules = StaffCoordinationRules()
        self.guest_rules = GuestServiceRules()
        self.room_rules = RoomManagementRules()
        self.reservation_rules = ReservationRules()
        
        # Performance tracking
        self.engine_metrics = {
            "total_evaluations": 0,
            "successful_applications": 0,
            "conflicts_detected": 0,
            "conflicts_resolved": 0,
            "average_evaluation_time_ms": 0.0,
            "total_evaluation_time_ms": 0.0
        }
        
        logger.info("WorkflowRuleEngine initialized")
    
    def apply_staff_coordination_rules(self, workflow_state: Dict[str, Any], 
                                   rule_categories: List[str] = None) -> List[RuleResult]:
        """Apply staff coordination rules to workflow state"""
        if rule_categories is None:
            rule_categories = ["staff_coordination"]
        
        # Extract facts from workflow state
        available_facts = extract_facts_from_state(workflow_state)
        
        # Create evaluation context
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.5,
            enable_conflict_resolution=True
        )
        
        # Get relevant staff rules
        if "staff_coordination" in rule_categories:
            staff_rules = self.staff_rules.get_all_staff_rules()
        else:
            staff_rules = []
        
        # Evaluate rules
        results = self.inference_engine.evaluate_rules(staff_rules, context)
        
        # Detect and resolve conflicts
        conflicts = self.inference_engine.detect_conflicts(results)
        if conflicts:
            resolved_conflicts = self.inference_engine.resolve_conflicts(conflicts)
            self.engine_metrics["conflicts_detected"] += len(conflicts)
            self.engine_metrics["conflicts_resolved"] += len(resolved_conflicts)
        
        # Apply successful rule actions to workflow state
        self._apply_successful_results(workflow_state, results)
        
        # Update metrics
        self._update_engine_metrics(results)
        
        logger.info(f"Applied {len(results)} staff coordination rules, {len([r for r in results if r.success])} successful")
        return results
    
    def apply_guest_service_rules(self, workflow_state: Dict[str, Any], 
                                rule_categories: List[str] = None) -> List[RuleResult]:
        """Apply guest service rules to workflow state"""
        if rule_categories is None:
            rule_categories = ["guest_service"]
        
        # Extract facts from workflow state
        available_facts = extract_facts_from_state(workflow_state)
        
        # Create evaluation context
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.5,
            enable_conflict_resolution=True
        )
        
        # Get relevant guest rules
        if "guest_service" in rule_categories:
            guest_rules = self.guest_rules.get_all_guest_rules()
        else:
            guest_rules = []
        
        # Evaluate rules
        results = self.inference_engine.evaluate_rules(guest_rules, context)
        
        # Apply successful rule actions to workflow state
        self._apply_successful_results(workflow_state, results)
        
        # Update metrics
        self._update_engine_metrics(results)
        
        logger.info(f"Applied {len(results)} guest service rules, {len([r for r in results if r.success])} successful")
        return results
    
    def apply_room_management_rules(self, workflow_state: Dict[str, Any], 
                                  rule_categories: List[str] = None) -> List[RuleResult]:
        """Apply room management rules to workflow state"""
        if rule_categories is None:
            rule_categories = ["room_management"]
        
        # Extract facts from workflow state
        available_facts = extract_facts_from_state(workflow_state)
        
        # Create evaluation context
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.5,
            enable_conflict_resolution=True
        )
        
        # Get relevant room rules
        if "room_management" in rule_categories:
            room_rules = self.room_rules.get_all_room_rules()
        else:
            room_rules = []
        
        # Evaluate rules
        results = self.inference_engine.evaluate_rules(room_rules, context)
        
        # Apply successful rule actions to workflow state
        self._apply_successful_results(workflow_state, results)
        
        # Update metrics
        self._update_engine_metrics(results)
        
        logger.info(f"Applied {len(results)} room management rules, {len([r for r in results if r.success])} successful")
        return results
    
    def apply_reservation_rules(self, workflow_state: Dict[str, Any], 
                               rule_categories: List[str] = None) -> List[RuleResult]:
        """Apply reservation rules to workflow state"""
        if rule_categories is None:
            rule_categories = ["reservation"]
        
        # Extract facts from workflow state
        available_facts = extract_facts_from_state(workflow_state)
        
        # Create evaluation context
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.5,
            enable_conflict_resolution=True
        )
        
        # Get relevant reservation rules
        if "reservation" in rule_categories:
            reservation_rules = self.reservation_rules.get_all_reservation_rules()
        else:
            reservation_rules = []
        
        # Evaluate rules
        results = self.inference_engine.evaluate_rules(reservation_rules, context)
        
        # Apply successful rule actions to workflow state
        self._apply_successful_results(workflow_state, results)
        
        # Update metrics
        self._update_engine_metrics(results)
        
        logger.info(f"Applied {len(results)} reservation rules, {len([r for r in results if r.success])} successful")
        return results
    
    def apply_all_rules(self, workflow_state: Dict[str, Any], 
                       rule_categories: List[str] = None) -> Dict[str, List[RuleResult]]:
        """Apply all applicable rules to workflow state"""
        if rule_categories is None:
            rule_categories = ["staff_coordination", "guest_service", "room_management", "reservation"]
        
        results = {}
        
        # Apply each category of rules
        if "staff_coordination" in rule_categories:
            results["staff_coordination"] = self.apply_staff_coordination_rules(workflow_state, ["staff_coordination"])
        
        if "guest_service" in rule_categories:
            results["guest_service"] = self.apply_guest_service_rules(workflow_state, ["guest_service"])
        
        if "room_management" in rule_categories:
            results["room_management"] = self.apply_room_management_rules(workflow_state, ["room_management"])
        
        if "reservation" in rule_categories:
            results["reservation"] = self.apply_reservation_rules(workflow_state, ["reservation"])
        
        # Combine all results
        all_results = []
        for category_results in results.values():
            all_results.extend(category_results)
        
        # Add summary to workflow state
        workflow_state["rule_application_summary"] = {
            "total_rules_applied": len(all_results),
            "successful_applications": len([r for r in all_results if r.success]),
            "categories_used": rule_categories,
            "evaluation_timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Applied all rules across {len(rule_categories)} categories, {len(all_results)} total applications")
        return results
    
    def validate_workflow_state(self, workflow_state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate workflow state using applicable rules"""
        validation_results = {
            "validation_passed": False,
            "errors": [],
            "warnings": [],
            "applied_validations": [],
            "validation_timestamp": datetime.utcnow().isoformat()
        }
        
        try:
            # Extract basic facts for validation
            available_facts = extract_facts_from_state(workflow_state)
            
            # Run basic validation rules
            if workflow_state.get("requires_rooms", False):
                room_results = self.apply_room_management_rules(workflow_state, ["room_management"])
                validation_results["applied_validations"].extend([
                    {
                        "category": "room_management",
                        "rules_applied": len(room_results),
                        "rules_successful": len([r for r in room_results if r.success])
                    }
                ])
            
            if workflow_state.get("requires_guests", False):
                guest_results = self.apply_guest_service_rules(workflow_state, ["guest_service"])
                validation_results["applied_validations"].extend([
                    {
                        "category": "guest_service",
                        "rules_applied": len(guest_results),
                        "rules_successful": len([r for r in guest_results if r.success])
                    }
                ])
            
            # Check for validation errors
            errors = []
            for validation in validation_results["applied_validations"]:
                if validation["rules_successful"] < validation["rules_applied"]:
                    errors.append(f"Validation failed for {validation['category']}")
            
            validation_results["errors"] = errors
            validation_results["validation_passed"] = len(errors) == 0
            
            # Add warnings for missing information
            if not workflow_state.get("request_text"):
                validation_results["warnings"].append("No request text provided")
            
            if not workflow_state.get("intent"):
                validation_results["warnings"].append("No intent detected")
            
        except Exception as e:
            validation_results["errors"].append(f"Validation error: {str(e)}")
            validation_results["validation_passed"] = False
        
        return validation_results
    
    def get_engine_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the workflow rule engine"""
        base_metrics = self.engine_metrics.copy()
        
        # Add inference engine metrics
        inference_metrics = self.inference_engine.get_performance_metrics()
        base_metrics.update(inference_metrics)
        
        # Calculate success rates
        if base_metrics["total_evaluations"] > 0:
            base_metrics["success_rate"] = (
                base_metrics["successful_applications"] / base_metrics["total_evaluations"]
            )
        else:
            base_metrics["success_rate"] = 0.0
        
        # Add domain-specific rule counts
        base_metrics["available_rule_categories"] = {
            "staff_coordination": len(self.staff_rules.get_all_staff_rules()),
            "guest_service": len(self.guest_rules.get_all_guest_rules()),
            "room_management": len(self.room_rules.get_all_room_rules()),
            "reservation": len(self.reservation_rules.get_all_reservation_rules())
        }
        
        return base_metrics
    
    def reset_metrics(self):
        """Reset all performance metrics"""
        self.engine_metrics = {
            "total_evaluations": 0,
            "successful_applications": 0,
            "conflicts_detected": 0,
            "conflicts_resolved": 0,
            "average_evaluation_time_ms": 0.0,
            "total_evaluation_time_ms": 0.0
        }
        self.inference_engine.reset_metrics()
        logger.info("WorkflowRuleEngine metrics reset")
    
    def _apply_successful_results(self, workflow_state: Dict[str, Any], results: List[RuleResult]):
        """Apply successful rule results to workflow state"""
        successful_results = [r for r in results if r.success]
        
        if not successful_results:
            return
        
        # Apply all successful actions
        for result in successful_results:
            for action in result.actions_taken:
                action_type = action.get("type", "unknown")
                action_data = action.get("data", {})
                
                if action_type == "assign_staff":
                    self._apply_staff_assignment(workflow_state, action_data)
                elif action_type == "set_priority":
                    self._apply_priority_setting(workflow_state, action_data)
                elif action_type == "route_request":
                    self._apply_request_routing(workflow_state, action_data)
                elif action_type == "update_state":
                    self._apply_state_updates(workflow_state, action_data)
                elif action_type == "validate_constraint":
                    self._apply_constraint_validation(workflow_state, action_data)
    
    def _apply_staff_assignment(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply staff assignment action"""
        if "staff_id" in action_data:
            workflow_state["primary_agent_id"] = action_data["staff_id"]
        if "role" in action_data:
            workflow_state["assigned_agent_role"] = action_data["role"]
        
        # Add to execution history
        if "staff_coordination_results" not in workflow_state:
            workflow_state["staff_coordination_results"] = []
        
        workflow_state["staff_coordination_results"].append({
            "action": "staff_assigned",
            "staff_id": action_data.get("staff_id"),
            "role": action_data.get("role"),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_priority_setting(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply priority setting action"""
        if "priority" in action_data:
            workflow_state["priority"] = action_data["priority"]
        
        # Add to execution history
        if "priority_changes" not in workflow_state:
            workflow_state["priority_changes"] = []
        
        workflow_state["priority_changes"].append({
            "action": "priority_set",
            "priority": action_data.get("priority"),
            "reason": action_data.get("reason", "workflow_rule"),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_request_routing(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply request routing action"""
        if "department" in action_data:
            workflow_state["target_department"] = action_data["department"]
        if "agent" in action_data:
            workflow_state["target_agent"] = action_data["agent"]
        
        # Add to execution history
        if "routing_decisions" not in workflow_state:
            workflow_state["routing_decisions"] = []
        
        workflow_state["routing_decisions"].append({
            "action": "request_routed",
            "department": action_data.get("department"),
            "action": action_data.get("action", "route"),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_state_updates(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply state update action"""
        updates = action_data.get("updates", {})
        
        for key, value in updates.items():
            workflow_state[key] = value
        
        # Add to execution history
        if "state_updates" not in workflow_state:
            workflow_state["state_updates"] = []
        
        workflow_state["state_updates"].append({
            "action": "state_updated",
            "updates": list(updates.keys()),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_constraint_validation(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply constraint validation action"""
        constraint_type = action_data.get("constraint_type", "unknown")
        constraint_value = action_data.get("constraint_value")
        
        # Add validation result to state
        if "constraint_validations" not in workflow_state:
            workflow_state["constraint_validations"] = []
        
        validation_result = {
            "constraint_type": constraint_type,
            "constraint_value": constraint_value,
            "validated": True,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        workflow_state["constraint_validations"].append(validation_result)
    
    def _update_engine_metrics(self, results: List[RuleResult]):
        """Update engine performance metrics"""
        if not results:
            return
        
        total_time = sum(r.processing_time_ms for r in results)
        successful_count = len([r for r in results if r.success])
        
        self.engine_metrics["total_evaluations"] += len(results)
        self.engine_metrics["successful_applications"] += successful_count
        self.engine_metrics["total_evaluation_time_ms"] += total_time
        
        # Update average
        if self.engine_metrics["total_evaluations"] > 0:
            self.engine_metrics["average_evaluation_time_ms"] = (
                self.engine_metrics["total_evaluation_time_ms"] / 
                self.engine_metrics["total_evaluations"]
            )