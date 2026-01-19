"""
Integration Layer for Virtualization System with Existing Infrastructure
Integrates virtual data, agent coordination, and guest interaction with Neo4j and event bus
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict, deque

from .virtual_data_architecture import (
    VirtualAgent, VirtualGuest, VirtualizationConfig, AgentDepartment,
    GuestProfileType, VirtualClock
)
from .multi_agent_coordination import CoordinationManager, CoordinationTask, CoordinationEvent
from .guest_interaction_system import GuestInteractionSimulator, ServiceRequest, BookingEvent

logger = logging.getLogger(__name__)

class IntegrationMode(Enum):
    """Integration modes with existing infrastructure"""
    READ_ONLY = "read_only"  # Only read existing data
    WRITE_THROUGH = "write_through"  # Write virtual data to real system
    ISOLATED = "isolated"  # Complete isolation with virtual data spaces
    HYBRID = "hybrid"  # Mix of real and virtual data

class DataSource(Enum):
    """Data sources for integration"""
    NEO4J_GRAPH = "neo4j_graph"
    REDIS_CACHE = "redis_cache"
    EVENT_BUS = "event_bus"
    WEBSOCKET_STREAM = "websocket_stream"
    VIRTUAL_MEMORY = "virtual_memory"

@dataclass
class IntegrationConfig:
    """Configuration for system integration"""
    mode: IntegrationMode = IntegrationMode.HYBRID
    primary_data_source: DataSource = DataSource.NEO4J_GRAPH
    cache_secondary_sources: List[DataSource] = field(default_factory=lambda: [DataSource.REDIS_CACHE])
    event_integration: bool = True
    real_time_sync: bool = True
    sync_interval: timedelta = field(default_factory=lambda: timedelta(seconds=5))
    data_isolation_prefix: str = "VIRTUAL_"
    conflict_resolution: str = "virtual_priority"  # virtual_priority, real_priority, merge
    
class Neo4jVirtualizationIntegration:
    """Integration with Neo4j graph database for virtual data"""
    
    def __init__(self, neo4j_manager, config: IntegrationConfig):
        self.neo4j_manager = neo4j_manager
        self.config = config
        self.virtual_nodes = defaultdict(dict)
        self.virtual_relationships = []
        self.sync_queue = asyncio.Queue()
        self.sync_task = None
        
    async def initialize(self):
        """Initialize Neo4j integration"""
        # Create virtual data namespace
        await self._create_virtual_namespace()
        
        # Start sync task if real-time sync is enabled
        if self.config.real_time_sync:
            self.sync_task = asyncio.create_task(self._sync_loop())
        
        logger.info("Neo4j virtualization integration initialized")
    
    async def create_virtual_agent(self, agent: VirtualAgent) -> bool:
        """Create virtual agent in Neo4j"""
        try:
            # Create virtual agent node
            node_data = {
                "id": agent.id,
                "name": agent.name,
                "department": agent.department.value,
                "skill_level": agent.skill_level,
                "efficiency": agent.efficiency,
                "status": agent.status,
                "coordination_score": agent.coordination_score,
                "is_virtual": True,
                "created_at": datetime.now().isoformat(),
                "data_source": "virtualization_engine"
            }
            
            # Add virtual namespace labels
            labels = ["Agent", self.config.data_isolation_prefix + "AGENT", "VIRTUAL_ENTITY"]
            
            if self.config.mode == IntegrationMode.WRITE_THROUGH:
                # Write to real Neo4j database
                query = f"""
                CREATE (a:{':'.join(labels)} $node_data)
                RETURN a
                """
                result = await self.neo4j_manager.execute_query(query, {"node_data": node_data})
                return result is not None
            else:
                # Store in virtual memory
                self.virtual_nodes["agents"][agent.id] = node_data
                return True
                
        except Exception as e:
            logger.error(f"Failed to create virtual agent in Neo4j: {e}")
            return False
    
    async def create_virtual_guest(self, guest: VirtualGuest) -> bool:
        """Create virtual guest in Neo4j"""
        try:
            node_data = {
                "id": guest.id,
                "name": guest.name,
                "profile_type": guest.profile_type.value,
                "satisfaction_level": guest.satisfaction_level,
                "loyalty_level": guest.loyalty_level,
                "spending_level": guest.spending_level,
                "communication_preference": guest.communication_preference,
                "is_virtual": True,
                "created_at": datetime.now().isoformat(),
                "data_source": "virtualization_engine"
            }
            
            labels = ["Guest", self.config.data_isolation_prefix + "GUEST", "VIRTUAL_ENTITY"]
            
            if self.config.mode == IntegrationMode.WRITE_THROUGH:
                query = f"""
                CREATE (g:{':'.join(labels)} $node_data)
                RETURN g
                """
                result = await self.neo4j_manager.execute_query(query, {"node_data": node_data})
                return result is not None
            else:
                self.virtual_nodes["guests"][guest.id] = node_data
                return True
                
        except Exception as e:
            logger.error(f"Failed to create virtual guest in Neo4j: {e}")
            return False
    
    async def create_coordination_relationship(self, agent1_id: str, agent2_id: str, 
                                            relationship_type: str, properties: Dict[str, Any]):
        """Create coordination relationship between agents"""
        try:
            rel_data = {
                "relationship_type": relationship_type,
                "properties": properties,
                "created_at": datetime.now().isoformat(),
                "is_virtual": True
            }
            
            if self.config.mode == IntegrationMode.WRITE_THROUGH:
                query = f"""
                MATCH (a1:{self.config.data_isolation_prefix}AGENT {{id: $agent1_id}})
                MATCH (a2:{self.config.data_isolation_prefix}AGENT {{id: $agent2_id}})
                CREATE (a1)-[r:{relationship_type}]->(a2)
                SET r += $rel_properties
                RETURN r
                """
                result = await self.neo4j_manager.execute_query(query, {
                    "agent1_id": agent1_id,
                    "agent2_id": agent2_id,
                    "rel_properties": rel_data
                })
                return result is not None
            else:
                self.virtual_relationships.append({
                    "from": agent1_id,
                    "to": agent2_id,
                    "type": relationship_type,
                    "properties": rel_data
                })
                return True
                
        except Exception as e:
            logger.error(f"Failed to create coordination relationship: {e}")
            return False
    
    async def query_virtual_data(self, query_type: str, parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Query virtual data from Neo4j"""
        try:
            if self.config.mode == IntegrationMode.WRITE_THROUGH:
                # Query from real Neo4j with virtual namespace
                neo4j_query = self._build_virtual_query(query_type, parameters)
                results = await self.neo4j_manager.execute_query(neo4j_query, parameters)
                return results
            else:
                # Query from virtual memory
                return await self._query_virtual_memory(query_type, parameters)
                
        except Exception as e:
            logger.error(f"Failed to query virtual data: {e}")
            return []
    
    async def _create_virtual_namespace(self):
        """Create virtual data namespace in Neo4j"""
        if self.config.mode == IntegrationMode.WRITE_THROUGH:
            try:
                # Create constraints for virtual entities
                constraints = [
                    f"CREATE CONSTRAINT IF NOT EXISTS FOR (a:{self.config.data_isolation_prefix}AGENT) REQUIRE a.id IS UNIQUE",
                    f"CREATE CONSTRAINT IF NOT EXISTS FOR (g:{self.config.data_isolation_prefix}GUEST) REQUIRE g.id IS UNIQUE"
                ]
                
                for constraint in constraints:
                    await self.neo4j_manager.execute_query(constraint)
                
                logger.info("Virtual namespace created in Neo4j")
            except Exception as e:
                logger.warning(f"Failed to create virtual namespace: {e}")
    
    def _build_virtual_query(self, query_type: str, parameters: Dict[str, Any]) -> str:
        """Build Neo4j query for virtual data"""
        queries = {
            "agents_by_department": f"""
                MATCH (a:{self.config.data_isolation_prefix}AGENT)
                WHERE a.department = $department
                RETURN a
            """,
            "guests_by_profile": f"""
                MATCH (g:{self.config.data_isolation_prefix}GUEST)
                WHERE g.profile_type = $profile_type
                RETURN g
            """,
            "coordination_network": f"""
                MATCH (a1:{self.config.data_isolation_prefix}AGENT)-[r]->(a2:{self.config.data_isolation_prefix}AGENT)
                RETURN a1, r, a2
            """
        }
        
        return queries.get(query_type, "MATCH (n) WHERE n.is_virtual = true RETURN n")
    
    async def _query_virtual_memory(self, query_type: str, parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Query virtual data from memory"""
        if query_type == "agents_by_department":
            department = parameters.get("department")
            return [agent for agent in self.virtual_nodes["agents"].values() 
                   if agent.get("department") == department]
        elif query_type == "guests_by_profile":
            profile_type = parameters.get("profile_type")
            return [guest for guest in self.virtual_nodes["guests"].values() 
                   if guest.get("profile_type") == profile_type]
        else:
            # Return all virtual entities
            all_entities = []
            all_entities.extend(self.virtual_nodes["agents"].values())
            all_entities.extend(self.virtual_nodes["guests"].values())
            return all_entities
    
    async def _sync_loop(self):
        """Synchronization loop for real-time updates"""
        while True:
            try:
                # Process sync queue
                while not self.sync_queue.empty():
                    sync_item = await self.sync_queue.get()
                    await self._process_sync_item(sync_item)
                
                await asyncio.sleep(self.config.sync_interval.total_seconds())
            except Exception as e:
                logger.error(f"Error in sync loop: {e}")
                await asyncio.sleep(1)
    
    async def _process_sync_item(self, item: Dict[str, Any]):
        """Process individual sync item"""
        sync_type = item.get("type")
        data = item.get("data")
        
        if sync_type == "agent_update":
            agent_id = data.get("id")
            if agent_id in self.virtual_nodes["agents"]:
                self.virtual_nodes["agents"][agent_id].update(data)
        elif sync_type == "guest_update":
            guest_id = data.get("id")
            if guest_id in self.virtual_nodes["guests"]:
                self.virtual_nodes["guests"][guest_id].update(data)

class EventBusIntegration:
    """Integration with event bus for virtualization events"""
    
    def __init__(self, event_bus, config: IntegrationConfig):
        self.event_bus = event_bus
        self.config = config
        self.virtual_event_queue = asyncio.Queue()
        self.event_mapping = {}
        self.listening = False
        
    async def initialize(self):
        """Initialize event bus integration"""
        if self.config.event_integration:
            await self._setup_event_listeners()
            self.listening = True
            asyncio.create_task(self._event_processing_loop())
        
        logger.info("Event bus integration initialized")
    
    async def emit_virtual_event(self, event_type: str, data: Dict[str, Any], 
                               target_channels: List[str] = None):
        """Eit virtual event to event bus"""
        virtual_event = {
            "id": f"virt_{event_type}_{int(time.time())}",
            "type": event_type,
            "source": "virtualization_engine",
            "data": data,
            "timestamp": datetime.now().isoformat(),
            "is_virtual": True
        }
        
        if self.config.mode == IntegrationMode.WRITE_THROUGH:
            # Emit to real event bus
            await self.event_bus.emit(event_type, virtual_event, target_channels)
        else:
            # Queue for virtual processing
            await self.virtual_event_queue.put(virtual_event)
        
        logger.debug(f"Emitted virtual event: {event_type}")
    
    async def _setup_event_listeners(self):
        """Setup listeners for real events that might affect virtual entities"""
        # Listen for agent status changes
        await self.event_bus.subscribe("agent_status_change", self._handle_agent_status_change)
        await self.event_bus.subscribe("guest_interaction", self._handle_guest_interaction)
        await self.event_bus.subscribe("task_assignment", self._handle_task_assignment)
    
    async def _event_processing_loop(self):
        """Process virtual events"""
        while self.listening:
            try:
                event = await self.virtual_event_queue.get()
                await self._process_virtual_event(event)
            except Exception as e:
                logger.error(f"Error processing virtual event: {e}")
    
    async def _process_virtual_event(self, event: Dict[str, Any]):
        """Process individual virtual event"""
        event_type = event.get("type")
        data = event.get("data", {})
        
        # Handle different event types
        if event_type == "agent_coordinated":
            await self._handle_agent_coordination_event(data)
        elif event_type == "guest_service_request":
            await self._handle_service_request_event(data)
        elif event_type == "booking_completed":
            await self._handle_booking_event(data)
    
    async def _handle_agent_status_change(self, event_data: Dict[str, Any]):
        """Handle real agent status change events"""
        agent_id = event_data.get("agent_id")
        new_status = event_data.get("status")
        
        # Update virtual agents if they exist
        # This allows real events to influence virtual agents
        pass
    
    async def _handle_guest_interaction(self, event_data: Dict[str, Any]):
        """Handle real guest interaction events"""
        guest_id = event_data.get("guest_id")
        interaction_type = event_data.get("interaction_type")
        
        # Process interaction that might affect virtual guests
        pass
    
    async def _handle_task_assignment(self, event_data: Dict[str, Any]):
        """Handle real task assignment events"""
        task_id = event_data.get("task_id")
        agent_id = event_data.get("agent_id")
        
        # Process task assignment for coordination analysis
        pass
    
    async def _handle_agent_coordination_event(self, data: Dict[str, Any]):
        """Handle virtual agent coordination events"""
        # Process coordination events for analytics
        pass
    
    async def _handle_service_request_event(self, data: Dict[str, Any]):
        """Handle virtual service request events"""
        # Process service requests for guest satisfaction analysis
        pass
    
    async def _handle_booking_event(self, data: Dict[str, Any]):
        """Handle virtual booking events"""
        # Process booking events for revenue and occupancy analysis
        pass

class WebSocketIntegration:
    """Integration with WebSocket for real-time virtualization data"""
    
    def __init__(self, websocket_manager, config: IntegrationConfig):
        self.websocket_manager = websocket_manager
        self.config = config
        self.virtual_channels = {}
        self.subscribers = defaultdict(set)
    
    async def initialize(self):
        """Initialize WebSocket integration"""
        # Create virtual channels
        await self._create_virtual_channels()
        
        # Setup virtual data streaming
        asyncio.create_task(self._virtual_data_streaming_loop())
        
        logger.info("WebSocket integration initialized")
    
    async def _create_virtual_channels(self):
        """Create channels for virtual data streaming"""
        virtual_channels = [
            "virtual_agents_status",
            "virtual_guest_interactions",
            "coordination_events",
            "performance_metrics",
            "scalability_test_results"
        ]
        
        for channel in virtual_channels:
            self.virtual_channels[channel] = {
                "created_at": datetime.now(),
                "subscribers": set(),
                "message_count": 0
            }
    
    async def broadcast_virtual_data(self, channel: str, data: Dict[str, Any]):
        """Broadcast virtual data to WebSocket subscribers"""
        message = {
            "type": "virtual_data",
            "channel": channel,
            "timestamp": datetime.now().isoformat(),
            "data": data,
            "source": "virtualization_engine"
        }
        
        if self.config.mode == IntegrationMode.WRITE_THROUGH:
            # Use real WebSocket manager
            await self.websocket_manager.broadcast_to_channel(channel, message)
        else:
            # Store in virtual channels
            if channel in self.virtual_channels:
                self.virtual_channels[channel]["message_count"] += 1
                # Store message for virtual subscribers
                pass
    
    async def subscribe_to_virtual_channel(self, channel: str, subscriber_id: str):
        """Subscribe to virtual channel"""
        if channel in self.virtual_channels:
            self.virtual_channels[channel]["subscribers"].add(subscriber_id)
            logger.info(f"Subscriber {subscriber_id} joined virtual channel {channel}")
    
    async def _virtual_data_streaming_loop(self):
        """Continuous virtual data streaming"""
        while True:
            try:
                # Stream agent status updates
                agent_status_data = await self._get_agent_status_data()
                await self.broadcast_virtual_data("virtual_agents_status", agent_status_data)
                
                # Stream guest interaction updates
                guest_interaction_data = await self._get_guest_interaction_data()
                await self.broadcast_virtual_data("virtual_guest_interactions", guest_interaction_data)
                
                # Stream performance metrics
                performance_data = await self._get_performance_metrics()
                await self.broadcast_virtual_data("performance_metrics", performance_data)
                
                await asyncio.sleep(5)  # Stream every 5 seconds
            except Exception as e:
                logger.error(f"Error in virtual data streaming: {e}")
                await asyncio.sleep(1)
    
    async def _get_agent_status_data(self) -> Dict[str, Any]:
        """Get current agent status data"""
        # This would be populated by the coordination manager
        return {
            "timestamp": datetime.now().isoformat(),
            "total_agents": 0,
            "available_agents": 0,
            "busy_agents": 0,
            "average_workload": 0.0
        }
    
    async def _get_guest_interaction_data(self) -> Dict[str, Any]:
        """Get current guest interaction data"""
        # This would be populated by the guest interaction simulator
        return {
            "timestamp": datetime.now().isoformat(),
            "active_guests": 0,
            "pending_requests": 0,
            "satisfaction_score": 0.0
        }
    
    async def _get_performance_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        # This would be populated by the scalability testing framework
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu_usage": 0.0,
            "memory_usage": 0.0,
            "response_time": 0.0
        }

class VirtualizationOrchestrator:
    """Main orchestrator for virtualization integration"""
    
    def __init__(self, neo4j_manager=None, event_bus=None, websocket_manager=None, 
                 config: IntegrationConfig = None):
        self.neo4j_integration = None
        self.event_bus_integration = None
        self.websocket_integration = None
        self.coordination_manager = None
        self.guest_simulator = None
        self.config = config or IntegrationConfig()
        
        # Initialize components if provided
        if neo4j_manager:
            self.neo4j_integration = Neo4jVirtualizationIntegration(neo4j_manager, self.config)
        if event_bus:
            self.event_bus_integration = EventBusIntegration(event_bus, self.config)
        if websocket_manager:
            self.websocket_integration = WebSocketIntegration(websocket_manager, self.config)
    
    async def initialize(self, virtualization_config):
        """Initialize all integration components"""
        # Initialize core virtualization components
        from .multi_agent_coordination import CoordinationManager
        from .guest_interaction_system import GuestInteractionSimulator
        
        self.coordination_manager = CoordinationManager(virtualization_config)
        self.guest_simulator = GuestInteractionSimulator(virtualization_config)
        
        # Initialize integration components
        if self.neo4j_integration:
            await self.neo4j_integration.initialize()
        if self.event_bus_integration:
            await self.event_bus_integration.initialize()
        if self.websocket_integration:
            await self.websocket_integration.initialize()
        
        # Setup event connections between components
        await self._setup_component_connections()
        
        logger.info("Virtualization orchestrator initialized")
    
    async def _setup_component_connections(self):
        """Setup connections between virtualization components"""
        # Connect coordination manager events to integration layer
        if self.event_bus_integration:
            # Hook coordination events to event bus
            pass
        
        # Connect guest simulator events to integration layer
        if self.event_bus_integration:
            # Hook guest interaction events to event bus
            pass
    
    async def create_virtual_environment(self, environment_config: Dict[str, Any]) -> Dict[str, Any]:
        """Create complete virtual environment"""
        environment_id = f"virt_env_{int(time.time())}"
        
        # Create virtual agents
        agent_count = environment_config.get("agent_count", 10)
        agents = []
        for i in range(agent_count):
            agent = await self._create_virtual_agent(f"agent_{i}")
            agents.append(agent)
            
            if self.neo4j_integration:
                await self.neo4j_integration.create_virtual_agent(agent)
        
        # Create virtual guests
        guest_count = environment_config.get("guest_count", 20)
        guests = []
        for i in range(guest_count):
            guest = await self._create_virtual_guest(f"guest_{i}")
            guests.append(guest)
            
            if self.neo4j_integration:
                await self.neo4j_integration.create_virtual_guest(guest)
        
        # Setup coordination relationships
        if environment_config.get("enable_coordination", True):
            await self._setup_coordination_networks(agents)
        
        # Return environment summary
        return {
            "environment_id": environment_id,
            "agents_created": len(agents),
            "guests_created": len(guests),
            "coordination_enabled": environment_config.get("enable_coordination", True),
            "integration_mode": self.config.mode.value,
            "created_at": datetime.now().isoformat()
        }
    
    async def _create_virtual_agent(self, agent_id: str):
        """Create a single virtual agent"""
        from .virtual_data_architecture import AgentDepartment, VirtualAgent
        
        departments = list(AgentDepartment)
        
        agent = VirtualAgent(
            id=agent_id,
            name=f"Virtual Agent {agent_id.split('_')[1]}",
            department=random.choice(departments),
            skill_level=random.uniform(0.6, 0.95),
            efficiency=random.uniform(0.7, 0.9),
            coordination_score=random.uniform(0.7, 0.9)
        )
        
        await self.coordination_manager.register_agent(agent)
        return agent
    
    async def _create_virtual_guest(self, guest_id: str):
        """Create a single virtual guest"""
        from .virtual_data_architecture import GuestProfileType, VirtualGuest
        
        profiles = list(GuestProfileType)
        
        guest = VirtualGuest(
            id=guest_id,
            name=f"Virtual Guest {guest_id.split('_')[1]}",
            profile_type=random.choice(profiles),
            satisfaction_level=random.uniform(0.7, 0.9),
            loyalty_level=random.choice(["bronze", "silver", "gold"]),
            spending_level=random.uniform(0.8, 1.3),
            communication_preference=random.choice(["digital", "personal", "mixed"])
        )
        
        await self.guest_simulator.register_guest(guest)
        return guest
    
    async def _setup_coordination_networks(self, agents: List[VirtualAgent]):
        """Setup coordination networks between agents"""
        for i, agent1 in enumerate(agents):
            for agent2 in agents[i+1:]:
                # Create coordination relationships based on department compatibility
                if self._should_coordinate(agent1, agent2):
                    if self.neo4j_integration:
                        await self.neo4j_integration.create_coordination_relationship(
                            agent1.id, agent2.id, "CAN_COORDINATE",
                            {"efficiency": 0.8, "created_by": "virtualization_engine"}
                        )
    
    def _should_coordinate(self, agent1: VirtualAgent, agent2: VirtualAgent) -> bool:
        """Determine if two agents should coordinate"""
        # Same department agents should always coordinate
        if agent1.department == agent2.department:
            return True
        
        # Front office should coordinate with housekeeping and food & beverage
        if agent1.department == AgentDepartment.FRONT_OFFICE:
            return agent2.department in [AgentDepartment.HOUSEKEEPING, AgentDepartment.FOOD_BEVERAGE]
        elif agent2.department == AgentDepartment.FRONT_OFFICE:
            return agent1.department in [AgentDepartment.HOUSEKEEPING, AgentDepartment.FOOD_BEVERAGE]
        
        # Random coordination for other departments
        return random.random() < 0.3
    
    async def get_integration_status(self) -> Dict[str, Any]:
        """Get current integration status"""
        status = {
            "integration_mode": self.config.mode.value,
            "components": {},
            "virtual_entities": {
                "agents": len(self.coordination_manager.agents) if self.coordination_manager else 0,
                "guests": len(self.guest_simulator.active_guests) if self.guest_simulator else 0,
                "coordination_tasks": len(self.coordination_manager.tasks) if self.coordination_manager else 0
            },
            "data_sources": {}
        }
        
        # Check Neo4j integration
        if self.neo4j_integration:
            status["components"]["neo4j"] = "active"
            status["data_sources"]["neo4j_graph"] = "connected"
        
        # Check event bus integration
        if self.event_bus_integration:
            status["components"]["event_bus"] = "active"
            status["data_sources"]["event_bus"] = "connected"
        
        # Check WebSocket integration
        if self.websocket_integration:
            status["components"]["websocket"] = "active"
            status["data_sources"]["websocket_stream"] = "connected"
        
        return status

if __name__ == "__main__":
    # Example usage
    async def test_integration():
        config = IntegrationConfig(
            mode=IntegrationMode.HYBRID,
            event_integration=True,
            real_time_sync=True
        )
        
        orchestrator = VirtualizationOrchestrator(config=config)
        
        # Initialize with virtualization config
        from .virtual_data_architecture import VirtualizationConfig
        virt_config = VirtualizationConfig()
        await orchestrator.initialize(virt_config)
        
        # Create virtual environment
        env = await orchestrator.create_virtual_environment({
            "agent_count": 5,
            "guest_count": 10,
            "enable_coordination": True
        })
        
        print(f"Virtual environment created: {env}")
        
        # Get integration status
        status = await orchestrator.get_integration_status()
        print(f"Integration status: {status}")
    
    asyncio.run(test_integration())