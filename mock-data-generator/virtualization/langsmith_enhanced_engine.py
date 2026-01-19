"""
Main Virtualization Module Entry Point with LangSmith Integration
Virtualization system orchestrator that ties together all components
"""

import asyncio
import logging
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from .virtual_data_architecture import VirtualizationConfig, VirtualizationScale, SimulationComplexity
from .multi_agent_coordination import CoordinationManager
from .guest_interaction_system import GuestInteractionSimulator
from .scalability_testing import ScalabilityTestFramework
from .integration_layer import VirtualizationOrchestrator, IntegrationConfig
from .simulation_dashboard import SimulationDashboard
from .metrics_analysis import MetricsCollector, MetricsAnalyzer, MetricsReporter
from .time_acceleration import VirtualClock, SimulationReplayEngine, TimeAnalysisTools

logger = logging.getLogger(__name__)

class HotelAIVirtualizationEngineWithLangSmith:
    """Enhanced virtualization engine with LangSmith integration"""
    
    def __init__(self, neo4j_manager=None, event_bus=None, websocket_manager=None):
        # Core components
        self.virtual_clock = VirtualClock()
        self.coordination_manager = None
        self.guest_simulator = None
        self.scalability_framework = None
        self.dashboard = None
        self.metrics_collector = None
        self.metrics_analyzer = None
        self.metrics_reporter = None
        self.replay_engine = None
        self.analysis_tools = None
        
        # Integration layer
        self.orchestrator = None
        
        # LangSmith integration
        self.langsmith_integration = None
        self.experiment_manager = None
        
        # State
        self.is_initialized = False
        self.is_running = False
        self.current_scenario = None
        
        # External dependencies
        self.neo4j_manager = neo4j_manager
        self.event_bus = event_bus
        self.websocket_manager = websocket_manager
    
    async def initialize(self, config: Optional[VirtualizationConfig] = None, 
                       integration_config: Optional[IntegrationConfig] = None):
        """Initialize the complete virtualization system with LangSmith"""
        if self.is_initialized:
            logger.warning("Virtualization engine already initialized")
            return
        
        logger.info("Initializing Hotel AI Virtualization Engine with LangSmith...")
        
        # Use default configs if not provided
        if config is None:
            config = VirtualizationConfig()
        if integration_config is None:
            integration_config = IntegrationConfig()
        
        # Initialize LangSmith integration first
        await self._setup_langsmith_integration()
        
        # Initialize core components
        self.coordination_manager = CoordinationManager(config)
        self.guest_simulator = GuestInteractionSimulator(config)
        self.scalability_framework = ScalabilityTestFramework(config)
        self.dashboard = SimulationDashboard()
        self.metrics_collector = MetricsCollector()
        self.metrics_analyzer = MetricsAnalyzer(self.metrics_collector)
        self.metrics_reporter = MetricsReporter(self.metrics_collector, self.metrics_analyzer)
        self.replay_engine = SimulationReplayEngine(self.virtual_clock)
        self.analysis_tools = TimeAnalysisTools(self.virtual_clock)
        
        # Initialize experiment manager
        from .experiment_manager import ExperimentManager
        self.experiment_manager = ExperimentManager()
        
        # Initialize integration layer
        self.orchestrator = VirtualizationOrchestrator(
            neo4j_manager=self.neo4j_manager,
            event_bus=self.event_bus,
            websocket_manager=self.websocket_manager,
            config=integration_config
        )
        
        await self.orchestrator.initialize(config)
        
        # Initialize dashboard
        await self.dashboard.initialize()
        
        # Start metrics collection
        await self.metrics_collector.start_collection()
        
        # Setup event connections
        await self._setup_event_connections()
        
        self.is_initialized = True
        logger.info("Hotel AI Virtualization Engine with LangSmith initialized successfully")
    
    async def _setup_langsmith_integration(self):
        """Setup LangSmith integration"""
        try:
            from .langsmith_integration import initialize_langsmith_integration
            self.langsmith_integration = await initialize_langsmith_integration()
            if self.langsmith_integration:
                logger.info("LangSmith integration initialized successfully")
            else:
                logger.warning("LangSmith integration initialization failed, continuing without tracing")
        except Exception as e:
            logger.error(f"Failed to setup LangSmith integration: {e}")
            self.langsmith_integration = None
    
    async def _setup_event_connections(self):
        """Setup event connections between components"""
        # Connect virtual clock events to metrics
        async def record_time_metrics(timestamp: datetime):
            if self.metrics_collector:
                await self.metrics_collector.record_metric(
                    "virtual_time_timestamp", 
                    timestamp.timestamp(),
                    {"source": "virtual_clock"}
                )
            
            # Also record to LangSmith if available
            if self.langsmith_integration:
                await self.langsmith_integration.record_metric(
                    "virtual_time_timestamp",
                    timestamp.timestamp(),
                    {"source": "virtual_clock"}
                )
        
        if hasattr(self.virtual_clock, 'sync_callbacks'):
            self.virtual_clock.sync_callbacks.append(record_time_metrics)
    
    async def start_virtual_environment(self, environment_config: Optional[Dict[str, Any]] = None) -> str:
        """Start a complete virtual environment with LangSmith tracing"""
        if not self.is_initialized:
            raise RuntimeError("Virtualization engine not initialized")
        
        if self.is_running:
            raise RuntimeError("Virtual environment already running")
        
        logger.info("Starting virtual environment with LangSmith tracing...")
        
        # Create environment config with default
        env_config = environment_config or {
            "agent_count": 10,
            "guest_count": 25,
            "enable_coordination": True
        }
        
        # Start with LangSmith tracing
        if self.langsmith_integration:
            async with self.langsmith_integration.create_virtualization_trace(
                "environment_startup",
                {
                    "environment_config": env_config,
                    "time_acceleration": env_config.get("time_acceleration", 1.0)
                }
            ) as trace:
                return await self._start_environment_with_trace(env_config, trace)
        else:
            return await self._start_environment_with_trace(env_config, None)
    
    async def _start_environment_with_trace(self, env_config: Dict[str, Any], trace) -> str:
        """Start environment with optional trace"""
        # Start virtual clock
        await self.virtual_clock.start(
            acceleration_factor=env_config.get("time_acceleration", 1.0)
        )
        
        # Create virtual environment through orchestrator
        environment_result = await self.orchestrator.create_virtual_environment(env_config)
        
        self.is_running = True
        self.current_scenario = environment_result.get("environment_id")
        
        # Record metrics to LangSmith
        if self.langsmith_integration:
            await self.langsmith_integration.record_metric(
                "environment_agent_count",
                env_config.get("agent_count", 10),
                {"operation": "environment_startup"}
            )
            await self.langsmith_integration.record_metric(
                "environment_guest_count",
                env_config.get("guest_count", 25),
                {"operation": "environment_startup"}
            )
        
        # Add trace outputs
        if trace:
            trace.add_outputs({
                "environment_id": self.current_scenario,
                "agent_count": env_config.get("agent_count", 10),
                "guest_count": env_config.get("guest_count", 25),
                "coordination_enabled": env_config.get("enable_coordination", True)
            })
        
        logger.info(f"Virtual environment started: {environment_result['environment_id']}")
        return self.current_scenario
    
    async def run_scalability_test(self, test_config: Dict[str, Any]) -> Dict[str, Any]:
        """Run scalability test suite with LangSmith tracing"""
        if not self.is_initialized:
            raise RuntimeError("Virtualization engine not initialized")
        
        logger.info("Starting scalability test suite with LangSmith tracing...")
        
        # Initialize scalability framework
        if self.scalability_framework:
            await self.scalability_framework.initialize()
        else:
            raise RuntimeError("Scalability framework not initialized")
        
        # Define test scenarios based on config
        test_scenarios = self._get_test_scenarios(test_config)
        results = []
        
        # Run with LangSmith tracing
        if self.langsmith_integration:
            async with self.langsmith_integration.create_virtualization_trace(
                "scalability_testing",
                {
                    "test_config": test_config,
                    "scenarios_count": len(test_scenarios)
                }
            ) as trace:
                return await self._run_scalability_tests_with_trace(test_scenarios, trace)
        else:
            return await self._run_scalability_tests_with_trace(test_scenarios, None)
    
    async def _run_scalability_tests_with_trace(self, test_scenarios: List[Dict], trace) -> Dict[str, Any]:
        """Run scalability tests with optional trace"""
        results = []
        
        for scenario in test_scenarios:
            logger.info(f"Running test scenario: {scenario['name']}")
            
            result = await self.scalability_framework.run_scalability_test(scenario['config'])
            results.append({
                "scenario": scenario["name"],
                "result": result
            })
            
            # Record metrics to LangSmith
            if self.langsmith_integration and result:
                await self.langsmith_integration.record_metric(
                    f"scalability_test_{scenario['name']}",
                    result.get("performance_score", 0.0),
                    {"scenario": scenario["name"], "type": "scalability"}
                )
            
            # Brief pause between tests
            await asyncio.sleep(2)
        
        # Generate comprehensive report
        report = await self.scalability_framework.generate_comprehensive_report()
        
        test_results = {
            "test_results": results,
            "comprehensive_report": report
        }
        
        # Add trace outputs
        if trace:
            trace.add_outputs(test_results)
        
        return test_results
    
    def _get_test_scenarios(self, test_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get test scenarios based on configuration"""
        from .scalability_testing import LoadTestConfig, TestType, LoadPattern
        
        scenarios = [
            {
                "name": "Concurrent Users Test",
                "config": LoadTestConfig(
                    test_type=TestType.CONCURRENT_USERS,
                    duration=timedelta(minutes=5),
                    target_load=test_config.get("concurrent_users", 50),
                    ramp_up_time=timedelta(minutes=1),
                    load_pattern=LoadPattern.GRADUAL_RAMP
                )
            },
            {
                "name": "Agent Coordination Test",
                "config": LoadTestConfig(
                    test_type=TestType.AGENT_COORDINATION,
                    duration=timedelta(minutes=3),
                    target_load=test_config.get("coordination_tasks", 25),
                    load_pattern=LoadPattern.CONSTANT
                )
            },
            {
                "name": "Peak Demand Test",
                "config": LoadTestConfig(
                    test_type=TestType.PEAK_DEMAND,
                    duration=timedelta(minutes=10),
                    target_load=test_config.get("peak_load", 100),
                    load_pattern=LoadPattern.SPIKE
                )
            }
        ]
        
        # Filter scenarios based on test_config
        enabled_tests = test_config.get("enabled_tests", ["concurrent_users", "agent_coordination", "peak_demand"])
        
        filtered_scenarios = []
        for scenario in scenarios:
            scenario_name = scenario["config"].test_type.value
            if any(enabled_test in scenario_name for enabled_test in enabled_tests):
                filtered_scenarios.append(scenario)
        
        return filtered_scenarios
    
    async def simulate_booking_journeys(self, guest_count: int = 20, 
                                      time_window: Optional[timedelta] = None) -> Dict[str, Any]:
        """Simulate complete booking journeys with LangSmith tracing"""
        if not self.is_initialized:
            raise RuntimeError("Virtualization engine not initialized")
        
        time_window = time_window or timedelta(days=7)
        
        logger.info(f"Simulating {guest_count} booking journeys over {time_window} with LangSmith tracing...")
        
        # Run with LangSmith tracing
        if self.langsmith_integration:
            async with self.langsmith_integration.create_virtualization_trace(
                "booking_journey_simulation",
                {
                    "guest_count": guest_count,
                    "time_window_days": time_window.days
                }
            ) as trace:
                return await self._simulate_booking_journeys_with_trace(guest_count, time_window, trace)
        else:
            return await self._simulate_booking_journeys_with_trace(guest_count, time_window, None)
    
    async def _simulate_booking_journeys_with_trace(self, guest_count: int, 
                                                   time_window: timedelta, trace) -> Dict[str, Any]:
        """Simulate booking journeys with optional trace"""
        journeys = []
        
        # Create virtual guests
        for i in range(guest_count):
            guest_id = f"journey_guest_{i}"
            guest = await self._create_virtual_guest(guest_id, i)
            await self.guest_simulator.register_guest(guest)
            
            # Simulate booking journey
            journey = await self.guest_simulator.simulate_booking_journey(guest_id, time_window)
            journeys.append(journey)
        
        # Generate analytics
        analytics = await self.guest_simulator.get_interaction_analytics()
        
        # Record metrics to LangSmith
        if self.langsmith_integration:
            await self.langsmith_integration.record_metric(
                "booking_journeys_count",
                len(journeys),
                {"operation": "booking_journey_simulation"}
            )
            
            if analytics:
                await self.langsmith_integration.record_metric(
                    "average_satisfaction",
                    analytics.get("average_satisfaction", 0.0),
                    {"operation": "booking_journey_simulation"}
                )
        
        result = {
            "journeys_simulated": len(journeys),
            "time_window_days": time_window.days,
            "analytics": analytics,
            "journey_summary": self._summarize_journeys(journeys)
        }
        
        # Add trace outputs
        if trace:
            trace.add_outputs(result)
        
        return result
    
    async def simulate_emergency_scenario(self, emergency_type: str = "fire_alarm",
                                    agent_count: int = 15) -> Dict[str, Any]:
        """Simulate emergency response scenario with LangSmith tracing"""
        if not self.is_initialized:
            raise RuntimeError("Virtualization engine not initialized")
        
        logger.info(f"Simulating {emergency_type} emergency scenario with {agent_count} agents and LangSmith tracing...")
        
        # Run with LangSmith tracing
        if self.langsmith_integration:
            async with self.langsmith_integration.create_virtualization_trace(
                "emergency_scenario_simulation",
                {
                    "emergency_type": emergency_type,
                    "agent_count": agent_count
                }
            ) as trace:
                return await self._simulate_emergency_scenario_with_trace(emergency_type, agent_count, trace)
        else:
            return await self._simulate_emergency_scenario_with_trace(emergency_type, agent_count, None)
    
    async def _simulate_emergency_scenario_with_trace(self, emergency_type: str, 
                                                    agent_count: int, trace) -> Dict[str, Any]:
        """Simulate emergency scenario with optional trace"""
        # Create agents for emergency response
        agents = []
        for i in range(agent_count):
            agent = await self._create_virtual_agent(f"emergency_agent_{i}", i)
            await self.coordination_manager.register_agent(agent)
            agents.append(agent)
        
        # Trigger emergency coordination
        coordination_result = await self.coordination_manager.coordinate_agents(
            emergency_type, [a.id for a in agents], {"severity": "high", "type": emergency_type}
        )
        
        # Generate emergency tasks
        emergency_tasks = []
        for i in range(10):  # 10 emergency tasks
            task = await self.coordination_manager.create_coordination_task({
                "id": f"emergency_task_{i}",
                "type": "emergency_response",
                "priority": 5,  # Highest priority
                "department": "all",
                "required_skills": ["emergency_response"],
                "duration_minutes": random.randint(5, 30)
            })
            
            await self.coordination_manager.assign_task(task.id)
            emergency_tasks.append(task)
        
        # Simulate task completion
        for task in emergency_tasks:
            await asyncio.sleep(random.uniform(1, 3))  # Simulate work time
            await self.coordination_manager.complete_task(task.id)
        
        # Get coordination metrics
        metrics = await self.coordination_manager.get_coordination_metrics()
        
        # Record metrics to LangSmith
        if self.langsmith_integration:
            await self.langsmith_integration.record_metric(
                "emergency_tasks_completed",
                len(emergency_tasks),
                {"operation": "emergency_simulation", "type": emergency_type}
            )
            
            if metrics:
                await self.langsmith_integration.record_metric(
                    "emergency_response_time",
                    metrics.get("task_metrics", {}).get("average_completion_time", 0.0),
                    {"operation": "emergency_simulation"}
                )
        
        result = {
            "emergency_type": emergency_type,
            "agents_participating": len(agents),
            "tasks_created": len(emergency_tasks),
            "coordination_result": coordination_result,
            "coordination_metrics": metrics,
            "average_response_time": metrics.get("task_metrics", {}).get("average_completion_time", 0)
        }
        
        # Add trace outputs
        if trace:
            trace.add_outputs(result)
        
        return result
    
    async def _create_virtual_agent(self, agent_id: str, index: int):
        """Create a virtual agent for testing"""
        from .virtual_data_architecture import VirtualAgent, AgentDepartment
        
        departments = list(AgentDepartment)
        
        return VirtualAgent(
            id=agent_id,
            name=f"Virtual Agent {index}",
            department=departments[index % len(departments)],
            skill_level=0.7 + (index % 3) * 0.1,
            efficiency=0.8 + (index % 2) * 0.1,
            coordination_score=0.75 + (index % 4) * 0.05
        )
    
    async def _create_virtual_guest(self, guest_id: str, index: int):
        """Create a virtual guest for testing"""
        from .virtual_data_architecture import VirtualGuest, GuestProfileType
        
        profiles = list(GuestProfileType)
        
        return VirtualGuest(
            id=guest_id,
            name=f"Virtual Guest {index}",
            profile_type=profiles[index % len(profiles)],
            satisfaction_level=0.7 + (index % 5) * 0.05,
            loyalty_level=["bronze", "silver", "gold", "platinum"][index % 4],
            spending_level=0.8 + (index % 3) * 0.2,
            communication_preference=["digital", "personal", "mixed"][index % 3]
        )
    
    def _summarize_journeys(self, journeys: List[Any]) -> Dict[str, Any]:
        """Summarize booking journeys"""
        if not journeys:
            return {"error": "No journeys to summarize"}
        
        total_satisfaction = sum(journey.satisfaction_score for journey in journeys)
        total_value = sum(journey.total_value for journey in journeys)
        
        return {
            "total_journeys": len(journeys),
            "average_satisfaction": total_satisfaction / len(journeys),
            "average_value": total_value / len(journeys),
            "total_value": total_value,
            "satisfaction_distribution": {
                "excellent": len([j for j in journeys if j.satisfaction_score > 0.9]),
                "good": len([j for j in journeys if 0.7 < j.satisfaction_score <= 0.9]),
                "average": len([j for j in journeys if 0.5 < j.satisfaction_score <= 0.7]),
                "poor": len([j for j in journeys if j.satisfaction_score <= 0.5])
            }
        }
    
    async def generate_comprehensive_report(self) -> Dict[str, Any]:
        """Generate comprehensive virtualization report with LangSmith integration"""
        if not self.is_initialized:
            raise RuntimeError("Virtualization engine not initialized")
        
        logger.info("Generating comprehensive virtualization report with LangSmith...")
        
        # Collect metrics from all components
        dashboard_overview = await self.dashboard.get_dashboard_overview()
        
        # Performance score
        performance_score = await self.metrics_analyzer.generate_performance_score()
        
        # Capacity recommendations
        recommendations = await self.metrics_analyzer.generate_capacity_recommendations()
        
        # Real-time dashboard data
        realtime_dashboard = await self.metrics_reporter.generate_real_time_dashboard()
        
        # System status
        system_status = await self.orchestrator.get_integration_status()
        
        # LangSmith analytics if available
        langsmith_analytics = {}
        if self.langsmith_integration:
            langsmith_analytics = await self.langsmith_integration.get_trace_analytics()
        
        report = {
            "report_timestamp": datetime.now().isoformat(),
            "virtualization_status": {
                "initialized": self.is_initialized,
                "running": self.is_running,
                "current_scenario": self.current_scenario,
                "langsmith_enabled": self.langsmith_integration is not None
            },
            "dashboard_overview": dashboard_overview,
            "performance_score": performance_score,
            "capacity_recommendations": recommendations,
            "realtime_dashboard": realtime_dashboard,
            "system_status": system_status,
            "langsmith_analytics": langsmith_analytics,
            "component_status": {
                "virtual_clock": {
                    "current_time": self.virtual_clock.get_current_time().isoformat(),
                    "time_mode": self.virtual_clock.time_mode.value,
                    "acceleration_factor": self.virtual_clock.acceleration_factor
                },
                "coordination_manager": {
                    "agents_count": len(self.coordination_manager.agents),
                    "active_tasks": len([t for t in self.coordination_manager.tasks.values() if t.status == "in_progress"])
                },
                "guest_simulator": {
                    "active_guests": len(self.guest_simulator.active_guests),
                    "total_interactions": len(self.guest_simulator.interaction_history)
                }
            }
        }
        
        # Record metrics to LangSmith
        if self.langsmith_integration:
            await self.langsmith_integration.record_metric(
                "comprehensive_report_performance_score",
                performance_score.get("overall_score", 0.0),
                {"operation": "report_generation"}
            )
        
        return report
    
    async def shutdown(self):
        """Shutdown the virtualization engine"""
        if not self.is_initialized:
            return
        
        logger.info("Shutting down Hotel AI Virtualization Engine with LangSmith...")
        
        # Stop virtual clock
        await self.virtual_clock.stop()
        
        # Stop metrics collection
        if self.metrics_collector:
            await self.metrics_collector.stop_collection()
        
        # Stop replay if active
        if self.replay_engine and self.replay_engine.is_replaying:
            await self.replay_engine.stop_replay()
        
        # Save dashboard state
        if self.dashboard:
            await self.dashboard.save_dashboard_state()
        
        # Flush LangSmith metrics
        if self.langsmith_integration:
            await self.langsmith_integration.flush_metrics()
            await self.langsmith_integration.shutdown()
        
        self.is_running = False
        self.is_initialized = False
        
        logger.info("Hotel AI Virtualization Engine with LangSmith shutdown complete")


# Global instance for easy access
_enhanced_virtualization_engine = None

def get_enhanced_virtualization_engine() -> HotelAIVirtualizationEngineWithLangSmith:
    """Get the global enhanced virtualization engine instance"""
    global _enhanced_virtualization_engine
    if _enhanced_virtualization_engine is None:
        _enhanced_virtualization_engine = HotelAIVirtualizationEngineWithLangSmith()
    return _enhanced_virtualization_engine

async def create_enhanced_virtual_environment(environment_config: Optional[Dict[str, Any]] = None) -> str:
    """Create a virtual environment with LangSmith (convenience function)"""
    engine = get_enhanced_virtualization_engine()
    if not engine.is_initialized:
        await engine.initialize()
    return await engine.start_virtual_environment(environment_config)

async def run_enhanced_scalability_tests(test_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Run scalability tests with LangSmith (convenience function)"""
    engine = get_enhanced_virtualization_engine()
    if not engine.is_initialized:
        await engine.initialize()
    return await engine.run_scalability_test(test_config or {})

async def generate_enhanced_virtualization_report() -> Dict[str, Any]:
    """Generate comprehensive report with LangSmith (convenience function)"""
    engine = get_enhanced_virtualization_engine()
    if not engine.is_initialized:
        return {"error": "Enhanced virtualization engine not initialized"}
    return await engine.generate_comprehensive_report()