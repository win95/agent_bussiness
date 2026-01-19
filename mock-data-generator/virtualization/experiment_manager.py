"""
Experiment Manager for Hotel AI Virtualization with LangSmith
Advanced experiment management, A/B testing, and optimization
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import uuid
import asyncio

from .langsmith_integration import get_langsmith_integration

logger = logging.getLogger(__name__)

class ExperimentType(Enum):
    """Types of virtualization experiments"""
    COORDINATION_STRATEGY = "coordination_strategy"
    GUEST_BEHAVIOR_PATTERN = "guest_behavior_pattern"
    SCALABILITY_CONFIGURATION = "scalability_configuration"
    AGENT_SKILL_DISTRIBUTION = "agent_skill_distribution"
    ENVIRONMENT_SCALE = "environment_scale"

class ExperimentStatus(Enum):
    """Experiment status"""
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"

@dataclass
class ExperimentConfig:
    """Configuration for a virtualization experiment"""
    name: str
    description: str
    experiment_type: ExperimentType
    parameters: Dict[str, Any]
    hypothesis: str
    success_metrics: List[str]
    duration: Optional[timedelta] = None
    max_iterations: Optional[int] = None
    control_group_config: Optional[Dict[str, Any]] = None
    
@dataclass
class ExperimentResult:
    """Result of an experiment run"""
    experiment_id: str
    run_id: str
    config: ExperimentConfig
    status: ExperimentStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    metrics: Dict[str, float] = field(default_factory=dict)
    evaluation_results: Dict[str, Dict[str, float]] = field(default_factory=dict)
    error: Optional[str] = None
    insights: List[str] = field(default_factory=list)

class ExperimentManager:
    """Manages virtualization experiments with LangSmith integration"""
    
    def __init__(self):
        self.experiments: Dict[str, ExperimentConfig] = {}
        self.experiment_results: Dict[str, List[ExperimentResult]] = {}
        self.active_experiments: Dict[str, ExperimentResult] = {}
        self.langsmith_integration = get_langsmith_integration()
        
    async def create_experiment(self, config: ExperimentConfig) -> str:
        """Create a new experiment"""
        experiment_id = str(uuid.uuid4())
        
        self.experiments[experiment_id] = config
        self.experiment_results[experiment_id] = []
        
        # Create dataset for this experiment
        if self.langsmith_integration:
            dataset_name = f"experiment_{config.experiment_type.value}_{experiment_id[:8]}"
            await self.langsmith_integration.add_to_dataset(dataset_name, {
                "inputs": {"config": config.parameters, "hypothesis": config.hypothesis},
                "outputs": {"status": "created"},
                "tags": ["experiment", config.experiment_type.value]
            })
        
        logger.info(f"Created experiment {experiment_id}: {config.name}")
        return experiment_id
    
    async def run_experiment(self, experiment_id: str, 
                           virtualization_engine, 
                           control_group: bool = False) -> str:
        """Run an experiment"""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment {experiment_id} not found")
        
        config = self.experiments[experiment_id]
        run_id = str(uuid.uuid4())
        
        # Create experiment result
        result = ExperimentResult(
            experiment_id=experiment_id,
            run_id=run_id,
            config=config,
            status=ExperimentStatus.RUNNING,
            start_time=datetime.now()
        )
        
        self.active_experiments[run_id] = result
        
        try:
            # Run experiment with LangSmith tracing
            if self.langsmith_integration:
                async with self.langsmith_integration.create_virtualization_trace(
                    f"experiment_{config.experiment_type.value}",
                    {
                        "experiment_id": experiment_id,
                        "run_id": run_id,
                        "experiment_name": config.name,
                        "hypothesis": config.hypothesis,
                        "parameters": config.parameters,
                        "control_group": control_group
                    }
                ) as trace:
                    
                    # Apply experiment configuration
                    await self._apply_experiment_config(
                        virtualization_engine, 
                        config, 
                        control_group
                    )
                    
                    # Execute virtualization scenario
                    metrics = await self._execute_scenario(
                        virtualization_engine, 
                        config
                    )
                    
                    # Record results
                    result.metrics = metrics
                    
                    if trace:
                        trace.add_outputs({
                            "metrics": metrics,
                            "control_group": control_group,
                            "status": "completed"
                        })
            else:
                # Fallback without LangSmith
                await self._apply_experiment_config(
                    virtualization_engine, 
                    config, 
                    control_group
                )
                metrics = await self._execute_scenario(
                    virtualization_engine, 
                    config
                )
                result.metrics = metrics
            
            # Evaluate results
            result.evaluation_results = await self._evaluate_experiment(
                result.metrics, 
                config
            )
            
            # Generate insights
            result.insights = await self._generate_insights(
                result, 
                control_group
            )
            
            result.status = ExperimentStatus.COMPLETED
            result.end_time = datetime.now()
            
        except Exception as e:
            result.status = ExperimentStatus.FAILED
            result.error = str(e)
            result.end_time = datetime.now()
            logger.error(f"Experiment {run_id} failed: {e}")
        
        # Store result
        self.experiment_results[experiment_id].append(result)
        if run_id in self.active_experiments:
            del self.active_experiments[run_id]
        
        # Add to LangSmith dataset
        if self.langsmith_integration and result.status == ExperimentStatus.COMPLETED:
            await self.langsmith_integration.add_to_dataset(
                f"experiment_{config.experiment_type.value}_{experiment_id[:8]}",
                {
                    "inputs": {
                        "config": config.parameters,
                        "hypothesis": config.hypothesis,
                        "control_group": control_group
                    },
                    "outputs": {
                        "metrics": result.metrics,
                        "evaluation": result.evaluation_results,
                        "insights": result.insights
                    },
                    "tags": ["experiment", config.experiment_type.value, "completed"]
                }
            )
        
        return run_id
    
    async def _apply_experiment_config(self, virtualization_engine, 
                                     config: ExperimentConfig, 
                                     control_group: bool):
        """Apply experiment configuration to virtualization engine"""
        
        # Use control group configuration if specified
        parameters = config.control_group_config if control_group else config.parameters
        
        if config.experiment_type == ExperimentType.COORDINATION_STRATEGY:
            # Apply coordination strategy
            if hasattr(virtualization_engine, 'coordination_manager'):
                strategy = parameters.get("coordination_strategy", "load_balancing")
                await virtualization_engine.coordination_manager.set_coordination_strategy(strategy)
        
        elif config.experiment_type == ExperimentType.GUEST_BEHAVIOR_PATTERN:
            # Apply guest behavior pattern
            if hasattr(virtualization_engine, 'guest_simulator'):
                pattern = parameters.get("behavior_pattern", "standard")
                await virtualization_engine.guest_simulator.set_behavior_pattern(pattern)
        
        elif config.experiment_type == ExperimentType.SCALABILITY_CONFIGURATION:
            # Apply scalability configuration
            if hasattr(virtualization_engine, 'scalability_framework'):
                scale_config = parameters.get("scale_config", {})
                await virtualization_engine.scalability_framework.configure(scale_config)
        
        elif config.experiment_type == ExperimentType.AGENT_SKILL_DISTRIBUTION:
            # Apply agent skill distribution
            if hasattr(virtualization_engine, 'orchestrator'):
                skill_dist = parameters.get("skill_distribution", {})
                await virtualization_engine.orchestrator.configure_agent_skills(skill_dist)
        
        elif config.experiment_type == ExperimentType.ENVIRONMENT_SCALE:
            # Apply environment scale
            if hasattr(virtualization_engine, 'orchestrator'):
                env_config = {
                    "agent_count": parameters.get("agent_count", 10),
                    "guest_count": parameters.get("guest_count", 25),
                    "scale": parameters.get("scale", "medium")
                }
                await virtualization_engine.orchestrator.configure_environment(env_config)
    
    async def _execute_scenario(self, virtualization_engine, config: ExperimentConfig) -> Dict[str, float]:
        """Execute virtualization scenario for experiment"""
        metrics = {}
        
        try:
            # Start virtual environment
            env_id = await virtualization_engine.start_virtual_environment(config.parameters)
            
            # Run scenarios based on experiment type
            if config.experiment_type == ExperimentType.COORDINATION_STRATEGY:
                # Run coordination-heavy scenario
                result = await virtualization_engine.simulate_emergency_scenario(
                    "test_scenario", 
                    config.parameters.get("agent_count", 10)
                )
                metrics = {
                    "coordination_efficiency": result.get("coordination_metrics", {}).get("efficiency", 0.0),
                    "average_response_time": result.get("average_response_time", 0.0),
                    "task_completion_rate": result.get("coordination_metrics", {}).get("task_completion_rate", 0.0)
                }
            
            elif config.experiment_type == ExperimentType.GUEST_BEHAVIOR_PATTERN:
                # Run guest interaction scenario
                result = await virtualization_engine.simulate_booking_journeys(
                    config.parameters.get("guest_count", 20)
                )
                metrics = {
                    "guest_satisfaction": result.get("analytics", {}).get("average_satisfaction", 0.0),
                    "interaction_efficiency": result.get("journey_summary", {}).get("average_value", 0.0),
                    "service_quality": result.get("analytics", {}).get("service_quality_score", 0.0)
                }
            
            elif config.experiment_type == ExperimentType.SCALABILITY_CONFIGURATION:
                # Run scalability test
                test_config = {
                    "concurrent_users": config.parameters.get("concurrent_users", 50),
                    "duration_minutes": config.parameters.get("duration", 10)
                }
                result = await virtualization_engine.run_scalability_test(test_config)
                report = result.get("comprehensive_report", {})
                metrics = {
                    "throughput": report.get("performance_metrics", {}).get("requests_per_second", 0.0),
                    "response_time": report.get("performance_metrics", {}).get("average_response_time", 0.0),
                    "error_rate": report.get("performance_metrics", {}).get("error_rate", 0.0)
                }
            
            else:
                # Default: run basic scenario and collect comprehensive metrics
                report = await virtualization_engine.generate_comprehensive_report()
                metrics = {
                    "overall_performance": report.get("performance_score", {}).get("overall_score", 0.0),
                    "coordination_efficiency": report.get("component_status", {}).get("coordination_manager", {}).get("efficiency", 0.0),
                    "guest_satisfaction": report.get("component_status", {}).get("guest_simulator", {}).get("satisfaction", 0.0)
                }
        
        except Exception as e:
            logger.error(f"Error executing scenario for experiment: {e}")
            metrics = {"error": 1.0}
        
        return metrics
    
    async def _evaluate_experiment(self, metrics: Dict[str, float], 
                                config: ExperimentConfig) -> Dict[str, Dict[str, float]]:
        """Evaluate experiment results"""
        evaluation_results = {}
        
        try:
            # Import here to avoid circular imports
            from .langsmith_evaluators import run_all_evaluations
            
            # Create mock run object for evaluation
            class MockRun:
                def __init__(self, metrics: Dict[str, float]):
                    self.outputs = {"quality_metrics": metrics}
            
            mock_run = MockRun(metrics)
            example = {"experiment_type": config.experiment_type.value}
            
            # Run all relevant evaluators
            evaluation_results = run_all_evaluations(mock_run, example)
            
        except Exception as e:
            logger.error(f"Error evaluating experiment: {e}")
            evaluation_results = {"evaluation_error": {"error": 1.0}}
        
        return evaluation_results
    
    async def _generate_insights(self, result: ExperimentResult, 
                               control_group: bool) -> List[str]:
        """Generate insights from experiment results"""
        insights = []
        
        try:
            metrics = result.metrics
            
            # Generate insights based on experiment type
            if result.config.experiment_type == ExperimentType.COORDINATION_STRATEGY:
                efficiency = metrics.get("coordination_efficiency", 0.0)
                if efficiency > 0.8:
                    insights.append("High coordination efficiency achieved")
                elif efficiency < 0.5:
                    insights.append("Low coordination efficiency - strategy may need optimization")
                else:
                    insights.append("Moderate coordination efficiency")
                
                if control_group:
                    insights.append("Control group baseline established")
                else:
                    insights.append("Experimental variation tested")
            
            elif result.config.experiment_type == ExperimentType.GUEST_BEHAVIOR_PATTERN:
                satisfaction = metrics.get("guest_satisfaction", 0.0)
                if satisfaction > 0.8:
                    insights.append("High guest satisfaction achieved")
                elif satisfaction < 0.5:
                    insights.append("Low guest satisfaction - behavior pattern needs improvement")
                else:
                    insights.append("Moderate guest satisfaction")
            
            # Add generic insights
            if metrics.get("error", 0.0) > 0.0:
                insights.append("Errors detected during execution")
            
            if result.status == ExperimentStatus.COMPLETED:
                insights.append("Experiment completed successfully")
        
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            insights.append("Insight generation failed")
        
        return insights
    
    async def compare_experiments(self, experiment_id_1: str, 
                               experiment_id_2: str) -> Dict[str, Any]:
        """Compare results of two experiments"""
        if experiment_id_1 not in self.experiments:
            raise ValueError(f"Experiment {experiment_id_1} not found")
        if experiment_id_2 not in self.experiments:
            raise ValueError(f"Experiment {experiment_id_2} not found")
        
        results_1 = self.experiment_results[experiment_id_1]
        results_2 = self.experiment_results[experiment_id_2]
        
        if not results_1 or not results_2:
            return {"error": "Both experiments must have completed runs"}
        
        # Get latest completed results
        latest_1 = max(results_1, key=lambda r: r.end_time or r.start_time)
        latest_2 = max(results_2, key=lambda r: r.end_time or r.start_time)
        
        if latest_1.status != ExperimentStatus.COMPLETED or latest_2.status != ExperimentStatus.COMPLETED:
            return {"error": "Both experiments must have completed successfully"}
        
        # Compare metrics
        comparison = {
            "experiment_1": {
                "name": self.experiments[experiment_id_1].name,
                "metrics": latest_1.metrics,
                "evaluation": latest_1.evaluation_results
            },
            "experiment_2": {
                "name": self.experiments[experiment_id_2].name,
                "metrics": latest_2.metrics,
                "evaluation": latest_2.evaluation_results
            },
            "comparison": {}
        }
        
        # Calculate differences
        for metric_name in latest_1.metrics:
            if metric_name in latest_2.metrics:
                val1 = latest_1.metrics[metric_name]
                val2 = latest_2.metrics[metric_name]
                difference = val2 - val1
                percentage_change = (difference / val1 * 100) if val1 != 0 else 0
                
                comparison["comparison"][metric_name] = {
                    "experiment_1_value": val1,
                    "experiment_2_value": val2,
                    "difference": difference,
                    "percentage_change": percentage_change,
                    "winner": "experiment_2" if difference > 0 else "experiment_1" if difference < 0 else "tie"
                }
        
        return comparison
    
    async def get_experiment_summary(self, experiment_id: str) -> Dict[str, Any]:
        """Get summary of experiment"""
        if experiment_id not in self.experiments:
            return {"error": "Experiment not found"}
        
        config = self.experiments[experiment_id]
        results = self.experiment_results[experiment_id]
        
        if not results:
            return {
                "experiment": {
                    "id": experiment_id,
                    "config": config,
                    "status": "no_runs",
                    "runs": 0
                }
            }
        
        # Calculate summary statistics
        completed_results = [r for r in results if r.status == ExperimentStatus.COMPLETED]
        
        summary = {
            "experiment": {
                "id": experiment_id,
                "name": config.name,
                "type": config.experiment_type.value,
                "description": config.description,
                "hypothesis": config.hypothesis
            },
            "summary": {
                "total_runs": len(results),
                "completed_runs": len(completed_results),
                "failed_runs": len([r for r in results if r.status == ExperimentStatus.FAILED]),
                "success_rate": len(completed_results) / len(results) if results else 0.0
            }
        }
        
        if completed_results:
            # Calculate average metrics
            all_metrics = {}
            for result in completed_results:
                for metric_name, value in result.metrics.items():
                    if metric_name not in all_metrics:
                        all_metrics[metric_name] = []
                    all_metrics[metric_name].append(value)
            
            summary["average_metrics"] = {}
            for metric_name, values in all_metrics.items():
                summary["average_metrics"][metric_name] = {
                    "mean": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
        
        return summary
    
    async def list_experiments(self, status_filter: Optional[ExperimentStatus] = None) -> List[Dict[str, Any]]:
        """List all experiments"""
        experiments = []
        
        for experiment_id, config in self.experiments.items():
            results = self.experiment_results[experiment_id]
            
            # Determine overall status
            if status_filter:
                latest_completed = next(
                    (r for r in reversed(results) if r.status == status_filter), 
                    None
                )
                if not latest_completed:
                    continue
            
            latest_result = results[-1] if results else None
            overall_status = latest_result.status if latest_result else ExperimentStatus.PLANNED
            
            experiments.append({
                "id": experiment_id,
                "name": config.name,
                "type": config.experiment_type.value,
                "status": overall_status.value,
                "runs": len(results),
                "created_date": results[0].start_time.isoformat() if results else None,
                "last_run_date": latest_result.start_time.isoformat() if latest_result else None
            })
        
        return experiments