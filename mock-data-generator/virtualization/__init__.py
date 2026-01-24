"""
Main Virtualization Module Entry Point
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
from .langsmith_integration import LangSmithIntegration, create_langsmith_config, initialize_langsmith_integration
from .experiment_manager import ExperimentManager, ExperimentConfig, ExperimentType

logger = logging.getLogger(__name__)

class HotelAIVirtualizationEngine:
    """Main virtualization engine for Hotel AI system"""
    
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
        """Initialize the complete virtualization system"""
        if self.is_initialized:
            logger.warning("Virtualization engine already initialized")
            return
        
        logger.info("Initializing Hotel AI Virtualization Engine...")
        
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
        logger.info("Hotel AI Virtualization Engine initialized successfully")
    
    async def start_virtual_environment(self, environment_config: Optional[Dict[str, Any]] = None) -> str:
        """Start a complete virtual environment"""
        if not self.is_initialized:
            raise RuntimeError("Virtualization engine not initialized")
        
        if self.is_running:
            raise RuntimeError("Virtual environment already running")
        
        logger.info("Starting virtual environment...")
        
        # Start virtual clock
        acceleration_factor = environment_config.get("time_acceleration", 1.0) if environment_config else 1.0
        await self.virtual_clock.start(acceleration_factor=acceleration_factor)
        
        # Create virtual environment through orchestrator
        env_config = environment_config or {
            "agent_count": 10,
            "guest_count": 25,
            "enable_coordination": True
        }
        
        environment_result = await self.orchestrator.create_virtual_environment(env_config)
        
        self.is_running = True
        self.current_scenario = environment_result.get("environment_id")
        
        logger.info(f"Virtual environment started: {environment_result['environment_id']}")
        return environment_result.get("environment_id")
    
    async def shutdown(self):
        """Shutdown the virtualization engine"""
        if not self.is_initialized:
            return
        
        logger.info("Shutting down Hotel AI Virtualization Engine...")
        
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
        
        self.is_running = False
        self.is_initialized = False
        
        logger.info("Hotel AI Virtualization Engine shutdown complete")
    
    async def _setup_langsmith_integration(self):
        """Setup LangSmith integration"""
        try:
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
        
        if hasattr(self.virtual_clock, 'sync_callbacks'):
            self.virtual_clock.sync_callbacks.append(record_time_metrics)


# Global instance for easy access
_virtualization_engine = None

def get_virtualization_engine() -> HotelAIVirtualizationEngine:
    """Get the global virtualization engine instance"""
    global _virtualization_engine
    if _virtualization_engine is None:
        _virtualization_engine = HotelAIVirtualizationEngine()
    return _virtualization_engine

async def create_virtual_environment(environment_config: Optional[Dict[str, Any]] = None) -> str:
    """Create a virtual environment (convenience function)"""
    engine = get_virtualization_engine()
    if not engine.is_initialized:
        await engine.initialize()
    return await engine.start_virtual_environment(environment_config)