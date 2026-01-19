# app/business_tools/agent_tool.py
"""
AgentTool - Manages agent assignment and status
Uses Neo4j graph database for agent operations (PostgreSQL removed)
"""

from app.application.agents.neo4j_agent_manager import neo4j_agent_manager
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class AgentTool:
    """Manages agent assignment and status tracking using Neo4j"""

    async def find_ready(self, group: str) -> List[Dict]:
        """Find ready agents in group"""
        try:
            agents = await neo4j_agent_manager.find_ready_agents(group, limit=5)
            return [{"id": agent["erp_agent_id"], "name": agent["name"]} for agent in agents]
        except Exception as e:
            logger.error(f"Failed to find ready agents for group {group}: {e}")
            return []

    async def assign(self, task_config: Dict, state: Dict) -> bool:
        """Assign ready agent to task"""
        if not task_config.get("auto_assign_agent"):
            return False

        agents = await self.find_ready(task_config["required_group"])
        if not agents:
            state["pending_human"] = True
            state["pending_reason"] = f"No available agent in {task_config['required_group']}"
            return False

        agent = agents[0]
        state["assigned_agent_id"] = agent["id"]
        state["assigned_agent_name"] = agent["name"]
        await self.set_status(agent["id"], "busy", state.get("thread_id"))
        return True

    async def set_status(self, erp_agent_id: str, status: str, task_id: Optional[str] = None):
        """Update agent status"""
        try:
            from app.application.agents.neo4j_agent_manager import AgentStatus
            # Convert string status to AgentStatus enum
            status_map = {
                "ready": AgentStatus.READY,
                "busy": AgentStatus.BUSY,
                "offline": AgentStatus.OFFLINE
            }
            agent_status = status_map.get(status, AgentStatus.OFFLINE)
            
            await neo4j_agent_manager.update_agent_status(erp_agent_id, agent_status, task_id)
        except Exception as e:
            logger.error(f"Failed to set agent status {erp_agent_id} to {status}: {e}")