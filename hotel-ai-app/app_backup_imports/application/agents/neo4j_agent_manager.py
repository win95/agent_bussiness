# app/agents/neo4j_agent_manager.py
"""
Neo4j-based agent manager for Hotel AI system.
Replaces PostgreSQL-based agent management with graph-based operations.
Enhanced with real-time event emission for agent status updates.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import uuid
from app.core.neo4j_db import neo4j_manager, get_neo4j_session
from app.core.neo4j_schemas import (
    NodeFactory, 
    RelationshipFactory, 
    AgentStatus,
    parse_json_field,
    format_datetime_field
)
from app.core.event_bus import event_bus, EventType
import logging

logger = logging.getLogger(__name__)


class Neo4jAgentManager:
    """
    Neo4j-based agent management system.
    Handles agent status, assignments, and group memberships using graph database.
    """
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.event_bus = event_bus
    
    async def create_agent(
        self,
        erp_agent_id: str,
        erp_type: str,
        name: str,
        group_names: List[str],
        permissions: List[str],
        status: AgentStatus = AgentStatus.OFFLINE
    ) -> str:
        """
        Create a new agent in Neo4j.
        
        Args:
            erp_agent_id: ERP system agent ID
            erp_type: Type of ERP system
            name: Agent display name
            group_names: List of group memberships
            permissions: List of agent permissions
            status: Initial agent status
            
        Returns:
            The ID of the created agent
        """
        agent_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Create agent node
                agent_node = NodeFactory.create_agent_node(
                    id=agent_id,
                    erp_agent_id=erp_agent_id,
                    erp_type=erp_type,
                    name=name,
                    group_names=group_names,
                    permissions=permissions,
                    status=status,
                    created_at=now,
                    updated_at=now
                )
                
                await session.run("""
                    CREATE (a:Agent {
                        id: $id,
                        erp_agent_id: $erp_agent_id,
                        erp_type: $erp_type,
                        name: $name,
                        group_names: $group_names,
                        permissions: $permissions,
                        status: $status,
                        created_at: $created_at,
                        updated_at: $updated_at
                    })
                """, **agent_node["properties"])
                
                # Create group memberships
                for group_name in group_names:
                    await session.run("""
                        MERGE (g:Group {name: $group_name})
                        MERGE (a:Agent {id: $agent_id})-[:MEMBER_OF]->(g)
                    """, group_name=group_name, agent_id=agent_id)
                
                logger.info(f"Created agent {name} ({erp_agent_id}) with ID {agent_id}")
                return agent_id
                
        except Exception as e:
            logger.error(f"Failed to create agent {erp_agent_id}: {e}")
            raise
    
    async def find_ready_agents(self, group: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Find agents that are ready and belong to a specific group.
        
        Args:
            group: Group name to filter by
            limit: Maximum number of agents to return
            
        Returns:
            List of ready agents
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {status: $status})-[:MEMBER_OF]->(g:Group {name: $group})
                    RETURN a.id as id, a.erp_agent_id as erp_agent_id, a.name as name,
                           a.group_names as group_names, a.permissions as permissions,
                           a.current_task_id as current_task_id, a.last_active_at as last_active_at
                    ORDER BY a.last_active_at DESC
                    LIMIT $limit
                """, status=AgentStatus.READY.value, group=group, limit=limit)
                
                agents = []
                async for record in result:
                    agent = {
                        "id": record["id"],
                        "erp_agent_id": record["erp_agent_id"],
                        "name": record["name"],
                        "group_names": parse_json_field(record["group_names"]),
                        "permissions": parse_json_field(record["permissions"]),
                        "current_task_id": record["current_task_id"],
                        "last_active_at": format_datetime_field(record["last_active_at"])
                    }
                    agents.append(agent)
                
                logger.info(f"Found {len(agents)} ready agents for group {group}")
                return agents
                
        except Exception as e:
            logger.error(f"Failed to find ready agents for group {group}: {e}")
            return []
    
    async def update_agent_status(
        self,
        erp_agent_id: str,
        status: AgentStatus,
        current_task_id: Optional[str] = None
    ) -> bool:
        """
        Update an agent's status and optionally their current task.
        Emits real-time events for status changes.
        
        Args:
            erp_agent_id: ERP agent identifier
            status: New status to set
            current_task_id: Optional current task assignment
            
        Returns:
            True if successful, False otherwise
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                # Get current agent info before update
                current_info = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $erp_agent_id})
                    OPTIONAL MATCH (a)-[:MEMBER_OF]->(g:Group)
                    RETURN a.id as id, a.status as previous_status, a.name as name,
                           a.current_task_id as previous_task_id,
                           collect(g.name) as groups
                """, erp_agent_id=erp_agent_id)
                
                current_record = await current_info.single()
                if not current_record:
                    logger.warning(f"Agent {erp_agent_id} not found for status update")
                    return False
                
                previous_status = current_record["previous_status"]
                agent_name = current_record["name"]
                groups = current_record["groups"]
                
                update_fields = {
                    "status": status.value,
                    "last_active_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                if current_task_id is not None:
                    update_fields["current_task_id"] = current_task_id
                
                # Update agent status
                await session.run("""
                    MATCH (a:Agent {erp_agent_id: $erp_agent_id})
                    SET a += $update_fields
                """, erp_agent_id=erp_agent_id, update_fields=update_fields)
                
                # Emit real-time event if status actually changed
                if previous_status != status.value:
                    await self.event_bus.publish_status_change(
                        agent_id=erp_agent_id,
                        agent_name=agent_name,
                        previous_status=previous_status,
                        new_status=status.value,
                        groups=groups,
                        task_id=current_task_id,
                        source="neo4j_agent_manager"
                    )
                
                logger.info(f"Updated agent {erp_agent_id} status to {status.value}")
                return True
                    
        except Exception as e:
            logger.error(f"Failed to update agent {erp_agent_id} status: {e}")
            return False
    
    async def get_agent_status(self, erp_agent_id: str) -> Optional[str]:
        """
        Get the current status of an agent.
        
        Args:
            erp_agent_id: ERP agent identifier
            
        Returns:
            Agent status string or None if not found
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $erp_agent_id})
                    RETURN a.status as status
                """, erp_agent_id=erp_agent_id)
                
                record = await result.single()
                return record["status"] if record else None
                
        except Exception as e:
            logger.error(f"Failed to get agent {erp_agent_id} status: {e}")
            return None
    
    async def get_busy_agents(self) -> List[Dict[str, Any]]:
        """
        Get all agents that are currently busy.
        
        Returns:
            List of busy agents with their current tasks
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {status: $status})
                    RETURN a.id as id, a.erp_agent_id as erp_agent_id, a.name as name,
                           a.current_task_id as current_task_id, a.last_active_at as last_active_at
                    ORDER BY a.last_active_at DESC
                """, status=AgentStatus.BUSY.value)
                
                agents = []
                async for record in result:
                    agent = {
                        "id": record["id"],
                        "erp_agent_id": record["erp_agent_id"],
                        "name": record["name"],
                        "current_task_id": record["current_task_id"],
                        "last_active_at": format_datetime_field(record["last_active_at"])
                    }
                    agents.append(agent)
                
                logger.info(f"Found {len(agents)} busy agents")
                return agents
                
        except Exception as e:
            logger.error(f"Failed to get busy agents: {e}")
            return []
    
    async def get_agent_by_erp_id(self, erp_agent_id: str) -> Optional[Dict[str, Any]]:
        """
        Get agent details by ERP ID.
        
        Args:
            erp_agent_id: ERP agent identifier
            
        Returns:
            Agent details dictionary or None if not found
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $erp_agent_id})
                    OPTIONAL MATCH (a)-[:MEMBER_OF]->(g:Group)
                    RETURN a.id as id, a.erp_agent_id as erp_agent_id, a.name as name,
                           a.group_names as group_names, a.permissions as permissions,
                           a.status as status, a.current_task_id as current_task_id,
                           a.last_active_at as last_active_at, a.created_at as created_at,
                           collect(g.name) as groups
                """, erp_agent_id=erp_agent_id)
                
                record = await result.single()
                if record:
                    agent = {
                        "id": record["id"],
                        "erp_agent_id": record["erp_agent_id"],
                        "name": record["name"],
                        "group_names": parse_json_field(record["group_names"]),
                        "permissions": parse_json_field(record["permissions"]),
                        "status": record["status"],
                        "current_task_id": record["current_task_id"],
                        "last_active_at": format_datetime_field(record["last_active_at"]),
                        "created_at": format_datetime_field(record["created_at"]),
                        "groups": record["groups"]
                    }
                    return agent
                else:
                    return None
                    
        except Exception as e:
            logger.error(f"Failed to get agent {erp_agent_id}: {e}")
            return None
    
    async def add_agent_to_group(self, erp_agent_id: str, group_name: str) -> bool:
        """
        Add an agent to a group.
        
        Args:
            erp_agent_id: ERP agent identifier
            group_name: Group name to add agent to
            
        Returns:
            True if successful, False otherwise
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $erp_agent_id})
                    MERGE (g:Group {name: $group_name})
                    MERGE (a)-[:MEMBER_OF]->(g)
                    RETURN a.id as id
                """, erp_agent_id=erp_agent_id, group_name=group_name)
                
                record = await result.single()
                if record:
                    logger.info(f"Added agent {erp_agent_id} to group {group_name}")
                    return True
                else:
                    logger.warning(f"Agent {erp_agent_id} not found for group addition")
                    return False
                    
        except Exception as e:
            logger.error(f"Failed to add agent {erp_agent_id} to group {group_name}: {e}")
            return False
    
    async def remove_agent_from_group(self, erp_agent_id: str, group_name: str) -> bool:
        """
        Remove an agent from a group.
        
        Args:
            erp_agent_id: ERP agent identifier
            group_name: Group name to remove agent from
            
        Returns:
            True if successful, False otherwise
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $erp_agent_id})-[r:MEMBER_OF]->(g:Group {name: $group_name})
                    DELETE r
                    RETURN count(r) as deleted_count
                """, erp_agent_id=erp_agent_id, group_name=group_name)
                
                record = await result.single()
                if record and record["deleted_count"] > 0:
                    logger.info(f"Removed agent {erp_agent_id} from group {group_name}")
                    return True
                else:
                    logger.warning(f"No membership found for agent {erp_agent_id} in group {group_name}")
                    return False
                    
        except Exception as e:
            logger.error(f"Failed to remove agent {erp_agent_id} from group {group_name}: {e}")
            return False
    
    async def get_agent_groups(self, erp_agent_id: str) -> List[str]:
        """
        Get all groups that an agent belongs to.
        
        Args:
            erp_agent_id: ERP agent identifier
            
        Returns:
            List of group names
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $erp_agent_id})-[:MEMBER_OF]->(g:Group)
                    RETURN g.name as group_name
                """, erp_agent_id=erp_agent_id)
                
                groups = []
                async for record in result:
                    groups.append(record["group_name"])
                
                return groups
                
        except Exception as e:
            logger.error(f"Failed to get groups for agent {erp_agent_id}: {e}")
            return []
    
    async def get_agents_in_group(self, group_name: str) -> List[Dict[str, Any]]:
        """
        Get all agents that belong to a specific group.
        
        Args:
            group_name: Group name to search
            
        Returns:
            List of agents in the group
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {name: $group_name})
                    RETURN a.id as id, a.erp_agent_id as erp_agent_id, a.name as name,
                           a.status as status, a.permissions as permissions,
                           a.last_active_at as last_active_at
                    ORDER BY a.name
                """, group_name=group_name)
                
                agents = []
                async for record in result:
                    agent = {
                        "id": record["id"],
                        "erp_agent_id": record["erp_agent_id"],
                        "name": record["name"],
                        "status": record["status"],
                        "permissions": parse_json_field(record["permissions"]),
                        "last_active_at": format_datetime_field(record["last_active_at"])
                    }
                    agents.append(agent)
                
                logger.info(f"Found {len(agents)} agents in group {group_name}")
                return agents
                
        except Exception as e:
            logger.error(f"Failed to get agents in group {group_name}: {e}")
            return []
    
    async def assign_agent_to_task(
        self,
        erp_agent_id: str,
        task_id: str,
        priority: str = "medium",
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Assign a task to an agent and update their status to busy.
        Emits real-time events for task assignment.
        
        Args:
            erp_agent_id: ERP agent identifier
            task_id: Task identifier
            priority: Task priority (low, medium, high)
            metadata: Additional task metadata
            
        Returns:
            True if assignment successful
        """
        try:
            # Get agent information
            agent_info = await self.get_agent_by_erp_id(erp_agent_id)
            if not agent_info:
                logger.warning(f"Agent {erp_agent_id} not found for task assignment")
                return False
            
            # Update agent status and current task
            success = await self.update_agent_status(
                erp_agent_id=erp_agent_id,
                status=AgentStatus.BUSY,
                current_task_id=task_id
            )
            
            if success:
                # Emit task assignment event
                await self.event_bus.publish_task_assignment(
                    agent_id=erp_agent_id,
                    agent_name=agent_info.get("name"),
                    task_id=task_id,
                    priority=priority,
                    groups=agent_info.get("groups", []),
                    source="neo4j_agent_manager"
                )
                
                logger.info(f"Assigned task {task_id} to agent {erp_agent_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to assign task {task_id} to agent {erp_agent_id}: {e}")
            return False
    
    async def complete_agent_task(
        self,
        erp_agent_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Mark an agent's current task as completed and set status to ready.
        Emits real-time events for task completion.
        
        Args:
            erp_agent_id: ERP agent identifier
            metadata: Additional completion metadata
            
        Returns:
            True if completion successful
        """
        try:
            # Get agent information
            agent_info = await self.get_agent_by_erp_id(erp_agent_id)
            if not agent_info:
                logger.warning(f"Agent {erp_agent_id} not found for task completion")
                return False
            
            current_task_id = agent_info.get("current_task_id")
            
            # Update agent status and clear current task
            success = await self.update_agent_status(
                erp_agent_id=erp_agent_id,
                status=AgentStatus.READY,
                current_task_id=None
            )
            
            if success and current_task_id:
                # Emit task completion event
                await self.event_bus.publish_task_completion(
                    agent_id=erp_agent_id,
                    agent_name=agent_info.get("name"),
                    task_id=current_task_id,
                    groups=agent_info.get("groups", []),
                    source="neo4j_agent_manager"
                )
                
                logger.info(f"Completed task {current_task_id} for agent {erp_agent_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to complete task for agent {erp_agent_id}: {e}")
            return False
    
    async def get_ready_agent_count(self, group_name: Optional[str] = None) -> int:
        """
        Get count of ready agents, optionally filtered by group.
        
        Args:
            group_name: Optional group filter
            
        Returns:
            Number of ready agents
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                if group_name:
                    result = await session.run("""
                        MATCH (a:Agent {status: $status})-[:MEMBER_OF]->(g:Group {name: $group})
                        RETURN count(a) as count
                    """, status=AgentStatus.READY.value, group=group_name)
                else:
                    result = await session.run("""
                        MATCH (a:Agent {status: $status})
                        RETURN count(a) as count
                    """, status=AgentStatus.READY.value)
                
                record = await result.single()
                return record["count"] if record else 0
                
        except Exception as e:
            logger.error(f"Failed to get ready agent count: {e}")
            return 0
    
    async def get_agent_status_distribution(self, group_name: Optional[str] = None) -> Dict[str, int]:
        """
        Get agent status distribution, optionally filtered by group.
        
        Args:
            group_name: Optional group filter
            
        Returns:
            Dictionary with status counts
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                if group_name:
                    result = await session.run("""
                        MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {name: $group})
                        RETURN a.status as status, count(a) as count
                    """, group=group_name)
                else:
                    result = await session.run("""
                        MATCH (a:Agent)
                        RETURN a.status as status, count(a) as count
                    """)
                
                distribution = {"ready": 0, "busy": 0, "offline": 0}
                
                async for record in result:
                    status = record["status"]
                    count = record["count"]
                    if status in distribution:
                        distribution[status] = count
                
                return distribution
                
        except Exception as e:
            logger.error(f"Failed to get agent status distribution: {e}")
            return {"ready": 0, "busy": 0, "offline": 0}


# Create global Neo4j agent manager instance
neo4j_agent_manager = Neo4jAgentManager()