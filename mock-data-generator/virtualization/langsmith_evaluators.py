"""
LangSmith Evaluators for Hotel AI Virtualization
Custom evaluation functions for virtualization performance metrics
"""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

try:
    from langsmith import Run
except ImportError:
    # Fallback for older langsmith versions
    class Run:
        def __init__(self, *args, **kwargs):
            self.outputs = kwargs.get('outputs', {})
            self.start_time = kwargs.get('start_time', None)
            self.end_time = kwargs.get('end_time', None)
            self.status = kwargs.get('status', 'unknown')

logger = logging.getLogger(__name__)

@dataclass
class EvaluationResult:
    """Result of an evaluation"""
    score: float
    explanation: str
    metadata: Dict[str, Any]

class CoordinationEfficiencyEvaluator:
    """Evaluates agent coordination efficiency"""
    
    def __init__(self):
        self.name = "coordination_efficiency"
        self.description = "Evaluates how efficiently agents coordinate and complete tasks"
    
    def __call__(self, run: Run, example: Dict[str, Any]) -> Dict[str, float]:
        """Evaluate coordination efficiency from a run"""
        try:
            outputs = run.outputs or {}
            metrics = outputs.get("coordination_metrics", {})
            
            # Key coordination metrics
            task_completion_rate = metrics.get("task_completion_rate", 0.0)
            coordination_time = metrics.get("average_coordination_time", float('inf'))
            load_balance_score = metrics.get("load_balance_score", 0.0)
            agent_utilization = metrics.get("agent_utilization", 0.0)
            
            # Calculate efficiency score
            efficiency_score = (
                task_completion_rate * 0.4 +
                (1 - min(coordination_time / 300, 1)) * 0.3 +  # Normalize to 5 minutes
                load_balance_score * 0.2 +
                agent_utilization * 0.1
            )
            
            return {
                "coordination_efficiency_score": round(efficiency_score, 3),
                "task_completion_rate": round(task_completion_rate, 3),
                "coordination_time_score": round(1 - min(coordination_time / 300, 1), 3),
                "load_balance_score": round(load_balance_score, 3),
                "agent_utilization_score": round(agent_utilization, 3)
            }
            
        except Exception as e:
            logger.error(f"Error in coordination efficiency evaluation: {e}")
            return {
                "coordination_efficiency_score": 0.0,
                "task_completion_rate": 0.0,
                "coordination_time_score": 0.0,
                "load_balance_score": 0.0,
                "agent_utilization_score": 0.0
            }

class GuestSatisfactionEvaluator:
    """Evaluates guest satisfaction outcomes"""
    
    def __init__(self):
        self.name = "guest_satisfaction"
        self.description = "Evaluates guest satisfaction from service interactions"
    
    def __call__(self, run: Run, example: Dict[str, Any]) -> Dict[str, float]:
        """Evaluate guest satisfaction from a run"""
        try:
            outputs = run.outputs or {}
            interaction_data = outputs.get("interaction_data", {})
            
            # Key satisfaction metrics
            satisfaction_score = interaction_data.get("average_satisfaction", 0.0)
            service_quality = interaction_data.get("service_quality_score", 0.0)
            response_time = interaction_data.get("average_response_time", float('inf'))
            resolution_rate = interaction_data.get("issue_resolution_rate", 0.0)
            loyalty_impact = interaction_data.get("loyalty_impact_score", 0.0)
            
            # Calculate overall satisfaction score
            overall_satisfaction = (
                satisfaction_score * 0.3 +
                service_quality * 0.25 +
                (1 - min(response_time / 180, 1)) * 0.2 +  # Normalize to 3 minutes
                resolution_rate * 0.15 +
                loyalty_impact * 0.1
            )
            
            return {
                "overall_satisfaction_score": round(overall_satisfaction, 3),
                "satisfaction_score": round(satisfaction_score, 3),
                "service_quality_score": round(service_quality, 3),
                "response_time_score": round(1 - min(response_time / 180, 1), 3),
                "resolution_rate": round(resolution_rate, 3),
                "loyalty_impact_score": round(loyalty_impact, 3)
            }
            
        except Exception as e:
            logger.error(f"Error in guest satisfaction evaluation: {e}")
            return {
                "overall_satisfaction_score": 0.0,
                "satisfaction_score": 0.0,
                "service_quality_score": 0.0,
                "response_time_score": 0.0,
                "resolution_rate": 0.0,
                "loyalty_impact_score": 0.0
            }

class ScalabilityPerformanceEvaluator:
    """Evaluates scalability and performance of virtualization"""
    
    def __init__(self):
        self.name = "scalability_performance"
        self.description = "Evaluates system performance under load"
    
    def __call__(self, run: Run, example: Dict[str, Any]) -> Dict[str, float]:
        """Evaluate scalability performance from a run"""
        try:
            outputs = run.outputs or {}
            performance_data = outputs.get("performance_metrics", {})
            
            # Key performance metrics
            throughput = performance_data.get("requests_per_second", 0.0)
            response_time = performance_data.get("average_response_time", float('inf'))
            error_rate = performance_data.get("error_rate", 1.0)
            resource_utilization = performance_data.get("resource_utilization", 0.0)
            scalability_factor = performance_data.get("scalability_factor", 0.0)
            
            # Calculate performance score
            # Normalize throughput (higher is better, target 1000 req/s)
            throughput_score = min(throughput / 1000, 1.0)
            
            # Normalize response time (lower is better, target <500ms)
            response_time_score = 1 - min(response_time / 500, 1.0)
            
            # Error rate (lower is better)
            error_rate_score = 1 - error_rate
            
            # Resource utilization (optimal around 70-80%)
            if resource_utilization < 0.7:
                utilization_score = resource_utilization / 0.7
            elif resource_utilization <= 0.8:
                utilization_score = 1.0
            else:
                utilization_score = max(0, 1.2 - resource_utilization)
            
            # Overall performance score
            overall_performance = (
                throughput_score * 0.3 +
                response_time_score * 0.25 +
                error_rate_score * 0.2 +
                utilization_score * 0.15 +
                scalability_factor * 0.1
            )
            
            return {
                "overall_performance_score": round(overall_performance, 3),
                "throughput_score": round(throughput_score, 3),
                "response_time_score": round(response_time_score, 3),
                "error_rate_score": round(error_rate_score, 3),
                "resource_utilization_score": round(utilization_score, 3),
                "scalability_factor": round(scalability_factor, 3)
            }
            
        except Exception as e:
            logger.error(f"Error in scalability performance evaluation: {e}")
            return {
                "overall_performance_score": 0.0,
                "throughput_score": 0.0,
                "response_time_score": 0.0,
                "error_rate_score": 0.0,
                "resource_utilization_score": 0.0,
                "scalability_factor": 0.0
            }

class AgentBehaviorConsistencyEvaluator:
    """Evaluates consistency of agent behavior patterns"""
    
    def __init__(self):
        self.name = "agent_behavior_consistency"
        self.description = "Evaluates how consistently agents follow expected behavior patterns"
    
    def __call__(self, run: Run, example: Dict[str, Any]) -> Dict[str, float]:
        """Evaluate agent behavior consistency from a run"""
        try:
            outputs = run.outputs or {}
            behavior_data = outputs.get("agent_behavior_data", {})
            
            # Consistency metrics
            decision_consistency = behavior_data.get("decision_consistency_score", 0.0)
            skill_matching_accuracy = behavior_data.get("skill_matching_accuracy", 0.0)
            response_pattern_variance = behavior_data.get("response_pattern_variance", 1.0)
            role_adherence = behavior_data.get("role_adherence_score", 0.0)
            learning_progress = behavior_data.get("learning_progress_score", 0.0)
            
            # Calculate consistency score (lower variance is better)
            pattern_consistency = 1 - min(response_pattern_variance, 1.0)
            
            # Overall consistency score
            overall_consistency = (
                decision_consistency * 0.3 +
                skill_matching_accuracy * 0.25 +
                pattern_consistency * 0.2 +
                role_adherence * 0.15 +
                learning_progress * 0.1
            )
            
            return {
                "overall_consistency_score": round(overall_consistency, 3),
                "decision_consistency_score": round(decision_consistency, 3),
                "skill_matching_accuracy_score": round(skill_matching_accuracy, 3),
                "pattern_consistency_score": round(pattern_consistency, 3),
                "role_adherence_score": round(role_adherence, 3),
                "learning_progress_score": round(learning_progress, 3)
            }
            
        except Exception as e:
            logger.error(f"Error in agent behavior consistency evaluation: {e}")
            return {
                "overall_consistency_score": 0.0,
                "decision_consistency_score": 0.0,
                "skill_matching_accuracy_score": 0.0,
                "pattern_consistency_score": 0.0,
                "role_adherence_score": 0.0,
                "learning_progress_score": 0.0
            }

class VirtualizationQualityEvaluator:
    """Overall evaluation of virtualization quality and realism"""
    
    def __init__(self):
        self.name = "virtualization_quality"
        self.description = "Evaluates overall quality and realism of virtualization"
    
    def __call__(self, run: Run, example: Dict[str, Any]) -> Dict[str, float]:
        """Evaluate overall virtualization quality from a run"""
        try:
            outputs = run.outputs or {}
            quality_data = outputs.get("quality_metrics", {})
            
            # Quality metrics
            realism_score = quality_data.get("realism_score", 0.0)
            complexity_adequacy = quality_data.get("complexity_adequacy_score", 0.0)
            data_fidelity = quality_data.get("data_fidelity_score", 0.0)
            behavior_authenticity = quality_data.get("behavior_authenticity_score", 0.0)
            system_integration = quality_data.get("system_integration_score", 0.0)
            
            # Overall quality score
            overall_quality = (
                realism_score * 0.3 +
                complexity_adequacy * 0.25 +
                data_fidelity * 0.2 +
                behavior_authenticity * 0.15 +
                system_integration * 0.1
            )
            
            return {
                "overall_quality_score": round(overall_quality, 3),
                "realism_score": round(realism_score, 3),
                "complexity_adequacy_score": round(complexity_adequacy, 3),
                "data_fidelity_score": round(data_fidelity, 3),
                "behavior_authenticity_score": round(behavior_authenticity, 3),
                "system_integration_score": round(system_integration, 3)
            }
            
        except Exception as e:
            logger.error(f"Error in virtualization quality evaluation: {e}")
            return {
                "overall_quality_score": 0.0,
                "realism_score": 0.0,
                "complexity_adequacy_score": 0.0,
                "data_fidelity_score": 0.0,
                "behavior_authenticity_score": 0.0,
                "system_integration_score": 0.0
            }

# Registry of all evaluators
EVALUATOR_REGISTRY = {
    "coordination_efficiency": CoordinationEfficiencyEvaluator(),
    "guest_satisfaction": GuestSatisfactionEvaluator(),
    "scalability_performance": ScalabilityPerformanceEvaluator(),
    "agent_behavior_consistency": AgentBehaviorConsistencyEvaluator(),
    "virtualization_quality": VirtualizationQualityEvaluator()
}

def get_evaluator(evaluator_name: str) -> Optional[object]:
    """Get evaluator by name from registry"""
    return EVALUATOR_REGISTRY.get(evaluator_name)

def get_all_evaluators() -> Dict[str, object]:
    """Get all registered evaluators"""
    return EVALUATOR_REGISTRY.copy()

def run_evaluation(evaluator_name: str, run: Run, example: Dict[str, Any]) -> Optional[Dict[str, float]]:
    """Run a specific evaluation"""
    evaluator = get_evaluator(evaluator_name)
    if evaluator:
        return evaluator(run, example)
    return None

def run_all_evaluations(run: Run, example: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    """Run all evaluations on a run"""
    results = {}
    for name, evaluator in EVALUATOR_REGISTRY.items():
        try:
            results[name] = evaluator(run, example)
        except Exception as e:
            logger.error(f"Error running evaluator {name}: {e}")
            results[name] = {"error": str(e)}
    return results