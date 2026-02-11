# ai-pms-app/workflows/dynamic/rules/core/adaptive_engine.py
"""
Adaptive rule engine with learning capabilities
Enhances the basic inference engine with adaptive features
"""

import logging
import time
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field

from .structures import WorkflowFact, WorkflowRule, RuleResult, RuleEvaluationContext
from .pattern_matching import SimplePatternMatcher

logger = logging.getLogger(__name__)


@dataclass
class RulePerformance:
    """Track rule performance metrics"""
    rule_id: str
    times_applied: int = 0
    times_successful: int = 0
    average_confidence: float = 0.0
    average_processing_time_ms: float = 0.0
    success_rate: float = 0.0
    last_applied: Optional[datetime] = None
    learning_score: float = 0.0
    
    def update_performance(self, result: RuleResult):
        """Update performance metrics with new result"""
        self.times_applied += 1
        if result.success:
            self.times_successful += 1
        
        # Update averages
        self.average_confidence = (
            (self.average_confidence * (self.times_applied - 1) + result.confidence) / 
            self.times_applied
        )
        
        self.average_processing_time_ms = (
            (self.average_processing_time_ms * (self.times_applied - 1) + result.processing_time_ms) / 
            self.times_applied
        )
        
        self.success_rate = self.times_successful / self.times_applied
        self.last_applied = datetime.utcnow()
        
        # Calculate learning score
        self.learning_score = (
            self.success_rate * 0.4 + 
            self.average_confidence * 0.3 + 
            min(1.0, 100 / self.average_processing_time_ms) * 0.3
        )


@dataclass
class AdaptiveConfig:
    """Configuration for adaptive rule engine"""
    enable_learning: bool = True
    learning_threshold: float = 0.7
    performance_window: int = 100  # Number of recent applications to consider
    auto_priority_adjustment: bool = True
    max_priority_adjustment: int = 2
    confidence_decay_rate: float = 0.95  # Decay factor for old performance


class AdaptiveRuleEngine:
    """Enhanced rule engine with adaptive learning capabilities"""
    
    def __init__(self, config: AdaptiveConfig = None):
        self.config = config or AdaptiveConfig()
        self.pattern_matcher = SimplePatternMatcher()
        
        # Performance tracking
        self.rule_performance: Dict[str, RulePerformance] = {}
        self.global_metrics = {
            "total_evaluations": 0,
            "total_applications": 0,
            "adaptive_adjustments": 0,
            "learning_updates": 0,
            "success_rate_improvement": 0.0,
            "average_confidence_improvement": 0.0
        }
        
        # Rule priority adjustments
        self.priority_adjustments: Dict[str, int] = {}
        
        logger.info("AdaptiveRuleEngine initialized")
    
    def evaluate_rules_adaptive(self, rules: List[WorkflowRule], 
                               context: RuleEvaluationContext) -> List[RuleResult]:
        """
        Evaluate rules with adaptive adjustments and learning
        
        Args:
            rules: List of rules to evaluate
            context: Evaluation context
            
        Returns:
            List of rule results with adaptive enhancements
        """
        start_time = time.time()
        
        # Apply adaptive priority adjustments
        adjusted_rules = self._apply_priority_adjustments(rules)
        
        # Sort by adjusted priorities
        sorted_rules = sorted(
            adjusted_rules, 
            key=lambda r: self._get_adjusted_priority(r), 
            reverse=True
        )
        
        results = []
        successful_rules = []
        
        for rule in sorted_rules:
            result = self._evaluate_rule_with_adaptation(rule, context)
            results.append(result)
            
            if result.success:
                successful_rules.append(result)
            
            # Update performance tracking
            self._update_rule_performance(rule.id, result)
        
        # Apply adaptive learning if enabled
        if self.config.enable_learning:
            self._apply_learning_adjustments(results, context)
        
        # Update global metrics
        self.global_metrics["total_evaluations"] += len(rules)
        self.global_metrics["total_applications"] += len([r for r in results if r.success])
        
        processing_time = int((time.time() - start_time) * 1000)
        logger.info(f"Adaptive rule evaluation completed in {processing_time}ms, {len(successful_rules)} rules applied")
        
        return results
    
    def _apply_priority_adjustments(self, rules: List[WorkflowRule]) -> List[WorkflowRule]:
        """Apply learned priority adjustments to rules"""
        if not self.config.auto_priority_adjustment:
            return rules
        
        adjusted_rules = []
        for rule in rules:
            adjusted_rule = rule
            adjustment = self.priority_adjustments.get(rule.id, 0)
            
            if adjustment != 0:
                # Create adjusted copy
                import copy
                adjusted_rule = copy.deepcopy(rule)
                adjusted_rule.priority = max(1, rule.priority + adjustment)
                adjusted_rule.priority_adjustment = adjustment
            
            adjusted_rules.append(adjusted_rule)
        
        return adjusted_rules
    
    def _get_adjusted_priority(self, rule: WorkflowRule) -> int:
        """Get priority with adaptive adjustments"""
        base_priority = rule.priority
        adjustment = self.priority_adjustments.get(rule.id, 0)
        
        return max(1, base_priority + adjustment)
    
    def _evaluate_rule_with_adaptation(self, rule: WorkflowRule, 
                                      context: RuleEvaluationContext) -> RuleResult:
        """Evaluate single rule with adaptive enhancements"""
        start_time = time.time()
        
        try:
            # Check if rule has adaptive confidence adjustment
            rule_performance = self.rule_performance.get(rule.id)
            
            # Adjust confidence threshold based on performance
            adjusted_threshold = context.max_confidence_threshold
            if rule_performance:
                if rule_performance.success_rate < 0.5:
                    adjusted_threshold *= 0.8  # Lower threshold for struggling rules
                elif rule_performance.success_rate > 0.9:
                    adjusted_threshold *= 1.1  # Raise threshold for high-performing rules
            
            # Standard rule evaluation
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
                    explanation="Conditions not met",
                    processing_time_ms=int((time.time() - start_time) * 1000)
                )
            
            # Apply actions with adaptive confidence
            adaptive_confidence = self._calculate_adaptive_confidence(rule, rule_performance)
            actions_taken = self._apply_adaptive_actions(rule, context, adaptive_confidence)
            
            # Update rule times applied
            rule.times_applied += 1
            rule.last_applied = datetime.utcnow().isoformat()
            
            processing_time = int((time.time() - start_time) * 1000)
            
            return RuleResult(
                rule_id=rule.id,
                rule_name=rule.name,
                success=True,
                confidence=adaptive_confidence,
                actions_taken=actions_taken,
                explanation=f"Rule applied successfully with adaptive confidence: {adaptive_confidence:.2f}",
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Error in adaptive rule evaluation {rule.id}: {e}")
            return RuleResult(
                rule_id=rule.id,
                rule_name=rule.name,
                success=False,
                confidence=0.0,
                explanation=f"Adaptive evaluation error: {str(e)}",
                processing_time_ms=int((time.time() - start_time) * 1000)
            )
    
    def _calculate_adaptive_confidence(self, rule: WorkflowRule, 
                                   performance: Optional[RulePerformance]) -> float:
        """Calculate adaptive confidence based on rule performance"""
        base_confidence = rule.confidence
        
        if not performance or performance.times_applied < 5:
            return base_confidence
        
        # Adjust confidence based on performance
        performance_factor = performance.success_rate * 0.4 + performance.average_confidence * 0.3
        
        # Time efficiency factor
        efficiency_factor = min(1.0, 200 / max(1, performance.average_processing_time_ms))
        
        adaptive_confidence = base_confidence * (1.0 + (performance_factor * efficiency_factor * 0.3))
        
        return min(1.0, adaptive_confidence)
    
    def _apply_adaptive_actions(self, rule: WorkflowRule, context: RuleEvaluationContext,
                               confidence: float) -> List[Dict[str, Any]]:
        """Apply rule actions with adaptive modifications"""
        actions = []
        
        for action in rule.actions:
            action_data = action.get("data", {}).copy()
            
            # Add adaptive confidence to actions
            action_data["adaptive_confidence"] = confidence
            action_data["adaptation_applied"] = True
            
            # Add performance-based adjustments
            performance = self.rule_performance.get(rule.id)
            if performance:
                action_data["performance_context"] = {
                    "success_rate": performance.success_rate,
                    "times_applied": performance.times_applied,
                    "learning_score": performance.learning_score
                }
            
            actions.append({
                "type": action.get("type"),
                "data": action_data
            })
        
        return actions
    
    def _update_rule_performance(self, rule_id: str, result: RuleResult):
        """Update performance tracking for a rule"""
        if rule_id not in self.rule_performance:
            self.rule_performance[rule_id] = RulePerformance(rule_id=rule_id)
        
        self.rule_performance[rule_id].update_performance(result)
    
    def _apply_learning_adjustments(self, results: List[RuleResult], 
                                  context: RuleEvaluationContext):
        """Apply learning adjustments based on recent performance"""
        if len(results) < 2:
            return
        
        # Analyze rule success patterns
        successful_rules = [r for r in results if r.success]
        failed_rules = [r for r in results if not r.success]
        
        # Adjust priorities based on performance
        for result in results:
            rule_performance = self.rule_performance.get(result.rule_id)
            if not rule_performance or rule_performance.times_applied < 10:
                continue
            
            # Calculate priority adjustment
            if rule_performance.success_rate > 0.9:
                # High-performing rule - increase priority
                adjustment = min(self.config.max_priority_adjustment, 
                               self.config.max_priority_adjustment // 2)
            elif rule_performance.success_rate < 0.3:
                # Poor-performing rule - decrease priority
                adjustment = -min(self.config.max_priority_adjustment, 
                                 self.config.max_priority_adjustment // 2)
            else:
                adjustment = 0
            
            if adjustment != 0:
                current_adjustment = self.priority_adjustments.get(result.rule_id, 0)
                new_adjustment = max(-self.config.max_priority_adjustment,
                                   min(self.config.max_priority_adjustment, 
                                       current_adjustment + adjustment))
                
                if new_adjustment != current_adjustment:
                    self.priority_adjustments[result.rule_id] = new_adjustment
                    self.global_metrics["adaptive_adjustments"] += 1
                    logger.info(f"Adjusted priority for rule {result.rule_id}: {new_adjustment:+d}")
    
    def get_performance_insights(self) -> Dict[str, Any]:
        """Get insights about rule performance"""
        insights = {
            "total_rules_tracked": len(self.rule_performance),
            "high_performing_rules": [],
            "underperforming_rules": [],
            "learning_adjustments_made": self.global_metrics["adaptive_adjustments"],
            "average_success_rate": 0.0,
            "top_rules_by_usage": [],
            "recent_learning_trends": {}
        }
        
        # Categorize rules by performance
        for rule_id, performance in self.rule_performance.items():
            if performance.times_applied >= 10:
                if performance.success_rate > 0.85:
                    insights["high_performing_rules"].append(rule_id)
                elif performance.success_rate < 0.4:
                    insights["underperforming_rules"].append(rule_id)
        
        # Calculate averages
        if self.rule_performance:
            insights["average_success_rate"] = sum(p.success_rate for p in self.rule_performance.values()) / len(self.rule_performance)
        
        # Top rules by usage
        top_rules = sorted(self.rule_performance.items(), 
                         key=lambda x: x[1].times_applied, reverse=True)[:5]
        insights["top_rules_by_usage"] = [
            {"rule_id": rid, "times_applied": perf.times_applied} 
            for rid, perf in top_rules
        ]
        
        return insights
    
    def reset_learning(self):
        """Reset all learning data"""
        self.rule_performance.clear()
        self.priority_adjustments.clear()
        self.global_metrics["adaptive_adjustments"] = 0
        self.global_metrics["learning_updates"] = 0
        
        logger.info("Adaptive rule engine learning reset")
    
    def get_adaptive_metrics(self) -> Dict[str, Any]:
        """Get comprehensive adaptive engine metrics"""
        return {
            "rule_performance": {rid: {
                "times_applied": perf.times_applied,
                "success_rate": perf.success_rate,
                "learning_score": perf.learning_score,
                "priority_adjustment": self.priority_adjustments.get(rid, 0)
            } for rid, perf in self.rule_performance.items()},
            "global_metrics": self.global_metrics,
            "config": {
                "enable_learning": self.config.enable_learning,
                "learning_threshold": self.config.learning_threshold,
                "auto_priority_adjustment": self.config.auto_priority_adjustment
            },
            "priority_adjustments": self.priority_adjustments
        }