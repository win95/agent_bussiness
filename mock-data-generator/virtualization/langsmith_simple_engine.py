"""
Main Virtualization Module Entry Point with LangSmith Integration (Fixed)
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
        """Initialize complete virtualization system with LangSmith"""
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
        try:
            from .experiment_manager import ExperimentManager
            self.experiment_manager = ExperimentManager()
        except ImportError:
            logger.warning("Experiment manager not available")
        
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
    
    async def test_basic_functionality(self) -> Dict[str, Any]:
        """Test basic functionality without complex dependencies"""
        if not self.is_initialized:
            raise RuntimeError("Virtualization engine not initialized")
        
        logger.info("Testing basic LangSmith integration functionality...")
        
        results = {
            "langsmith_integration": self.langsmith_integration is not None,
            "experiment_manager": self.experiment_manager is not None,
            "components_initialized": {
                "coordination_manager": self.coordination_manager is not None,
                "guest_simulator": self.guest_simulator is not None,
                "scalability_framework": self.scalability_framework is not None,
                "dashboard": self.dashboard is not None,
                "metrics_collector": self.metrics_collector is not None
            }
        }
        
        # Test LangSmith functionality
        if self.langsmith_integration:
            try:
                # Test metric recording
                await self.langsmith_integration.record_metric(
                    "test_metric",
                    0.95,
                    {"test": "basic_functionality"}
                )
                results["langsmith_metrics_test"] = True
                
                # Test trace creation
                async with self.langsmith_integration.create_virtualization_trace(
                    "test_functionality",
                    {"test": True}
                ) as trace:
                    if trace:
                        trace.add_outputs({"success": True})
                        results["langsmith_trace_test"] = True
                    else:
                        results["langsmith_trace_test"] = False
                
            except Exception as e:
                logger.error(f"LangSmith functionality test failed: {e}")
                results["langsmith_test_error"] = str(e)
        
        return results
    
    async def shutdown(self):
        """Shutdown virtualization engine"""
        if not self.is_initialized:
            return
        
        logger.info("Shutting down Hotel AI Virtualization Engine with LangSmith...")
        
        # Stop virtual clock
        await self.virtual_clock.stop()
        
        # Stop metrics collection
        if self.metrics_collector:
            await self.metrics_collector.stop_collection()
        
        # Stop replay if active
        if self.replay_engine and hasattr(self.replay_engine, 'is_replaying') and self.replay_engine.is_replaying:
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