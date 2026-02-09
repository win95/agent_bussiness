# shared/fallback_manager.py
"""
Unified fallback manager providing intelligent fallback capabilities.
Provides consistent fallback patterns across all service managers.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
from .base_manager import FallbackManager


class UnifiedFallbackManager(FallbackManager):
    """
    Unified fallback manager with intelligent service simulation.
    Provides consistent fallback behavior when primary services are unavailable.
    """
    
    def __init__(self):
        super().__init__()
        self._mock_agents = {}
        self._mock_data = {}
        self._initialize_mock_data()
    
    def _initialize_mock_data(self):
        """Initialize realistic mock data for fallback operations"""
        # Mock agents
        self._mock_agents = {
            "agent_fd_001": {
                "id": "agent_fd_001",
                "name": "Front Desk Agent 1",
                "status": "ready",
                "group_names": ["front_desk"],
                "capabilities": ["check_in", "check_out", "concierge"],
                "permissions": ["guest_services", "reservation_management"],
                "created_at": datetime.utcnow().isoformat(),
                "last_active_at": datetime.utcnow().isoformat()
            },
            "agent_hk_001": {
                "id": "agent_hk_001",
                "name": "Housekeeping Agent 1",
                "status": "ready",
                "group_names": ["housekeeping"],
                "capabilities": ["room_cleaning", "amenities", "maintenance_requests"],
                "permissions": ["room_management"],
                "created_at": datetime.utcnow().isoformat(),
                "last_active_at": datetime.utcnow().isoformat()
            },
            "agent_mt_001": {
                "id": "agent_mt_001",
                "name": "Maintenance Agent 1",
                "status": "ready",
                "group_names": ["maintenance"],
                "capabilities": ["repairs", "equipment_maintenance", "emergency_maintenance"],
                "permissions": ["maintenance_management"],
                "created_at": datetime.utcnow().isoformat(),
                "last_active_at": datetime.utcnow().isoformat()
            }
        }
    
    async def initialize(self) -> bool:
        """Initialize fallback manager"""
        self._initialized = True
        self._available = True
        self.logger.info("Unified Fallback Manager initialized")
        return True
    
    async def health_check(self) -> Dict[str, Any]:
        """Check fallback manager health"""
        return {
            "status": "healthy",
            "mock_agents_count": len(self._mock_agents),
            "available": self._available,
            "initialized": self._initialized
        }
    
    async def shutdown(self) -> None:
        """Shutdown fallback manager"""
        self._initialized = False
        self._available = False
        self.logger.info("Unified Fallback Manager shutdown")
    
    # Mock agent operations
    async def find_ready_agents(self, group: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Find ready agents from mock data"""
        ready_agents = []
        for agent_id, agent_data in self._mock_agents.items():
            if agent_data["status"] == "ready":
                if group == "all" or group in agent_data["group_names"]:
                    ready_agents.append(agent_data)
                    if len(ready_agents) >= limit:
                        break
        
        return ready_agents[:limit]
    
    async def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get agent by ID from mock data"""
        return self._mock_agents.get(agent_id)
    
    async def assign_agent_to_task(self, agent_id: str, task_id: str) -> bool:
        """Mock agent assignment to task"""
        if agent_id not in self._mock_agents:
            self.logger.error(f"Agent {agent_id} not found")
            return False
        
        agent = self._mock_agents[agent_id]
        if agent["status"] != "ready":
            self.logger.error(f"Agent {agent_id} not ready")
            return False
        
        agent["status"] = "busy"
        agent["current_task_id"] = task_id
        agent["last_active_at"] = datetime.utcnow().isoformat()
        
        self.logger.info(f"Mock assigned agent {agent_id} to task {task_id}")
        return True
    
    async def update_agent_status(self, agent_id: str, status: str) -> bool:
        """Update agent status in mock data"""
        if agent_id not in self._mock_agents:
            return False
        
        agent = self._mock_agents[agent_id]
        valid_statuses = ["ready", "busy", "offline"]
        if status not in valid_statuses:
            self.logger.error(f"Invalid status: {status}")
            return False
        
        agent["status"] = status
        agent["last_active_at"] = datetime.utcnow().isoformat()
        
        self.logger.info(f"Updated agent {agent_id} status to {status}")
        return True
    
    async def create_agent(self, name: str, group_names: List[str], permissions: List[str]) -> str:
        """Create new mock agent"""
        agent_id = f"agent_{uuid.uuid4().hex[:8]}"
        new_agent = {
            "id": agent_id,
            "name": name,
            "status": "ready",
            "group_names": group_names,
            "capabilities": permissions,  # Use permissions as capabilities for mock
            "created_at": datetime.utcnow().isoformat(),
            "last_active_at": datetime.utcnow().isoformat()
        }
        
        self._mock_agents[agent_id] = new_agent
        self.logger.info(f"Created mock agent {name} with ID {agent_id}")
        return agent_id
    
    # Mock database operations
    async def execute_query(self, query: str, parameters: Dict[str, Any] = None) -> Any:
        """Mock database query execution"""
        return {
            "query": query,
            "parameters": parameters or {},
            "result": "mock_result",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    # Mock knowledge graph operations
    async def search_knowledge(self, query: str, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Mock knowledge graph search"""
        return {
            "query": query,
            "filters": filters or {},
            "results": [
                {
                    "type": "mock_entity",
                    "name": f"Mock result for: {query}",
                    "properties": {"query_text": query},
                    "relevance_score": 0.8
                }
            ],
            "total": 1,
            "success": True,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    # Mock cache operations
    async def get_cached_data(self, key: str) -> Optional[Any]:
        """Get data from mock memory cache"""
        return self._mock_data.get(key)
    
    async def set_cached_data(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Set data in mock memory cache"""
        self._mock_data[key] = {
            "value": value,
            "expires_at": datetime.utcnow().timestamp() + ttl,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.logger.info(f"Cached mock data for key: {key}")
    
    # Mock event operations
    async def publish_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """Mock event publishing"""
        self.logger.info(f"Mock published event {event_type}: {data}")
    
    async def subscribe_to_events(self, event_types: List[str], callback) -> None:
        """Mock event subscription"""
        self.logger.info(f"Mock subscribed to events: {event_types}")
    
    def set_available(self, available: bool) -> None:
        """Set availability status"""
        self._available = available
        self.logger.info(f"Fallback manager availability set to: {available}")


# Global fallback instance
unified_fallback_manager = UnifiedFallbackManager()