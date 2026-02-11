# ai-pms-app/workflows/dynamic/rules/enhanced_workflow_engine.py
"""
Enhanced workflow rule engine with adaptive learning
Integrates adaptive engine with comprehensive workflow management
"""

import logging
import time
from typing import List, Dict, Any, Optional, Union
from datetime import datetime

from .core.structures import WorkflowFact, WorkflowRule, RuleResult, RuleEvaluationContext, extract_facts_from_state
from .core.inference_engine import SimpleInferenceEngine
from .core.adaptive_engine import AdaptiveRuleEngine, AdaptiveConfig, RulePerformance
from .domain.staff_rules import StaffCoordinationRules
from .domain.guest_rules import GuestServiceRules
from .domain.room_rules import RoomManagementRules
from .domain.reservation_rules import ReservationRules

logger = logging.getLogger(__name__)


class EnhancedWorkflowRuleEngine:
    """Enhanced workflow rule engine with adaptive learning and comprehensive metrics"""
    
    def __init__(self, enable_adaptive: bool = True, adaptive_config: Optional[AdaptiveConfig] = None):
        # Initialize both engines
        self.simple_engine = SimpleInferenceEngine()
        self.adaptive_engine = AdaptiveRuleEngine(adaptive_config) if enable_adaptive else None
        
        # Domain rules
        self.staff_rules = StaffCoordinationRules()
        self.guest_rules = GuestServiceRules()
        self.room_rules = RoomManagementRules()
        self.reservation_rules = ReservationRules()
        
        # Enhanced metrics tracking
        self.engine_metrics = {
            "total_evaluations": 0,
            "successful_applications": 0,
            "conflicts_detected": 0,
            "conflicts_resolved": 0,
            "adaptive_adjustments": 0,
            "learning_improvements": 0,
            "total_evaluation_time_ms": 0.0,
            "average_evaluation_time_ms": 0.0,
            "performance_score": 0.0
        }
        
        # Rule learning data
        self.rule_performance_history: List[Dict[str, Any]] = []
        self.workflow_patterns: Dict[str, int] = {}
        
        logger.info(f"EnhancedWorkflowRuleEngine initialized with adaptive: {enable_adaptive}")
    
    def apply_staff_coordination_rules(self, workflow_state: Dict[str, Any], 
                                   rule_categories: List[str] = None,
                                   use_adaptive: bool = None) -> List[RuleResult]:
        """Apply staff coordination rules with adaptive learning"""
        rule_categories = rule_categories or ["staff_coordination"]
        use_adaptive = use_adaptive if use_adaptive is not None else (self.adaptive_engine is not None)
        
        # Extract facts and context
        available_facts = extract_facts_from_state(workflow_state)
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.5,
            enable_conflict_resolution=True
        )
        
        # Get staff rules
        staff_rules = self.staff_rules.get_all_staff_rules()
        
        # Apply using appropriate engine
        if use_adaptive and self.adaptive_engine:
            results = self.adaptive_engine.evaluate_rules_adaptive(staff_rules, context)
            self.engine_metrics["adaptive_adjustments"] += self.adaptive_engine.global_metrics["adaptive_adjustments"]
        else:
            results = self.simple_engine.evaluate_rules(staff_rules, context)
        
        # Apply results to state
        self._apply_successful_results(workflow_state, results)
        
        # Track workflow patterns
        self._track_workflow_pattern("staff_coordination", len([r for r in results if r.success]))
        
        # Update metrics
        self._update_engine_metrics(results)
        
        logger.info(f"Staff coordination rules applied: {len([r for r in results if r.success])} successful")
        return results
    
    def apply_guest_service_rules(self, workflow_state: Dict[str, Any], 
                                rule_categories: List[str] = None,
                                use_adaptive: bool = None) -> List[RuleResult]:
        """Apply guest service rules with adaptive learning"""
        rule_categories = rule_categories or ["guest_service"]
        use_adaptive = use_adaptive if use_adaptive is not None else (self.adaptive_engine is not None)
        
        available_facts = extract_facts_from_state(workflow_state)
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.5,
            enable_conflict_resolution=True
        )
        
        guest_rules = self.guest_rules.get_all_guest_rules()
        
        if use_adaptive and self.adaptive_engine:
            results = self.adaptive_engine.evaluate_rules_adaptive(guest_rules, context)
            self.engine_metrics["adaptive_adjustments"] += self.adaptive_engine.global_metrics["adaptive_adjustments"]
        else:
            results = self.simple_engine.evaluate_rules(guest_rules, context)
        
        self._apply_successful_results(workflow_state, results)
        self._track_workflow_pattern("guest_service", len([r for r in results if r.success]))
        self._update_engine_metrics(results)
        
        logger.info(f"Guest service rules applied: {len([r for r in results if r.success])} successful")
        return results
    
    def apply_room_management_rules(self, workflow_state: Dict[str, Any], 
                                  rule_categories: List[str] = None,
                                  use_adaptive: bool = None) -> List[RuleResult]:
        """Apply room management rules with adaptive learning"""
        rule_categories = rule_categories or ["room_management"]
        use_adaptive = use_adaptive if use_adaptive is not None else (self.adaptive_engine is not None)
        
        available_facts = extract_facts_from_state(workflow_state)
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.5,
            enable_conflict_resolution=True
        )
        
        room_rules = self.room_rules.get_all_room_rules()
        
        if use_adaptive and self.adaptive_engine:
            results = self.adaptive_engine.evaluate_rules_adaptive(room_rules, context)
            self.engine_metrics["adaptive_adjustments"] += self.adaptive_engine.global_metrics["adaptive_adjustments"]
        else:
            results = self.simple_engine.evaluate_rules(room_rules, context)
        
        self._apply_successful_results(workflow_state, results)
        self._track_workflow_pattern("room_management", len([r for r in results if r.success]))
        self._update_engine_metrics(results)
        
        logger.info(f"Room management rules applied: {len([r for r in results if r.success])} successful")
        return results
    
    def apply_reservation_rules(self, workflow_state: Dict[str, Any], 
                               rule_categories: List[str] = None,
                               use_adaptive: bool = None) -> List[RuleResult]:
        """Apply reservation rules with adaptive learning"""
        rule_categories = rule_categories or ["reservation"]
        use_adaptive = use_adaptive if use_adaptive is not None else (self.adaptive_engine is not None)
        
        available_facts = extract_facts_from_state(workflow_state)
        context = RuleEvaluationContext(
            workflow_state=workflow_state,
            available_facts=available_facts,
            rule_categories=rule_categories,
            max_confidence_threshold=0.6,  # Higher threshold for reservations
            enable_conflict_resolution=True
        )
        
        reservation_rules = self.reservation_rules.get_all_reservation_rules()
        
        if use_adaptive and self.adaptive_engine:
            results = self.adaptive_engine.evaluate_rules_adaptive(reservation_rules, context)
            self.engine_metrics["adaptive_adjustments"] += self.adaptive_engine.global_metrics["adaptive_adjustments"]
        else:
            results = self.simple_engine.evaluate_rules(reservation_rules, context)
        
        self._apply_successful_results(workflow_state, results)
        self._track_workflow_pattern("reservation", len([r for r in results if r.success]))
        self._update_engine_metrics(results)
        
        logger.info(f"Reservation rules applied: {len([r for r in results if r.success])} successful")
        return results
    
    def apply_all_rules_enhanced(self, workflow_state: Dict[str, Any], 
                                  rule_categories: List[str] = None,
                                  use_adaptive: bool = None) -> Dict[str, List[RuleResult]]:
        """Apply all applicable rules with enhanced adaptive learning"""
        rule_categories = rule_categories or ["staff_coordination", "guest_service", "room_management", "reservation"]
        use_adaptive = use_adaptive if use_adaptive is not None else (self.adaptive_engine is not None)
        
        results = {}
        evaluation_summary = {
            "start_time": time.time(),
            "engine_type": "adaptive" if use_adaptive else "simple",
            "categories_evaluated": rule_categories
        }
        
        try:
            # Apply each category of rules
            if "staff_coordination" in rule_categories:
                results["staff_coordination"] = self.apply_staff_coordination_rules(
                    workflow_state, ["staff_coordination"], use_adaptive
                )
            
            if "guest_service" in rule_categories:
                results["guest_service"] = self.apply_guest_service_rules(
                    workflow_state, ["guest_service"], use_adaptive
                )
            
            if "room_management" in rule_categories:
                results["room_management"] = self.apply_room_management_rules(
                    workflow_state, ["room_management"], use_adaptive
                )
            
            if "reservation" in rule_categories:
                results["reservation"] = self.apply_reservation_rules(
                    workflow_state, ["reservation"], use_adaptive
                )
            
            # Combine all results
            all_results = []
            for category_results in results.values():
                all_results.extend(category_results)
            
            # Add enhanced summary to workflow state
            evaluation_time = int((time.time() - evaluation_summary["start_time"]) * 1000)
            
            workflow_state["enhanced_rule_summary"] = {
                "total_rules_applied": len(all_results),
                "successful_applications": len([r for r in all_results if r.success]),
                "categories_used": rule_categories,
                "engine_type": evaluation_summary["engine_type"],
                "evaluation_time_ms": evaluation_time,
                "evaluation_timestamp": datetime.utcnow().isoformat(),
                "adaptive_adjustments": self.engine_metrics["adaptive_adjustments"],
                "workflow_efficiency_score": self._calculate_efficiency_score(all_results)
            }
            
            # Add performance insights if adaptive
            if use_adaptive and self.adaptive_engine:
                insights = self.adaptive_engine.get_performance_insights()
                workflow_state["performance_insights"] = insights
            
            logger.info(f"Enhanced rules completed: {len(all_results)} total applications in {evaluation_time}ms")
            
        except Exception as e:
            logger.error(f"Error in enhanced rule application: {e}")
            evaluation_summary["error"] = str(e)
            workflow_state["enhanced_rule_summary"] = {"error": evaluation_summary["error"]}
        
        return results
    
    def get_comprehensive_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics including adaptive data"""
        base_metrics = self.engine_metrics.copy()
        
        # Add simple engine metrics
        simple_metrics = self.simple_engine.get_performance_metrics()
        base_metrics.update({"simple_engine": simple_metrics})
        
        # Add adaptive metrics if available
        if self.adaptive_engine:
            adaptive_metrics = self.adaptive_engine.get_adaptive_metrics()
            base_metrics.update({"adaptive_engine": adaptive_metrics})
            
            # Calculate learning effectiveness
            base_metrics["learning_effectiveness"] = self._calculate_learning_effectiveness()
        
        # Add workflow pattern analysis
        base_metrics["workflow_patterns"] = self._analyze_workflow_patterns()
        
        # Calculate overall performance score
        base_metrics["overall_performance_score"] = self._calculate_overall_performance_score()
        
        return base_metrics
    
    def optimize_rule_priorities(self, optimization_method: str = "performance_based") -> Dict[str, Any]:
        """Optimize rule priorities based on performance data"""
        optimization_results = {
            "method": optimization_method,
            "optimizations_made": 0,
            "affected_rules": [],
            "performance_improvement": 0.0,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if not self.adaptive_engine:
            logger.warning("Adaptive engine not available for priority optimization")
            return optimization_results
        
        try:
            if optimization_method == "performance_based":
                # Optimize based on historical performance
                insights = self.adaptive_engine.get_performance_insights()
                
                # Boost high-performing rules
                for rule_id in insights["high_performing_rules"]:
                    current_adjustment = self.adaptive_engine.priority_adjustments.get(rule_id, 0)
                    new_adjustment = max(-2, current_adjustment - 1)  # Decrease priority (higher priority)
                    
                    if new_adjustment != current_adjustment:
                        self.adaptive_engine.priority_adjustments[rule_id] = new_adjustment
                        optimization_results["affected_rules"].append(rule_id)
                        optimization_results["optimizations_made"] += 1
                
                # Penalize underperforming rules
                for rule_id in insights["underperforming_rules"]:
                    current_adjustment = self.adaptive_engine.priority_adjustments.get(rule_id, 0)
                    new_adjustment = min(2, current_adjustment + 1)  # Increase priority (lower priority)
                    
                    if new_adjustment != current_adjustment:
                        self.adaptive_engine.priority_adjustments[rule_id] = new_adjustment
                        optimization_results["affected_rules"].append(rule_id)
                        optimization_results["optimizations_made"] += 1
            
            optimization_results["performance_improvement"] = self._estimate_performance_improvement()
            logger.info(f"Rule priority optimization completed: {optimization_results['optimizations_made']} changes")
            
        except Exception as e:
            logger.error(f"Error during priority optimization: {e}")
            optimization_results["error"] = str(e)
        
        return optimization_results
    
    def _apply_successful_results(self, workflow_state: Dict[str, Any], results: List[RuleResult]):
        """Apply successful rule results with enhanced tracking"""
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
        """Apply staff assignment with enhanced tracking"""
        if "staff_id" in action_data:
            workflow_state["primary_agent_id"] = action_data["staff_id"]
        if "role" in action_data:
            workflow_state["assigned_agent_role"] = action_data["role"]
        
        # Add adaptive confidence tracking
        if "adaptive_confidence" in action_data:
            workflow_state["staff_assignment_confidence"] = action_data["adaptive_confidence"]
        
        # Enhanced tracking
        if "staff_coordination_results" not in workflow_state:
            workflow_state["staff_coordination_results"] = []
        
        workflow_state["staff_coordination_results"].append({
            "action": "staff_assigned",
            "staff_id": action_data.get("staff_id"),
            "role": action_data.get("role"),
            "adaptive_confidence": action_data.get("adaptive_confidence"),
            "learning_applied": action_data.get("adaptation_applied", False),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_priority_setting(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply priority setting with enhanced tracking"""
        if "priority" in action_data:
            workflow_state["priority"] = action_data["priority"]
        
        if "priority_changes" not in workflow_state:
            workflow_state["priority_changes"] = []
        
        workflow_state["priority_changes"].append({
            "action": "priority_set",
            "priority": action_data.get("priority"),
            "reason": action_data.get("reason", "workflow_rule"),
            "adaptive_confidence": action_data.get("adaptive_confidence"),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_request_routing(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply request routing with enhanced tracking"""
        if "department" in action_data:
            workflow_state["target_department"] = action_data["department"]
        if "agent" in action_data:
            workflow_state["target_agent"] = action_data["agent"]
        
        if "routing_decisions" not in workflow_state:
            workflow_state["routing_decisions"] = []
        
        workflow_state["routing_decisions"].append({
            "action": "request_routed",
            "department": action_data.get("department"),
            "action": action_data.get("action", "route"),
            "priority": action_data.get("priority"),
            "adaptive_confidence": action_data.get("adaptive_confidence"),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_state_updates(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply state updates with enhanced tracking"""
        updates = action_data.get("updates", {})
        
        for key, value in updates.items():
            workflow_state[key] = value
        
        if "state_updates" not in workflow_state:
            workflow_state["state_updates"] = []
        
        workflow_state["state_updates"].append({
            "action": "state_updated",
            "updates": list(updates.keys()),
            "adaptive_confidence": action_data.get("adaptive_confidence"),
            "learning_applied": action_data.get("adaptation_applied", False),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _apply_constraint_validation(self, workflow_state: Dict[str, Any], action_data: Dict[str, Any]):
        """Apply constraint validation with enhanced tracking"""
        constraint_type = action_data.get("constraint_type", "unknown")
        constraint_value = action_data.get("constraint_value")
        
        if "constraint_validations" not in workflow_state:
            workflow_state["constraint_validations"] = []
        
        validation_result = {
            "constraint_type": constraint_type,
            "constraint_value": constraint_value,
            "validated": True,
            "adaptive_confidence": action_data.get("adaptive_confidence"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        workflow_state["constraint_validations"].append(validation_result)
    
    def _track_workflow_pattern(self, category: str, success_count: int):
        """Track workflow execution patterns"""
        pattern_key = f"{category}_success_rate"
        if pattern_key not in self.workflow_patterns:
            self.workflow_patterns[pattern_key] = 0
        
        self.workflow_patterns[pattern_key] += success_count
    
    def _update_engine_metrics(self, results: List[RuleResult]):
        """Update enhanced engine performance metrics"""
        if not results:
            return
        
        total_time = sum(r.processing_time_ms for r in results)
        successful_count = len([r for r in results if r.success])
        
        self.engine_metrics["total_evaluations"] += len(results)
        self.engine_metrics["successful_applications"] += successful_count
        self.engine_metrics["total_evaluation_time_ms"] += total_time
        
        if self.engine_metrics["total_evaluations"] > 0:
            self.engine_metrics["average_evaluation_time_ms"] = (
                self.engine_metrics["total_evaluation_time_ms"] / 
                self.engine_metrics["total_evaluations"]
            )
        
        # Update performance score
        if self.engine_metrics["total_evaluations"] > 0:
            self.engine_metrics["performance_score"] = (
                self.engine_metrics["successful_applications"] / 
                self.engine_metrics["total_evaluations"]
            )
    
    def _calculate_efficiency_score(self, results: List[RuleResult]) -> float:
        """Calculate efficiency score for rule applications"""
        if not results:
            return 0.0
        
        successful_rules = len([r for r in results if r.success])
        total_rules = len(results)
        avg_confidence = sum(r.confidence for r in results if r.success) / max(1, successful_rules)
        avg_processing_time = sum(r.processing_time_ms for r in results) / max(1, total_rules)
        
        # Efficiency factors
        success_rate = successful_rules / total_rules
        confidence_factor = avg_confidence
        speed_factor = max(0.1, 1000 / max(1, avg_processing_time))  # Inverse of processing time
        
        # Weighted efficiency score
        efficiency_score = (
            success_rate * 0.4 + 
            confidence_factor * 0.3 + 
            speed_factor * 0.3
        )
        
        return round(efficiency_score, 3)
    
    def _calculate_learning_effectiveness(self) -> float:
        """Calculate learning effectiveness score"""
        if not self.adaptive_engine:
            return 0.0
        
        adaptive_metrics = self.adaptive_engine.get_adaptive_metrics()
        
        # Learning effectiveness factors
        adjustments_made = adaptive_metrics["global_metrics"]["adaptive_adjustments"]
        rules_tracked = len(adaptive_metrics["rule_performance"])
        
        if rules_tracked == 0:
            return 0.0
        
        adjustment_rate = adjustments_made / rules_tracked
        
        # Calculate average rule improvement
        avg_success_rate = 0.0
        if adaptive_metrics["rule_performance"]:
            success_rates = [
                perf["success_rate"] 
                for perf in adaptive_metrics["rule_performance"].values()
            ]
            avg_success_rate = sum(success_rates) / len(success_rates)
        
        learning_score = (adjustment_rate * 0.5 + avg_success_rate * 0.5)
        
        return round(learning_score, 3)
    
    def _analyze_workflow_patterns(self) -> Dict[str, Any]:
        """Analyze workflow execution patterns"""
        if not self.workflow_patterns:
            return {}
        
        pattern_analysis = {}
        
        for pattern_key, count in self.workflow_patterns.items():
            category = pattern_key.replace("_success_rate", "")
            pattern_analysis[category] = {
                "total_successes": count,
                "average_per_execution": count / max(1, self.engine_metrics["total_evaluations"]),
                "efficiency_trend": "improving" if count > 0 else "stable"
            }
        
        return pattern_analysis
    
    def _calculate_overall_performance_score(self) -> float:
        """Calculate overall performance score"""
        if self.engine_metrics["total_evaluations"] == 0:
            return 0.0
        
        # Component scores
        success_rate = self.engine_metrics["successful_applications"] / self.engine_metrics["total_evaluations"]
        efficiency_score = min(1.0, 500 / max(1, self.engine_metrics["average_evaluation_time_ms"]))
        learning_score = self._calculate_learning_effectiveness()
        
        # Weighted overall score
        overall_score = (
            success_rate * 0.4 + 
            efficiency_score * 0.3 + 
            learning_score * 0.3
        )
        
        return round(overall_score, 3)
    
    def _estimate_performance_improvement(self) -> float:
        """Estimate performance improvement from optimizations"""
        # Simple estimation based on optimization adjustments
        if self.adaptive_engine:
            adjustment_count = len(self.adaptive_engine.priority_adjustments)
            return round(adjustment_count * 0.5, 2)  # 0.5% improvement per adjustment
        return 0.0
    
    def reset_enhanced_metrics(self):
        """Reset all enhanced metrics"""
        self.engine_metrics = {
            "total_evaluations": 0,
            "successful_applications": 0,
            "conflicts_detected": 0,
            "conflicts_resolved": 0,
            "adaptive_adjustments": 0,
            "learning_improvements": 0,
            "total_evaluation_time_ms": 0.0,
            "average_evaluation_time_ms": 0.0,
            "performance_score": 0.0
        }
        
        self.workflow_patterns.clear()
        self.rule_performance_history.clear()
        
        if self.adaptive_engine:
            self.adaptive_engine.reset_learning()
        
        self.simple_engine.reset_metrics()
        logger.info("Enhanced workflow rule engine metrics reset")