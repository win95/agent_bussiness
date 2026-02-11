# ai-pms-app/workflows/dynamic/rules/core/inference_engine.py
"""
Simplified inference engine for workflow rules
Extracted core logic from complex reasoning engine
"""

import logging
import time
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

from .structures import WorkflowFact, WorkflowRule, RuleResult, RuleConflict, RuleEvaluationContext
from .pattern_matching import SimplePatternMatcher

logger = logging.getLogger(__name__)


class SimpleInferenceEngine:
    """Simplified rule evaluation engine for workflows"""
    
    def __init__(self):
        self.pattern_matcher = SimplePatternMatcher()
        self.performance_metrics = {
            "rules_evaluated": 0,
            "rules_applied": 0,
            "conflicts_resolved": 0,
            "average_evaluation_time_ms": 0.0,
            "total_evaluation_time_ms": 0.0
        }
    
    def evaluate_rule(self, rule: WorkflowRule, context: RuleEvaluationContext) -> RuleResult:
        """
        Evaluate a single rule against the current context
        
        Args:
            rule: The rule to evaluate
            context: Evaluation context with facts and state
            
        Returns:
            RuleResult with outcome and details
        """
        start_time = time.time()
        
        try:
            # Check if rule is active
            if not rule.active:
                return RuleResult(
                    rule_id=rule.id,
                    rule_name=rule.name,
                    success=False,
                    confidence=0.0,
                    explanation="Rule is inactive"
                )
            
            # Check if rule category is allowed
            if context.rule_categories and rule.category not in context.rule_categories:
                return RuleResult(
                    rule_id=rule.id,
                    rule_name=rule.name,
                    success=False,
                    confidence=0.0,
                    explanation=f"Rule category '{rule.category}' not in allowed categories"
                )
            
            # Evaluate conditions
            conditions_met = self.pattern_matcher.evaluate_all_conditions(
                context.available_facts, 
                rule.conditions,
                require_all=True
            )
            
            if not conditions_met:
                return RuleResult(
                    rule_id=rule.id,
                    rule_name=rule.name,
                    success=False,
                    confidence=0.0,
                    explanation="Conditions not met"
                )
            
            # Apply actions if conditions are met
            actions_taken = []
            for action in rule.actions:
                action_result = self._apply_action(action, context)
                actions_taken.append(action_result)
            
            # Update rule performance metrics
            rule.times_applied += 1
            rule.last_applied = datetime.utcnow().isoformat()
            
            processing_time = int((time.time() - start_time) * 1000)
            
            return RuleResult(
                rule_id=rule.id,
                rule_name=rule.name,
                success=True,
                confidence=rule.confidence,
                actions_taken=actions_taken,
                explanation=f"Rule applied successfully - {len(actions_taken)} actions taken",
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Error evaluating rule {rule.id}: {e}")
            return RuleResult(
                rule_id=rule.id,
                rule_name=rule.name,
                success=False,
                confidence=0.0,
                explanation=f"Error during evaluation: {str(e)}",
                processing_time_ms=int((time.time() - start_time) * 1000)
            )
    
    def evaluate_rules(self, rules: List[WorkflowRule], context: RuleEvaluationContext) -> List[RuleResult]:
        """
        Evaluate multiple rules against the context
        
        Args:
            rules: List of rules to evaluate
            context: Evaluation context
            
        Returns:
            List of rule results
        """
        start_time = time.time()
        results = []
        
        # Sort rules by priority (higher priority first)
        sorted_rules = sorted(rules, key=lambda r: r.priority, reverse=True)
        
        for rule in sorted_rules:
            result = self.evaluate_rule(rule, context)
            results.append(result)
            
            # Update performance metrics
            self.performance_metrics["rules_evaluated"] += 1
            if result.success:
                self.performance_metrics["rules_applied"] += 1
        
        # Update timing metrics
        total_time = (time.time() - start_time) * 1000
        self.performance_metrics["total_evaluation_time_ms"] += total_time
        total_rules = self.performance_metrics["rules_evaluated"]
        if total_rules > 0:
            self.performance_metrics["average_evaluation_time_ms"] = (
                self.performance_metrics["total_evaluation_time_ms"] / total_rules
            )
        
        return results
    
    def detect_conflicts(self, results: List[RuleResult]) -> List[RuleConflict]:
        """
        Detect conflicts between rule results
        
        Args:
            results: List of rule results to check for conflicts
            
        Returns:
            List of detected conflicts
        """
        conflicts = []
        
        # Group results by action type and target
        action_groups = {}
        for result in results:
            if not result.success:
                continue
                
            for action in result.actions_taken:
                action_type = action.get("type", "unknown")
                target = action.get("data", {}).get("target", "unknown")
                
                key = f"{action_type}:{target}"
                if key not in action_groups:
                    action_groups[key] = []
                action_groups[key].append(result)
        
        # Find conflicts (multiple rules trying to perform same action on same target)
        for key, group_results in action_groups.items():
            if len(group_results) > 1:
                # Create conflict
                conflict = RuleConflict(
                    fact_id=key,
                    conflicting_results=group_results,
                    resolution_strategy="confidence_based"
                )
                conflicts.append(conflict)
        
        return conflicts
    
    def resolve_conflicts(self, conflicts: List[RuleConflict]) -> List[RuleConflict]:
        """
        Resolve conflicts using confidence-based strategy
        
        Args:
            conflicts: List of conflicts to resolve
            
        Returns:
            List of resolved conflicts
        """
        for conflict in conflicts:
            if conflict.resolution_strategy == "confidence_based":
                # Choose result with highest confidence
                best_result = max(
                    conflict.conflicting_results, 
                    key=lambda r: r.confidence
                )
                conflict.resolved_result = best_result
                conflict.resolution_explanation = (
                    f"Resolved by choosing result with highest confidence: "
                    f"{best_result.confidence:.2f} from rule {best_result.rule_id}"
                )
                
                # Update metrics
                self.performance_metrics["conflicts_resolved"] += 1
        
        return conflicts
    
    def _apply_action(self, action: Dict[str, Any], context: RuleEvaluationContext) -> Dict[str, Any]:
        """
        Apply a single action within the context
        
        Args:
            action: Action definition
            context: Evaluation context
            
        Returns:
            Action result dictionary
        """
        action_type = action.get("type", "unknown")
        action_data = action.get("data", {})
        
        try:
            if action_type == "assign_staff":
                return self._apply_assign_staff(action_data, context)
            elif action_type == "set_priority":
                return self._apply_set_priority(action_data, context)
            elif action_type == "route_request":
                return self._apply_route_request(action_data, context)
            elif action_type == "validate_constraint":
                return self._apply_validate_constraint(action_data, context)
            elif action_type == "update_state":
                return self._apply_update_state(action_data, context)
            else:
                logger.warning(f"Unknown action type: {action_type}")
                return {
                    "type": action_type,
                    "success": False,
                    "error": f"Unknown action type: {action_type}",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error applying action {action_type}: {e}")
            return {
                "type": action_type,
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def _apply_assign_staff(self, action_data: Dict[str, Any], context: RuleEvaluationContext) -> Dict[str, Any]:
        """Apply staff assignment action"""
        staff_id = action_data.get("staff_id")
        role = action_data.get("role", "agent")
        
        # Update workflow state
        context.workflow_state["primary_agent_id"] = staff_id
        context.workflow_state["assigned_agent_role"] = role
        
        return {
            "type": "assign_staff",
            "success": True,
            "staff_id": staff_id,
            "role": role,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _apply_set_priority(self, action_data: Dict[str, Any], context: RuleEvaluationContext) -> Dict[str, Any]:
        """Apply priority setting action"""
        priority = action_data.get("priority", 2)
        
        # Update workflow state
        context.workflow_state["priority"] = priority
        
        return {
            "type": "set_priority",
            "success": True,
            "priority": priority,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _apply_route_request(self, action_data: Dict[str, Any], context: RuleEvaluationContext) -> Dict[str, Any]:
        """Apply request routing action"""
        target_department = action_data.get("department")
        target_agent = action_data.get("agent")
        
        # Update workflow state
        if target_department:
            context.workflow_state["target_department"] = target_department
        if target_agent:
            context.workflow_state["target_agent"] = target_agent
        
        return {
            "type": "route_request",
            "success": True,
            "department": target_department,
            "agent": target_agent,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _apply_validate_constraint(self, action_data: Dict[str, Any], context: RuleEvaluationContext) -> Dict[str, Any]:
        """Apply constraint validation action"""
        constraint_type = action_data.get("constraint_type")
        constraint_value = action_data.get("constraint_value")
        
        # Add validation result to state
        if "constraint_validations" not in context.workflow_state:
            context.workflow_state["constraint_validations"] = []
        
        validation_result = {
            "constraint_type": constraint_type,
            "constraint_value": constraint_value,
            "validated": True,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        context.workflow_state["constraint_validations"].append(validation_result)
        
        return {
            "type": "validate_constraint",
            "success": True,
            "constraint_type": constraint_type,
            "constraint_value": constraint_value,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _apply_update_state(self, action_data: Dict[str, Any], context: RuleEvaluationContext) -> Dict[str, Any]:
        """Apply state update action"""
        state_updates = action_data.get("updates", {})
        
        # Update workflow state
        for key, value in state_updates.items():
            context.workflow_state[key] = value
        
        return {
            "type": "update_state",
            "success": True,
            "updates": state_updates,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the inference engine"""
        return self.performance_metrics.copy()
    
    def reset_metrics(self):
        """Reset performance metrics"""
        self.performance_metrics = {
            "rules_evaluated": 0,
            "rules_applied": 0,
            "conflicts_resolved": 0,
            "average_evaluation_time_ms": 0.0,
            "total_evaluation_time_ms": 0.0
        }