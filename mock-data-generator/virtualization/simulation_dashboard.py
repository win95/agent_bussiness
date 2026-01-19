"""
Simulation Control Dashboard for Hotel AI Virtualization
Comprehensive dashboard for managing and monitoring virtualization scenarios
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging
from collections import defaultdict, deque
import uuid

from .virtual_data_architecture import (
    VirtualizationConfig, VirtualizationScale, SimulationComplexity,
    VirtualClock
)
from .multi_agent_coordination import CoordinationManager
from .guest_interaction_system import GuestInteractionSimulator
from .scalability_testing import ScalabilityTestFramework, LoadTestConfig, TestType
from .integration_layer import VirtualizationOrchestrator, IntegrationConfig

logger = logging.getLogger(__name__)

class DashboardState(Enum):
    """Dashboard operational states"""
    IDLE = "idle"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    ERROR = "error"

class ScenarioType(Enum):
    """Types of simulation scenarios"""
    BASIC_OPERATIONS = "basic_operations"
    PEAK_DEMAND = "peak_demand"
    EMERGENCY_RESPONSE = "emergency_response"
    STAFF_OPTIMIZATION = "staff_optimization"
    CUSTOMER_EXPERIENCE = "customer_experience"
    SCALABILITY_STRESS = "scalability_stress"
    CUSTOM = "custom"

@dataclass
class SimulationScenario:
    """Simulation scenario definition"""
    id: str
    name: str
    description: str
    scenario_type: ScenarioType
    virtualization_config: VirtualizationConfig
    integration_config: IntegrationConfig
    parameters: Dict[str, Any] = field(default_factory=dict)
    expected_duration: timedelta = field(default_factory=lambda: timedelta(hours=1))
    created_at: datetime = field(default_factory=datetime.now)
    created_by: str = "dashboard_user"
    tags: List[str] = field(default_factory=list)

@dataclass
class SimulationExecution:
    """Execution instance of a simulation scenario"""
    id: str
    scenario_id: str
    state: DashboardState = DashboardState.IDLE
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration: Optional[timedelta] = None
    progress: float = 0.0  # 0.0 to 1.0
    current_step: str = "Not started"
    total_steps: int = 0
    completed_steps: int = 0
    metrics: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # Component references
    orchestrator: Optional[VirtualizationOrchestrator] = None
    coordination_manager: Optional[CoordinationManager] = None
    guest_simulator: Optional[GuestInteractionSimulator] = None
    scalability_framework: Optional[ScalabilityTestFramework] = None
    
class SimulationDashboard:
    """Main simulation control dashboard"""
    
    def __init__(self):
        self.scenarios: Dict[str, SimulationScenario] = {}
        self.executions: Dict[str, SimulationExecution] = {}
        self.active_execution: Optional[str] = None
        self.dashboard_state = DashboardState.IDLE
        
        # Dashboard components
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()
        self.report_generator = ReportGenerator()
        
        # Dashboard configuration
        self.auto_save_interval = timedelta(minutes=5)
        self.max_concurrent_executions = 3
        self.default_execution_timeout = timedelta(hours=4)
        
        # Background tasks
        self.monitoring_task = None
        self.auto_save_task = None
        
    async def initialize(self):
        """Initialize dashboard components"""
        self.dashboard_state = DashboardState.INITIALIZING
        
        # Create built-in scenarios
        await self._create_builtin_scenarios()
        
        # Start background tasks
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.auto_save_task = asyncio.create_task(self._auto_save_loop())
        
        self.dashboard_state = DashboardState.IDLE
        logger.info("Simulation dashboard initialized")
    
    async def create_scenario(self, scenario_data: Dict[str, Any]) -> str:
        """Create a new simulation scenario"""
        scenario_id = f"scenario_{uuid.uuid4().hex[:8]}"
        
        # Parse configuration
        virt_config = VirtualizationConfig(
            scale=VirtualizationScale(scenario_data.get("scale", "medium")),
            complexity=SimulationComplexity(scenario_data.get("complexity", "intermediate")),
            time_acceleration=scenario_data.get("time_acceleration", 1.0),
            enable_learning=scenario_data.get("enable_learning", True),
            enable_coordination=scenario_data.get("enable_coordination", True),
            enable_real_time_events=scenario_data.get("enable_real_time_events", True),
            scenario_duration=timedelta(hours=scenario_data.get("duration_hours", 1))
        )
        
        integration_config = IntegrationConfig(
            mode=scenario_data.get("integration_mode", "hybrid"),
            event_integration=scenario_data.get("event_integration", True),
            real_time_sync=scenario_data.get("real_time_sync", True)
        )
        
        scenario = SimulationScenario(
            id=scenario_id,
            name=scenario_data["name"],
            description=scenario_data["description"],
            scenario_type=ScenarioType(scenario_data.get("scenario_type", "custom")),
            virtualization_config=virt_config,
            integration_config=integration_config,
            parameters=scenario_data.get("parameters", {}),
            expected_duration=timedelta(hours=scenario_data.get("duration_hours", 1)),
            created_by=scenario_data.get("created_by", "dashboard_user"),
            tags=scenario_data.get("tags", [])
        )
        
        self.scenarios[scenario_id] = scenario
        logger.info(f"Created scenario {scenario_id}: {scenario.name}")
        
        return scenario_id
    
    async def execute_scenario(self, scenario_id: str, execution_params: Dict[str, Any] = None) -> str:
        """Execute a simulation scenario"""
        if scenario_id not in self.scenarios:
            raise ValueError(f"Scenario {scenario_id} not found")
        
        if self.active_execution:
            raise RuntimeError(f"Execution already in progress: {self.active_execution}")
        
        if len(self.executions) >= self.max_concurrent_executions:
            raise RuntimeError("Maximum concurrent executions reached")
        
        scenario = self.scenarios[scenario_id]
        execution_id = f"exec_{uuid.uuid4().hex[:8]}"
        
        execution = SimulationExecution(
            id=execution_id,
            scenario_id=scenario_id,
            state=DashboardState.INITIALIZING
        )
        
        self.executions[execution_id] = execution
        self.active_execution = execution_id
        
        # Start execution in background
        asyncio.create_task(self._execute_scenario_async(execution, scenario, execution_params or {}))
        
        logger.info(f"Started execution {execution_id} for scenario {scenario_id}")
        return execution_id
    
    async def _execute_scenario_async(self, execution: SimulationExecution, 
                                   scenario: SimulationScenario, params: Dict[str, Any]):
        """Execute scenario in background"""
        try:
            execution.state = DashboardState.RUNNING
            execution.started_at = datetime.now()
            
            # Initialize orchestrator
            execution.orchestrator = VirtualizationOrchestrator(config=scenario.integration_config)
            await execution.orchestrator.initialize(scenario.virtualization_config)
            
            # Step 1: Create virtual environment
            await self._update_execution_progress(execution, "Creating virtual environment", 1, 10)
            
            env_config = {
                "agent_count": params.get("agent_count", scenario.parameters.get("agent_count", 20)),
                "guest_count": params.get("guest_count", scenario.parameters.get("guest_count", 50)),
                "enable_coordination": scenario.virtualization_config.enable_coordination
            }
            
            virtual_env = await execution.orchestrator.create_virtual_environment(env_config)
            execution.metrics["virtual_environment"] = virtual_env
            
            # Step 2: Run scenario-specific logic
            if scenario.scenario_type == ScenarioType.BASIC_OPERATIONS:
                await self._run_basic_operations_scenario(execution, scenario, params)
            elif scenario.scenario_type == ScenarioType.PEAK_DEMAND:
                await self._run_peak_demand_scenario(execution, scenario, params)
            elif scenario.scenario_type == ScenarioType.EMERGENCY_RESPONSE:
                await self._run_emergency_response_scenario(execution, scenario, params)
            elif scenario.scenario_type == ScenarioType.STAFF_OPTIMIZATION:
                await self._run_staff_optimization_scenario(execution, scenario, params)
            elif scenario.scenario_type == ScenarioType.CUSTOMER_EXPERIENCE:
                await self._run_customer_experience_scenario(execution, scenario, params)
            elif scenario.scenario_type == ScenarioType.SCALABILITY_STRESS:
                await self._run_scalability_stress_scenario(execution, scenario, params)
            else:
                await self._run_custom_scenario(execution, scenario, params)
            
            # Step 3: Generate final report
            await self._update_execution_progress(execution, "Generating report", 9, 10)
            
            final_report = await self._generate_execution_report(execution, scenario)
            execution.metrics["final_report"] = final_report
            
            execution.state = DashboardState.IDLE
            execution.ended_at = datetime.now()
            execution.duration = execution.ended_at - execution.started_at
            execution.progress = 1.0
            
            # Clear active execution
            if self.active_execution == execution.id:
                self.active_execution = None
            
            logger.info(f"Completed execution {execution.id} successfully")
            
        except Exception as e:
            execution.state = DashboardState.ERROR
            execution.errors.append(str(e))
            execution.ended_at = datetime.now()
            
            if self.active_execution == execution.id:
                self.active_execution = None
            
            logger.error(f"Execution {execution.id} failed: {e}")
    
    async def _run_basic_operations_scenario(self, execution: SimulationExecution, 
                                          scenario: SimulationScenario, params: Dict[str, Any]):
        """Run basic hotel operations scenario"""
        orchestrator = execution.orchestrator
        duration = scenario.virtualization_config.scenario_duration
        
        # Simulate basic hotel operations for specified duration
        steps = int(duration.total_seconds() / 300)  # Steps every 5 minutes
        execution.total_steps = steps
        
        for step in range(steps):
            await self._update_execution_progress(execution, f"Operating (step {step+1}/{steps})", step+1, steps)
            
            # Generate guest interactions
            guests_to_interact = min(5, len(orchestrator.guest_simulator.active_guests))
            for i in range(guests_to_interact):
                guest_id = list(orchestrator.guest_simulator.active_guests.keys())[i]
                await orchestrator.guest_simulator.simulate_booking_journey(guest_id, timedelta(minutes=5))
            
            # Generate agent coordination tasks
            await self._generate_coordination_tasks(orchestrator.coordination_manager, 3)
            
            # Collect metrics
            await self._collect_execution_metrics(execution, step/steps)
            
            # Wait for next step
            await asyncio.sleep(1)  # Simulated time acceleration
    
    async def _run_peak_demand_scenario(self, execution: SimulationExecution, 
                                     scenario: SimulationScenario, params: Dict[str, Any]):
        """Run peak demand scenario"""
        orchestrator = execution.orchestrator
        duration = scenario.virtualization_config.scenario_duration
        execution.total_steps = 4  # Preparation, Peak, Sustain, Recovery
        
        # Step 1: Preparation phase
        await self._update_execution_progress(execution, "Preparing for peak demand", 1, 4)
        await asyncio.sleep(2)
        
        # Step 2: Peak demand phase
        await self._update_execution_progress(execution, "Peak demand phase", 2, 4)
        
        # Generate high volume of interactions
        for _ in range(20):
            guest_id = list(orchestrator.guest_simulator.active_guests.keys())[0]
            await orchestrator.guest_simulator.simulate_stay_interactions(guest_id, timedelta(minutes=15))
        
        await asyncio.sleep(3)
        
        # Step 3: Sustain peak
        await self._update_execution_progress(execution, "Sustaining peak operations", 3, 4)
        await self._generate_coordination_tasks(orchestrator.coordination_manager, 10)
        await asyncio.sleep(2)
        
        # Step 4: Recovery
        await self._update_execution_progress(execution, "Recovery phase", 4, 4)
        await asyncio.sleep(1)
    
    async def _run_emergency_response_scenario(self, execution: SimulationExecution, 
                                            scenario: SimulationScenario, params: Dict[str, Any]):
        """Run emergency response scenario"""
        orchestrator = execution.orchestrator
        execution.total_steps = 3
        
        # Step 1: Emergency triggered
        await self._update_execution_progress(execution, "Emergency triggered", 1, 3)
        
        emergency_type = params.get("emergency_type", "fire_alarm")
        await self._trigger_emergency(orchestrator.coordination_manager, emergency_type)
        
        # Step 2: Coordination response
        await self._update_execution_progress(execution, "Coordinating emergency response", 2, 3)
        await asyncio.sleep(3)
        
        # Step 3: Resolution
        await self._update_execution_progress(execution, "Emergency resolution", 3, 3)
        await asyncio.sleep(2)
    
    async def _run_staff_optimization_scenario(self, execution: SimulationExecution, 
                                           scenario: SimulationScenario, params: Dict[str, Any]):
        """Run staff optimization scenario"""
        orchestrator = execution.orchestrator
        execution.total_steps = 5
        
        optimization_steps = [
            "Analyzing current performance",
            "Identifying bottlenecks",
            "Optimizing staff allocation",
            "Testing new configuration",
            "Measuring improvements"
        ]
        
        for i, step in enumerate(optimization_steps):
            await self._update_execution_progress(execution, step, i+1, 5)
            
            if i == 0:  # Analysis
                metrics = await orchestrator.coordination_manager.get_coordination_metrics()
                execution.metrics["initial_performance"] = metrics
            elif i == 2:  # Optimization
                await self._optimize_staff_allocation(orchestrator.coordination_manager)
            elif i == 4:  # Final measurement
                metrics = await orchestrator.coordination_manager.get_coordination_metrics()
                execution.metrics["optimized_performance"] = metrics
            
            await asyncio.sleep(1)
    
    async def _run_customer_experience_scenario(self, execution: SimulationExecution, 
                                            scenario: SimulationScenario, params: Dict[str, Any]):
        """Run customer experience scenario"""
        orchestrator = execution.orchestrator
        execution.total_steps = 3
        
        # Step 1: Baseline experience
        await self._update_execution_progress(execution, "Measuring baseline experience", 1, 3)
        
        baseline_satisfaction = await self._measure_guest_satisfaction(orchestrator.guest_simulator)
        execution.metrics["baseline_satisfaction"] = baseline_satisfaction
        
        # Step 2: Experience improvements
        await self._update_execution_progress(execution, "Implementing improvements", 2, 3)
        await self._implement_experience_improvements(orchestrator)
        
        # Step 3: Measure improvements
        await self._update_execution_progress(execution, "Measuring improvements", 3, 3)
        
        improved_satisfaction = await self._measure_guest_satisfaction(orchestrator.guest_simulator)
        execution.metrics["improved_satisfaction"] = improved_satisfaction
        
        execution.metrics["satisfaction_improvement"] = improved_satisfaction - baseline_satisfaction
    
    async def _run_scalability_stress_scenario(self, execution: SimulationExecution, 
                                            scenario: SimulationScenario, params: Dict[str, Any]):
        """Run scalability stress test scenario"""
        # Initialize scalability framework
        execution.scalability_framework = ScalabilityTestFramework(scenario.virtualization_config)
        await execution.scalability_framework.initialize()
        
        # Run scalability tests
        test_configs = [
            LoadTestConfig(
                test_type=TestType.CONCURRENT_USERS,
                duration=timedelta(minutes=2),
                target_load=params.get("concurrent_users", 100)
            ),
            LoadTestConfig(
                test_type=TestType.AGENT_COORDINATION,
                duration=timedelta(minutes=2),
                target_load=params.get("coordination_tasks", 50)
            )
        ]
        
        execution.total_steps = len(test_configs)
        test_results = []
        
        for i, test_config in enumerate(test_configs):
            await self._update_execution_progress(execution, f"Running {test_config.test_type.value}", i+1, len(test_configs))
            
            result = await execution.scalability_framework.run_scalability_test(test_config)
            test_results.append(result)
            
            # Store key metrics
            execution.metrics[f"scalability_{test_config.test_type.value}"] = {
                "success": result.success,
                "performance_score": result.summary.get("overall_performance_score", 0)
            }
            
            await asyncio.sleep(1)
        
        execution.metrics["scalability_report"] = await execution.scalability_framework.generate_comprehensive_report()
    
    async def _run_custom_scenario(self, execution: SimulationExecution, 
                                 scenario: SimulationScenario, params: Dict[str, Any]):
        """Run custom scenario with user-defined logic"""
        # Extract custom steps from scenario parameters
        custom_steps = scenario.parameters.get("custom_steps", [
            "Initialize custom environment",
            "Run custom logic",
            "Collect custom metrics"
        ])
        
        execution.total_steps = len(custom_steps)
        
        for i, step in enumerate(custom_steps):
            await self._update_execution_progress(execution, step, i+1, len(custom_steps))
            
            # Execute custom logic based on step type
            if "initialize" in step.lower():
                await self._custom_initialization(execution, params)
            elif "logic" in step.lower():
                await self._custom_logic(execution, params)
            elif "metrics" in step.lower():
                await self._custom_metrics(execution, params)
            
            await asyncio.sleep(1)
    
    async def _generate_coordination_tasks(self, manager: CoordinationManager, count: int):
        """Generate coordination tasks for testing"""
        task_types = ["guest_request", "maintenance", "housekeeping", "service"]
        departments = ["front_office", "housekeeping", "food_beverage", "maintenance"]
        
        for i in range(count):
            task = await manager.create_coordination_task({
                "id": f"auto_task_{int(time.time())}_{i}",
                "type": random.choice(task_types),
                "priority": random.randint(1, 4),
                "department": random.choice(departments),
                "duration_minutes": random.randint(15, 60)
            })
            
            await manager.assign_task(task.id)
            
            # Simulate task completion
            await asyncio.sleep(random.uniform(0.5, 2.0))
            await manager.complete_task(task.id)
    
    async def _trigger_emergency(self, manager: CoordinationManager, emergency_type: str):
        """Trigger emergency scenario"""
        await manager.coordinate_agents(emergency_type, 
                                     list(manager.agents.keys())[:5],
                                     {"emergency_type": emergency_type, "severity": "high"})
    
    async def _optimize_staff_allocation(self, manager: CoordinationManager):
        """Simulate staff allocation optimization"""
        # This would implement optimization logic
        metrics = await manager.get_coordination_metrics()
        # Optimization would go here
        pass
    
    async def _measure_guest_satisfaction(self, simulator: GuestInteractionSimulator) -> float:
        """Measure average guest satisfaction"""
        if not simulator.active_guests:
            return 0.0
        
        total_satisfaction = sum(guest.satisfaction_level for guest in simulator.active_guests.values())
        return total_satisfaction / len(simulator.active_guests)
    
    async def _implement_experience_improvements(self, orchestrator: VirtualizationOrchestrator):
        """Implement guest experience improvements"""
        # This would implement experience improvement logic
        await asyncio.sleep(1)
    
    async def _custom_initialization(self, execution: SimulationExecution, params: Dict[str, Any]):
        """Custom initialization logic"""
        # User-defined initialization
        pass
    
    async def _custom_logic(self, execution: SimulationExecution, params: Dict[str, Any]):
        """Custom logic execution"""
        # User-defined logic
        pass
    
    async def _custom_metrics(self, execution: SimulationExecution, params: Dict[str, Any]):
        """Custom metrics collection"""
        # User-defined metrics
        pass
    
    async def _update_execution_progress(self, execution: SimulationExecution, 
                                      current_step: str, completed: int, total: int):
        """Update execution progress"""
        execution.current_step = current_step
        execution.completed_steps = completed
        execution.total_steps = total
        execution.progress = completed / total if total > 0 else 0.0
        
        # Broadcast progress update
        await self.metrics_collector.record_progress_update(execution.id, current_step, execution.progress)
    
    async def _collect_execution_metrics(self, execution: SimulationExecution, progress: float):
        """Collect metrics during execution"""
        if execution.orchestrator:
            # Get coordination metrics
            coord_metrics = await execution.orchestrator.coordination_manager.get_coordination_metrics()
            execution.metrics["coordination_metrics"] = coord_metrics
            
            # Get guest interaction metrics
            guest_analytics = await execution.orchestrator.guest_simulator.get_interaction_analytics()
            execution.metrics["guest_analytics"] = guest_analytics
    
    async def _generate_execution_report(self, execution: SimulationExecution, 
                                       scenario: SimulationScenario) -> Dict[str, Any]:
        """Generate comprehensive execution report"""
        report = {
            "execution_id": execution.id,
            "scenario_id": execution.scenario_id,
            "scenario_name": scenario.name,
            "scenario_type": scenario.scenario_type.value,
            "execution_state": execution.state.value,
            "started_at": execution.started_at.isoformat() if execution.started_at else None,
            "ended_at": execution.ended_at.isoformat() if execution.ended_at else None,
            "duration_seconds": execution.duration.total_seconds() if execution.duration else None,
            "progress": execution.progress,
            "errors": execution.errors,
            "warnings": execution.warnings,
            "metrics": execution.metrics
        }
        
        return report
    
    async def _create_builtin_scenarios(self):
        """Create built-in simulation scenarios"""
        builtin_scenarios = [
            {
                "name": "Basic Hotel Operations",
                "description": "Simulate normal hotel operations with guests and staff",
                "scenario_type": "basic_operations",
                "scale": "medium",
                "complexity": "intermediate",
                "duration_hours": 2,
                "parameters": {"agent_count": 15, "guest_count": 40}
            },
            {
                "name": "Peak Demand Simulation",
                "description": "Simulate peak check-in and service demand periods",
                "scenario_type": "peak_demand",
                "scale": "large",
                "complexity": "advanced",
                "duration_hours": 1,
                "parameters": {"agent_count": 25, "guest_count": 80}
            },
            {
                "name": "Emergency Response Test",
                "description": "Test emergency coordination and response procedures",
                "scenario_type": "emergency_response",
                "scale": "medium",
                "complexity": "advanced",
                "duration_hours": 0.5,
                "parameters": {"emergency_type": "fire_alarm"}
            },
            {
                "name": "Scalability Stress Test",
                "description": "Comprehensive scalability and performance testing",
                "scenario_type": "scalability_stress",
                "scale": "massive",
                "complexity": "realistic",
                "duration_hours": 3,
                "parameters": {"concurrent_users": 200, "coordination_tasks": 100}
            }
        ]
        
        for scenario_data in builtin_scenarios:
            scenario_id = await self.create_scenario(scenario_data)
            logger.info(f"Created built-in scenario: {scenario_id}")
    
    async def _monitoring_loop(self):
        """Background monitoring loop"""
        while True:
            try:
                # Monitor active executions
                for execution_id, execution in self.executions.items():
                    if execution.state == DashboardState.RUNNING:
                        # Check for timeout
                        if execution.started_at:
                            elapsed = datetime.now() - execution.started_at
                            if elapsed > self.default_execution_timeout:
                                execution.state = DashboardState.ERROR
                                execution.errors.append("Execution timeout")
                                logger.warning(f"Execution {execution_id} timed out")
                
                # Update dashboard metrics
                await self.metrics_collector.update_dashboard_metrics(self)
                
                await asyncio.sleep(10)  # Check every 10 seconds
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(5)
    
    async def _auto_save_loop(self):
        """Background auto-save loop"""
        while True:
            try:
                await self.save_dashboard_state()
                await asyncio.sleep(self.auto_save_interval.total_seconds())
            except Exception as e:
                logger.error(f"Error in auto-save loop: {e}")
                await asyncio.sleep(30)
    
    async def get_dashboard_overview(self) -> Dict[str, Any]:
        """Get comprehensive dashboard overview"""
        return {
            "dashboard_state": self.dashboard_state.value,
            "total_scenarios": len(self.scenarios),
            "total_executions": len(self.executions),
            "active_execution": self.active_execution,
            "recent_executions": [
                {
                    "id": exec_id,
                    "scenario_id": exec.scenario_id,
                    "state": exec.state.value,
                    "progress": exec.progress,
                    "started_at": exec.started_at.isoformat() if exec.started_at else None
                }
                for exec_id, exec in list(self.executions.items())[-10:]
            ],
            "metrics": await self.metrics_collector.get_dashboard_metrics(),
            "alerts": await self.alert_manager.get_active_alerts()
        }
    
    async def get_execution_details(self, execution_id: str) -> Dict[str, Any]:
        """Get detailed execution information"""
        if execution_id not in self.executions:
            raise ValueError(f"Execution {execution_id} not found")
        
        execution = self.executions[execution_id]
        
        return {
            "execution": asdict(execution),
            "scenario": asdict(self.scenarios[execution.scenario_id]) if execution.scenario_id in self.scenarios else None,
            "real_time_metrics": await self.metrics_collector.get_execution_metrics(execution_id),
            "logs": await self._get_execution_logs(execution_id)
        }
    
    async def _get_execution_logs(self, execution_id: str) -> List[str]:
        """Get execution logs"""
        # This would integrate with actual logging system
        return [f"Log entry for execution {execution_id} at {datetime.now().isoformat()}"]
    
    async def save_dashboard_state(self):
        """Save dashboard state to persistent storage"""
        state = {
            "scenarios": {sid: asdict(scenario) for sid, scenario in self.scenarios.items()},
            "executions": {eid: asdict(execution) for eid, execution in self.executions.items()},
            "dashboard_state": self.dashboard_state.value,
            "active_execution": self.active_execution,
            "saved_at": datetime.now().isoformat()
        }
        
        # Save to file or database
        filename = f"dashboard_state_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(state, f, indent=2, default=str)
        
        logger.info(f"Dashboard state saved to {filename}")

class MetricsCollector:
    """Collect and manage dashboard metrics"""
    
    def __init__(self):
        self.metrics_history = defaultdict(deque)
        self.progress_updates = {}
        
    async def record_progress_update(self, execution_id: str, step: str, progress: float):
        """Record progress update"""
        self.progress_updates[execution_id] = {
            "step": step,
            "progress": progress,
            "timestamp": datetime.now().isoformat()
        }
        
        self.metrics_history["progress_updates"].append({
            "execution_id": execution_id,
            "step": step,
            "progress": progress,
            "timestamp": datetime.now()
        })
    
    async def update_dashboard_metrics(self, dashboard: 'SimulationDashboard'):
        """Update overall dashboard metrics"""
        current_metrics = {
            "timestamp": datetime.now(),
            "total_scenarios": len(dashboard.scenarios),
            "total_executions": len(dashboard.executions),
            "active_executions": len([e for e in dashboard.executions.values() if e.state == DashboardState.RUNNING]),
            "failed_executions": len([e for e in dashboard.executions.values() if e.state == DashboardState.ERROR])
        }
        
        self.metrics_history["dashboard_metrics"].append(current_metrics)
    
    async def get_dashboard_metrics(self) -> Dict[str, Any]:
        """Get current dashboard metrics"""
        return {
            "recent_metrics": list(self.metrics_history["dashboard_metrics"])[-10:],
            "progress_updates": dict(list(self.progress_updates.items())[-5:])
        }
    
    async def get_execution_metrics(self, execution_id: str) -> Dict[str, Any]:
        """Get metrics for specific execution"""
        execution_updates = [
            update for update in self.metrics_history["progress_updates"]
            if update["execution_id"] == execution_id
        ]
        
        return {
            "progress_timeline": execution_updates,
            "current_progress": self.progress_updates.get(execution_id, {})
        }

class AlertManager:
    """Manage dashboard alerts and notifications"""
    
    def __init__(self):
        self.active_alerts = []
        self.alert_history = deque(maxlen=1000)
    
    async def create_alert(self, alert_type: str, message: str, severity: str = "medium"):
        """Create a new alert"""
        alert = {
            "id": f"alert_{int(time.time())}",
            "type": alert_type,
            "message": message,
            "severity": severity,
            "created_at": datetime.now().isoformat(),
            "resolved": False
        }
        
        self.active_alerts.append(alert)
        self.alert_history.append(alert)
        
        # Log alert
        if severity == "high":
            logger.error(f"High severity alert: {message}")
        elif severity == "medium":
            logger.warning(f"Medium severity alert: {message}")
        else:
            logger.info(f"Low severity alert: {message}")
    
    async def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get active alerts"""
        return self.active_alerts
    
    async def resolve_alert(self, alert_id: str):
        """Resolve an alert"""
        for alert in self.active_alerts:
            if alert["id"] == alert_id:
                alert["resolved"] = True
                self.active_alerts.remove(alert)
                break

class ReportGenerator:
    """Generate various reports from dashboard data"""
    
    async def generate_scenario_summary(self, scenarios: Dict[str, SimulationScenario]) -> Dict[str, Any]:
        """Generate scenario summary report"""
        by_type = defaultdict(list)
        for scenario in scenarios.values():
            by_type[scenario.scenario_type.value].append(scenario)
        
        return {
            "total_scenarios": len(scenarios),
            "by_type": {
                scenario_type: len(scenario_list)
                for scenario_type, scenario_list in by_type.items()
            },
            "recent_scenarios": [
                {
                    "id": scenario.id,
                    "name": scenario.name,
                    "type": scenario.scenario_type.value,
                    "created_at": scenario.created_at.isoformat()
                }
                for scenario in sorted(scenarios.values(), key=lambda s: s.created_at, reverse=True)[:10]
            ]
        }
    
    async def generate_execution_summary(self, executions: Dict[str, SimulationExecution]) -> Dict[str, Any]:
        """Generate execution summary report"""
        by_state = defaultdict(list)
        for execution in executions.values():
            by_state[execution.state.value].append(execution)
        
        completed_executions = [e for e in executions.values() if e.state in [DashboardState.IDLE]]
        
        avg_duration = 0
        if completed_executions:
            avg_duration = sum(e.duration.total_seconds() for e in completed_executions if e.duration) / len(completed_executions)
        
        return {
            "total_executions": len(executions),
            "by_state": {
                state: len(exec_list)
                for state, exec_list in by_state.items()
            },
            "average_duration_seconds": avg_duration,
            "recent_executions": [
                {
                    "id": execution.id,
                    "scenario_id": execution.scenario_id,
                    "state": execution.state.value,
                    "progress": execution.progress,
                    "started_at": execution.started_at.isoformat() if execution.started_at else None
                }
                for execution in sorted(executions.values(), key=lambda e: e.started_at or datetime.min, reverse=True)[:10]
            ]
        }

if __name__ == "__main__":
    # Example usage
    async def test_dashboard():
        dashboard = SimulationDashboard()
        await dashboard.initialize()
        
        # Create a custom scenario
        scenario_id = await dashboard.create_scenario({
            "name": "Test Scenario",
            "description": "A test scenario for demonstration",
            "scenario_type": "custom",
            "scale": "small",
            "complexity": "intermediate",
            "duration_hours": 0.5
        })
        
        # Execute the scenario
        execution_id = await dashboard.execute_scenario(scenario_id)
        
        # Wait a bit and check status
        await asyncio.sleep(5)
        
        overview = await dashboard.get_dashboard_overview()
        print(f"Dashboard overview: {overview}")
        
        details = await dashboard.get_execution_details(execution_id)
        print(f"Execution details: {details}")
    
    asyncio.run(test_dashboard())