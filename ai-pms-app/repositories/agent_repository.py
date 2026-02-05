# app/repositories/agent_repository.py
"""
Agent repository implementation with comprehensive business logic,
performance optimizations, and error handling.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import uuid
import logging

from .base import BaseRepository, with_error_handling, with_cache
from models.domain.agent import Agent, AgentCreate, AgentUpdate, AgentQuery, AgentStatus, AgentPermission
from core.event_bus import event_bus, EventType

logger = logging.getLogger(__name__)


class AgentRepository(BaseRepository[Agent, str]):
    """
    Repository for Agent entities with comprehensive business operations.
    Highest priority repository with full CRUD and business-specific methods.
    """
    
    def __init__(self, cache: Optional[Any] = None, enable_caching: bool = True):
        super().__init__(Agent, cache, enable_caching)
        self.event_bus = event_bus
    
    # CRUD Operations
    
    @with_error_handling()
    async def create_agent(self, agent_data: AgentCreate) -> Agent:
        """
        Create a new agent with comprehensive validation and event emission.
        
        Args:
            agent_data: Agent creation data
            
        Returns:
            Created agent instance
        """
        # Generate unique ID
        agent_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        # Create agent entity
        agent = Agent(
            id=agent_id,
            name=agent_data.name,
            erp_agent_id=agent_data.erp_agent_id,
            erp_type=agent_data.erp_type,
            group_names=agent_data.group_names,
            permissions=agent_data.permissions,
            metadata=agent_data.metadata,
            status=AgentStatus.OFFLINE,
            created_at=now,
            updated_at=now
        )
        
        # Save to database
        created_agent = await self.create(agent)
        
        # Create group memberships
        if agent_data.group_names:
            await self._create_group_memberships(agent_id, agent_data.group_names)
        
        # Emit creation event
        await self.event_bus.publish_agent_created(
            agent_id=agent_id,
            agent_name=agent_data.name,
            groups=agent_data.group_names,
            source="agent_repository"
        )
        
        logger.info(f"Created agent {agent_data.name} with ID {agent_id}")
        return created_agent
    
    @with_error_handling()
    async def update_agent(self, agent_id: str, updates: AgentUpdate) -> Optional[Agent]:
        """
        Update agent with validation, status change detection, and event emission.
        
        Args:
            agent_id: Agent identifier
            updates: Update data
            
        Returns:
            Updated agent or None if not found
        """
        # Get current agent for comparison
        current_agent = await self.find_by_id(agent_id)
        if not current_agent:
            logger.warning(f"Agent {agent_id} not found for update")
            return None
        
        # Prepare update data
        update_data = {}
        status_changed = False
        groups_changed = False
        
        if updates.name is not None:
            update_data['name'] = updates.name
        
        if updates.status is not None:
            update_data['status'] = updates.status.value
            status_changed = updates.status != current_agent.status
        
        if updates.current_task_id is not None:
            update_data['current_task_id'] = updates.current_task_id
        
        if updates.group_names is not None:
            update_data['group_names'] = updates.group_names
            groups_changed = set(updates.group_names) != set(current_agent.group_names)
        
        if updates.permissions is not None:
            update_data['permissions'] = [p.value for p in updates.permissions]
        
        if updates.metadata is not None:
            update_data['metadata'] = updates.metadata
        
        update_data['updated_at'] = datetime.utcnow().isoformat()
        
        # Update agent
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent:
            # Handle group membership changes
            if groups_changed and updates.group_names is not None:
                await self._update_group_memberships(agent_id, updates.group_names)
            
            # Emit status change event
            if status_changed:
                await self.event_bus.publish_status_change(
                    agent_id=agent_id,
                    agent_name=updated_agent.name,
                    previous_status=current_agent.status.value,
                    new_status=updates.status.value,
                    groups=updated_agent.group_names,
                    source="agent_repository"
                )
            
            logger.info(f"Updated agent {agent_id}")
        
        return updated_agent
    
    # Business-Specific Queries
    
    @with_error_handling()
    @with_cache(ttl=60)  # Cache for 1 minute
    async def find_ready_agents(self, group: Optional[str] = None, limit: int = 5) -> List[Agent]:
        """
        Find agents that are ready for task assignment.
        
        Args:
            group: Optional group filter
            limit: Maximum number of agents to return
            
        Returns:
            List of ready agents ordered by last activity
        """
        if group:
            query = """
                MATCH (a:Agent {status: $status})-[:MEMBER_OF]->(g:Group {name: $group})
                RETURN a
                ORDER BY a.last_active_at DESC
                LIMIT $limit
            """
            params = {"status": AgentStatus.READY.value, "group": group, "limit": limit}
        else:
            query = """
                MATCH (a:Agent {status: $status})
                RETURN a
                ORDER BY a.last_active_at DESC
                LIMIT $limit
            """
            params = {"status": AgentStatus.READY.value, "limit": limit}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    @with_error_handling()
    @with_cache(ttl=300)  # Cache for 5 minutes
    async def find_by_skill(self, skill: str, limit: int = 10) -> List[Agent]:
        """
        Find agents with specific skill/permission.
        
        Args:
            skill: Required skill/permission
            limit: Maximum number of agents
            
        Returns:
            List of agents with the specified skill
        """
        query = """
            MATCH (a:Agent)
            WHERE $skill IN a.permissions
            RETURN a
            ORDER BY a.last_active_at DESC
            LIMIT $limit
        """
        
        async with self._get_session() as session:
            result = await session.run(query, skill=skill, limit=limit)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    @with_error_handling()
    @with_cache(ttl=120)  # Cache for 2 minutes
    async def find_busy_agents(self) -> List[Agent]:
        """
        Find all agents that are currently busy.
        
        Returns:
            List of busy agents with their current tasks
        """
        query = """
            MATCH (a:Agent {status: $status})
            RETURN a
            ORDER BY a.last_active_at DESC
        """
        
        async with self._get_session() as session:
            result = await session.run(query, status=AgentStatus.BUSY.value)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    @with_error_handling()
    async def find_by_erp_id(self, erp_agent_id: str, erp_type: Optional[str] = None) -> Optional[Agent]:
        """
        Find agent by ERP system ID.
        
        Args:
            erp_agent_id: ERP agent identifier
            erp_type: Optional ERP type filter
            
        Returns:
            Agent instance or None if not found
        """
        if erp_type:
            query = """
                MATCH (a:Agent {erp_agent_id: $erp_agent_id, erp_type: $erp_type})
                RETURN a
            """
            params = {"erp_agent_id": erp_agent_id, "erp_type": erp_type}
        else:
            query = """
                MATCH (a:Agent {erp_agent_id: $erp_agent_id})
                RETURN a
            """
            params = {"erp_agent_id": erp_agent_id}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            record = await result.single()
            
            if record:
                agent_data = dict(record["a"])
                return self._validate_entity(agent_data)
            
            return None
    
    @with_error_handling()
    @with_cache(ttl=180)  # Cache for 3 minutes
    async def find_inactive_agents(self, hours: int = 24) -> List[Agent]:
        """
        Find agents that have been inactive for specified hours.
        
        Args:
            hours: Hours of inactivity threshold
            
        Returns:
            List of inactive agents
        """
        threshold_time = datetime.utcnow() - timedelta(hours=hours)
        
        query = """
            MATCH (a:Agent)
            WHERE a.last_active_at < $threshold_time OR a.last_active_at IS NULL
            RETURN a
            ORDER BY a.last_active_at ASC
        """
        
        async with self._get_session() as session:
            result = await session.run(query, threshold_time=threshold_time.isoformat())
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    # Status Management
    
    @with_error_handling()
    async def update_agent_status(
        self,
        agent_id: str,
        status: AgentStatus,
        current_task_id: Optional[str] = None
    ) -> bool:
        """
        Update agent status with event emission.
        
        Args:
            agent_id: Agent identifier
            status: New status
            current_task_id: Optional current task assignment
            
        Returns:
            True if successful
        """
        # Get current agent for event emission
        current_agent = await self.find_by_id(agent_id)
        if not current_agent:
            logger.warning(f"Agent {agent_id} not found for status update")
            return False
        
        # Prepare update data
        update_data = {
            "status": status.value,
            "last_active_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        if current_task_id is not None:
            update_data["current_task_id"] = current_task_id
        
        # Update agent
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent and current_agent.status != status:
            # Emit status change event
            await self.event_bus.publish_status_change(
                agent_id=agent_id,
                agent_name=updated_agent.name,
                previous_status=current_agent.status.value,
                new_status=status.value,
                groups=updated_agent.group_names,
                task_id=current_task_id,
                source="agent_repository"
            )
        
        return updated_agent is not None
    
    @with_error_handling()
    async def assign_agent_to_task(
        self,
        agent_id: str,
        task_id: str,
        priority: str = "medium"
    ) -> bool:
        """
        Assign task to agent and update status to busy.
        
        Args:
            agent_id: Agent identifier
            task_id: Task identifier
            priority: Task priority
            
        Returns:
            True if assignment successful
        """
        # Get agent information
        agent = await self.find_by_id(agent_id)
        if not agent:
            logger.warning(f"Agent {agent_id} not found for task assignment")
            return False
        
        # Update agent status and current task
        success = await self.update_agent_status(
            agent_id=agent_id,
            status=AgentStatus.BUSY,
            current_task_id=task_id
        )
        
        if success:
            # Emit task assignment event
            await self.event_bus.publish_task_assignment(
                agent_id=agent_id,
                agent_name=agent.name,
                task_id=task_id,
                priority=priority,
                groups=agent.group_names,
                source="agent_repository"
            )
            
            logger.info(f"Assigned task {task_id} to agent {agent_id}")
        
        return success
    
    @with_error_handling()
    async def complete_agent_task(self, agent_id: str) -> bool:
        """
        Complete agent's current task and set status to ready.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            True if completion successful
        """
        # Get agent information
        agent = await self.find_by_id(agent_id)
        if not agent:
            logger.warning(f"Agent {agent_id} not found for task completion")
            return False
        
        current_task_id = agent.current_task_id
        
        # Update agent status and clear current task
        success = await self.update_agent_status(
            agent_id=agent_id,
            status=AgentStatus.READY,
            current_task_id=None
        )
        
        if success and current_task_id:
            # Emit task completion event
            await self.event_bus.publish_task_completion(
                agent_id=agent_id,
                agent_name=agent.name,
                task_id=current_task_id,
                groups=agent.group_names,
                source="agent_repository"
            )
            
            logger.info(f"Completed task {current_task_id} for agent {agent_id}")
        
        return success
    
    # Group Management
    
    @with_error_handling()
    async def add_agent_to_group(self, agent_id: str, group_name: str) -> bool:
        """
        Add agent to group.
        
        Args:
            agent_id: Agent identifier
            group_name: Group name
            
        Returns:
            True if successful
        """
        # Get current agent
        agent = await self.find_by_id(agent_id)
        if not agent:
            return False
        
        # Check if already in group
        if group_name in agent.group_names:
            return True
        
        # Add group to agent's groups
        updated_groups = agent.group_names + [group_name]
        update_data = {"group_names": updated_groups}
        
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent:
            # Create group relationship
            await self.create_relationship(
                from_entity_id=agent_id,
                to_entity_id=group_name,
                relationship_type="MEMBER_OF"
            )
            
            logger.info(f"Added agent {agent_id} to group {group_name}")
        
        return updated_agent is not None
    
    @with_error_handling()
    async def remove_agent_from_group(self, agent_id: str, group_name: str) -> bool:
        """
        Remove agent from group.
        
        Args:
            agent_id: Agent identifier
            group_name: Group name
            
        Returns:
            True if successful
        """
        # Get current agent
        agent = await self.find_by_id(agent_id)
        if not agent:
            return False
        
        # Remove group from agent's groups
        if group_name not in agent.group_names:
            return True
        
        updated_groups = [g for g in agent.group_names if g != group_name]
        update_data = {"group_names": updated_groups}
        
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent:
            # Remove group relationship
            await self._remove_group_relationship(agent_id, group_name)
            
            logger.info(f"Removed agent {agent_id} from group {group_name}")
        
        return updated_agent is not None
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def get_agents_in_group(self, group_name: str) -> List[Agent]:
        """
        Get all agents in a specific group.
        
        Args:
            group_name: Group name
            
        Returns:
            List of agents in the group
        """
        query = """
            MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {name: $group_name})
            RETURN a
            ORDER BY a.name
        """
        
        async with self._get_session() as session:
            result = await session.run(query, group_name=group_name)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    # Analytics and Reporting
    
    @with_error_handling()
    @with_cache(ttl=600)  # Cache for 10 minutes
    async def get_agent_status_distribution(self, group_name: Optional[str] = None) -> Dict[str, int]:
        """
        Get agent status distribution.
        
        Args:
            group_name: Optional group filter
            
        Returns:
            Dictionary with status counts
        """
        if group_name:
            query = """
                MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {name: $group})
                RETURN a.status as status, count(a) as count
            """
            params = {"group": group_name}
        else:
            query = """
                MATCH (a:Agent)
                RETURN a.status as status, count(a) as count
            """
            params = {}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            distribution = {status.value: 0 for status in AgentStatus}
            
            async for record in result:
                status = record["status"]
                count = record["count"]
                if status in distribution:
                    distribution[status] = count
            
            return distribution
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def get_ready_agent_count(self, group_name: Optional[str] = None) -> int:
        """
        Get count of ready agents.
        
        Args:
            group_name: Optional group filter
            
        Returns:
            Number of ready agents
        """
        if group_name:
            query = """
                MATCH (a:Agent {status: $status})-[:MEMBER_OF]->(g:Group {name: $group})
                RETURN count(a) as count
            """
            params = {"status": AgentStatus.READY.value, "group": group_name}
        else:
            query = """
                MATCH (a:Agent {status: $status})
                RETURN count(a) as count
            """
            params = {"status": AgentStatus.READY.value}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            record = await result.single()
            return record["count"] if record else 0
    
    # Helper Methods
    
    async def _create_group_memberships(self, agent_id: str, group_names: List[str]) -> None:
        """Create group membership relationships"""
        for group_name in group_names:
            await self.create_relationship(
                from_entity_id=agent_id,
                to_entity_id=group_name,
                relationship_type="MEMBER_OF"
            )
    
    async def _update_group_memberships(self, agent_id: str, new_groups: List[str]) -> None:
        """Update group membership relationships"""
        # Get current groups
        current_agent = await self.find_by_id(agent_id)
        if not current_agent:
            return
        
        current_groups = set(current_agent.group_names)
        new_groups_set = set(new_groups)
        
        # Add new groups
        for group in new_groups_set - current_groups:
            await self.create_relationship(
                from_entity_id=agent_id,
                to_entity_id=group,
                relationship_type="MEMBER_OF"
            )
        
        # Remove old groups
        for group in current_groups - new_groups_set:
            await self._remove_group_relationship(agent_id, group)
    
    async def _remove_group_relationship(self, agent_id: str, group_name: str) -> None:
        """Remove group membership relationship"""
        query = """
            MATCH (a:Agent {id: $agent_id})-[r:MEMBER_OF]->(g:Group {name: $group_name})
            DELETE r
        """
        
        async with self._get_session() as session:
            await session.run(query, agent_id=agent_id, group_name=group_name)