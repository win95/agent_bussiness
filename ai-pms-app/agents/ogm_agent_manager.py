"""
OGM-based Agent Manager
Replacement for neo4j_agent_manager.py using pyneo4j-ogm with hybrid fallback
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from core.hybrid_graph_service import hybrid_graph_service
from models.graph.nodes import Agent, Group, Skill
from models.graph.repositories import AgentRepository
from core.event_bus import event_bus, EventType

logger = logging.getLogger(__name__)


class OGMAgentManager:
    """
    OGM-based agent management system with hybrid Cypher fallback.
    Replaces the raw Cypher-based Neo4jAgentManager.
    """
    
    def __init__(self):
        self.hybrid_service = hybrid_graph_service
        self.event_bus = event_bus
        self._initialized = False

    async def initialize(self):
        """Initialize the OGM agent manager"""
        await self.hybrid_service.initialize()
        self._initialized = True
        logger.info("OGM Agent Manager initialized")

    def _ensure_initialized(self):
        """Ensure manager is initialized"""
        if not self._initialized:
            raise RuntimeError("OGMAgentManager not initialized. Call initialize() first.")

    async def create_agent(
        self,
        erp_agent_id: str,
        erp_type: str,
        name: str,
        group_names: List[str],
        permissions: List[str],
        status: str = "offline"
    ) -> str:
        """
        Create a new agent using OGM with fallback to raw Cypher.
        """
        self._ensure_initialized()
        
        try:
            # Create agent entity
            agent = Agent(
                id=str(uuid.uuid4()),
                erp_agent_id=erp_agent_id,
                erp_type=erp_type,
                name=name,
                group_names=group_names,
                permissions=permissions,
                status=status,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            # Use OGM to create agent
            created_agent = await self.hybrid_service.execute_query(
                "create_agent", 
                entity=agent
            )
            
            # Emit creation event
            await self._emit_agent_event(
                EventType.AGENT_CREATED,
                created_agent.id,
                {"erp_agent_id": erp_agent_id, "erp_type": erp_type, "name": name}
            )
            
            logger.info(f"Created agent {created_agent.id} for ERP {erp_agent_id}")
            return created_agent.id
            
        except Exception as e:
            logger.error(f"Failed to create agent: {e}")
            raise

    async def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """
        Get agent by ID using OGM.
        """
        self._ensure_initialized()
        
        try:
            agent = await self.hybrid_service.execute_query(
                "find_by_id",
                entity_id=agent_id
            )
            
            if agent:
                return agent.dict()
            return None
            
        except Exception as e:
            logger.error(f"Failed to get agent {agent_id}: {e}")
            return None

    async def find_ready_agents(self, group: Optional[str] = None, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Find agents ready for work using OGM.
        """
        self._ensure_initialized()
        
        try:
            agents = await self.hybrid_service.execute_query(
                "find_ready_agents",
                group=group,
                limit=limit
            )
            
            return [agent.dict() for agent in agents] if agents else []
            
        except Exception as e:
            logger.error(f"Failed to find ready agents: {e}")
            return []

    async def assign_agent_to_task(self, agent_id: str, task_id: str) -> bool:
        """
        Assign agent to task using OGM.
        """
        self._ensure_initialized()
        
        try:
            success = await self.hybrid_service.agent_repo.assign_agent_to_task(agent_id, task_id)
            
            if success:
                await self._emit_agent_event(
                    EventType.AGENT_ASSIGNED,
                    agent_id,
                    {"task_id": task_id}
                )
                logger.info(f"Assigned agent {agent_id} to task {task_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to assign agent {agent_id} to task {task_id}: {e}")
            return False

    async def complete_agent_task(self, agent_id: str, performance_data: Optional[Dict[str, Any]] = None) -> bool:
        """
        Mark agent task as completed using OGM.
        """
        self._ensure_initialized()
        
        try:
            success = await self.hybrid_service.agent_repo.complete_agent_task(agent_id)
            
            if success:
                await self._emit_agent_event(
                    EventType.AGENT_TASK_COMPLETED,
                    agent_id,
                    {"performance_data": performance_data or {}}
                )
                logger.info(f"Completed task for agent {agent_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to complete task for agent {agent_id}: {e}")
            return False

    async def update_agent_status(self, agent_id: str, status: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Update agent status using OGM.
        """
        self._ensure_initialized()
        
        try:
            updates = {
                "status": status,
                "last_active_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            if metadata:
                updates["metadata"] = metadata
                
            agent = await self.hybrid_service.execute_query(
                "update_agent",
                entity_id=agent_id,
                updates=updates
            )
            
            if agent:
                await self._emit_agent_event(
                    EventType.AGENT_STATUS_CHANGED,
                    agent_id,
                    {"new_status": status, "metadata": metadata}
                )
                logger.info(f"Updated agent {agent_id} status to {status}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to update agent {agent_id} status: {e}")
            return False

    async def add_agent_to_group(self, agent_id: str, group_name: str) -> bool:
        """
        Add agent to group using OGM.
        """
        self._ensure_initialized()
        
        try:
            success = await self.hybrid_service.agent_repo.add_agent_to_group(agent_id, group_name)
            
            if success:
                await self._emit_agent_event(
                    EventType.AGENT_GROUP_CHANGED,
                    agent_id,
                    {"group_name": group_name, "action": "added"}
                )
                logger.info(f"Added agent {agent_id} to group {group_name}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to add agent {agent_id} to group {group_name}: {e}")
            return False

    async def remove_agent_from_group(self, agent_id: str, group_name: str) -> bool:
        """
        Remove agent from group using OGM.
        """
        self._ensure_initialized()
        
        try:
            success = await self.hybrid_service.agent_repo.remove_agent_from_group(agent_id, group_name)
            
            if success:
                await self._emit_agent_event(
                    EventType.AGENT_GROUP_CHANGED,
                    agent_id,
                    {"group_name": group_name, "action": "removed"}
                )
                logger.info(f"Removed agent {agent_id} from group {group_name}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to remove agent {agent_id} from group {group_name}: {e}")
            return False

    async def get_agent_groups(self, agent_id: str) -> List[str]:
        """
        Get agent groups using OGM.
        """
        self._ensure_initialized()
        
        try:
            agent = await self.hybrid_service.execute_query("find_by_id", entity_id=agent_id)
            return agent.group_names if agent else []
            
        except Exception as e:
            logger.error(f"Failed to get groups for agent {agent_id}: {e}")
            return []

    async def find_agents_by_erp_id(self, erp_agent_id: str, erp_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Find agents by ERP ID using OGM.
        """
        self._ensure_initialized()
        
        try:
            agent = await self.hybrid_service.agent_repo.find_by_erp_id(erp_agent_id, erp_type)
            
            if agent:
                return [agent.dict()]
            return []
            
        except Exception as e:
            logger.error(f"Failed to find agents by ERP ID {erp_agent_id}: {e}")
            return []

    async def get_agent_status_distribution(self) -> Dict[str, int]:
        """
        Get agent status distribution using OGM.
        """
        self._ensure_initialized()
        
        try:
            return await self.hybrid_service.agent_repo.get_agent_status_distribution()
            
        except Exception as e:
            logger.error(f"Failed to get agent status distribution: {e}")
            return {"ready": 0, "busy": 0, "offline": 0}

    async def get_ready_agent_count(self, group: Optional[str] = None) -> int:
        """
        Get count of ready agents using OGM.
        """
        self._ensure_initialized()
        
        try:
            return await self.hybrid_service.agent_repo.get_ready_agent_count(group)
            
        except Exception as e:
            logger.error(f"Failed to get ready agent count: {e}")
            return 0

    async def delete_agent(self, agent_id: str) -> bool:
        """
        Delete agent using OGM.
        """
        self._ensure_initialized()
        
        try:
            success = await self.hybrid_service.execute_query("delete_agent", entity_id=agent_id)
            
            if success:
                await self._emit_agent_event(
                    EventType.AGENT_DELETED,
                    agent_id,
                    {}
                )
                logger.info(f"Deleted agent {agent_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to delete agent {agent_id}: {e}")
            return False

    async def search_agents(
        self, 
        filters: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Search agents with filters using OGM.
        """
        self._ensure_initialized()
        
        try:
            agents = await self.hybrid_service.agent_repo.find_all(
                filters=filters,
                limit=limit,
                offset=offset
            )
            
            return [agent.dict() for agent in agents] if agents else []
            
        except Exception as e:
            logger.error(f"Failed to search agents: {e}")
            return []

    async def _emit_agent_event(self, event_type: EventType, agent_id: str, data: Dict[str, Any]):
        """
        Emit agent-related event.
        """
        try:
            await self.event_bus.publish(
                event_type,
                {
                    "agent_id": agent_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    **data
                }
            )
        except Exception as e:
            logger.warning(f"Failed to emit agent event {event_type}: {e}")

    async def health_check(self) -> Dict[str, Any]:
        """
        Health check for the OGM agent manager.
        """
        health = {
            "service_status": "healthy",
            "initialized": self._initialized,
            "hybrid_service_healthy": False,
            "agent_count": 0,
            "ready_agent_count": 0
        }
        
        if not self._initialized:
            health["service_status"] = "not_initialized"
            return health
            
        try:
            # Check hybrid service health
            hybrid_health = await self.hybrid_service.health_check()
            health["hybrid_service_healthy"] = hybrid_health.get("service_status") == "healthy"
            
            # Get basic statistics
            health["agent_count"] = await self.hybrid_service.agent_repo.count()
            health["ready_agent_count"] = await self.hybrid_service.agent_repo.count({"status": "ready"})
            
        except Exception as e:
            health["service_status"] = "degraded"
            health["error"] = str(e)
            
        return health

    async def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get performance metrics for the agent manager.
        """
        self._ensure_initialized()
        
        try:
            # Get hybrid service stats
            query_stats = self.hybrid_service.get_query_statistics()
            
            # Get repository metrics
            repo_metrics = self.hybrid_service.agent_repo.get_performance_metrics()
            
            return {
                "query_statistics": query_stats,
                "repository_metrics": repo_metrics,
                "service_status": "healthy" if self._initialized else "not_initialized"
            }
            
        except Exception as e:
            logger.error(f"Failed to get performance metrics: {e}")
            return {
                "query_statistics": {},
                "repository_metrics": {},
                "service_status": "error",
                "error": str(e)
            }


# Global OGM agent manager instance
ogm_agent_manager = OGMAgentManager()


# Convenience functions that match the original Neo4jAgentManager interface
async def create_agent(
    erp_agent_id: str,
    erp_type: str,
    name: str,
    group_names: List[str],
    permissions: List[str],
    status: str = "offline"
) -> str:
    """Create agent - convenience function"""
    return await ogm_agent_manager.create_agent(
        erp_agent_id, erp_type, name, group_names, permissions, status
    )

async def get_agent(agent_id: str) -> Optional[Dict[str, Any]]:
    """Get agent - convenience function"""
    return await ogm_agent_manager.get_agent(agent_id)

async def find_ready_agents(group: Optional[str] = None, limit: int = 5) -> List[Dict[str, Any]]:
    """Find ready agents - convenience function"""
    return await ogm_agent_manager.find_ready_agents(group, limit)

async def assign_agent_to_task(agent_id: str, task_id: str) -> bool:
    """Assign agent to task - convenience function"""
    return await ogm_agent_manager.assign_agent_to_task(agent_id, task_id)

async def complete_agent_task(agent_id: str, performance_data: Optional[Dict[str, Any]] = None) -> bool:
    """Complete agent task - convenience function"""
    return await ogm_agent_manager.complete_agent_task(agent_id, performance_data)

async def update_agent_status(agent_id: str, status: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
    """Update agent status - convenience function"""
    return await ogm_agent_manager.update_agent_status(agent_id, status, metadata)