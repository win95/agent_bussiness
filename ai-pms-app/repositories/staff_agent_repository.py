# app/repositories/staff_agent_repository.py
"""
Staff agent repository implementation with department-specific business logic,
performance tracking, and shift management.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import uuid
import logging

from .base import BaseRepository, with_error_handling, with_cache
from models.domain.staff_agent import (
    StaffAgent, StaffAgentCreate, StaffAgentUpdate, StaffAgentQuery,
    StaffAgentStatus, Department, StaffRole, SkillLevel
)
from core.event_bus import event_bus, EventType

logger = logging.getLogger(__name__)


class StaffAgentRepository(BaseRepository[StaffAgent, str]):
    """
    Repository for StaffAgent entities with department-specific operations,
    shift management, and performance tracking.
    """
    
    def __init__(self, cache: Optional[Any] = None, enable_caching: bool = True):
        super().__init__(StaffAgent, cache, enable_caching)
        self.event_bus = event_bus
    
    # CRUD Operations
    
    @with_error_handling()
    async def create_staff_agent(self, agent_data: StaffAgentCreate) -> StaffAgent:
        """
        Create a new staff agent with department assignment and validation.
        
        Args:
            agent_data: Staff agent creation data
            
        Returns:
            Created staff agent instance
        """
        # Generate unique ID
        agent_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        # Check for duplicate employee ID
        existing = await self.find_by_employee_id(agent_data.employee_id)
        if existing:
            raise ValueError(f"Employee ID {agent_data.employee_id} already exists")
        
        # Create staff agent entity
        agent = StaffAgent(
            id=agent_id,
            employee_id=agent_data.employee_id,
            first_name=agent_data.first_name,
            last_name=agent_data.last_name,
            email=agent_data.email,
            phone=agent_data.phone,
            department=agent_data.department,
            role=agent_data.role,
            supervisor_id=agent_data.supervisor_id,
            shift_start=agent_data.shift_start,
            shift_end=agent_data.shift_end,
            skills=agent_data.skills,
            certifications=agent_data.certifications,
            permissions=agent_data.permissions,
            hire_date=agent_data.hire_date,
            metadata=agent_data.metadata,
            status=StaffAgentStatus.OFFLINE,
            created_at=now,
            updated_at=now
        )
        
        # Save to database
        created_agent = await self.create(agent)
        
        # Create department relationship
        await self.create_relationship(
            from_entity_id=agent_id,
            to_entity_id=agent_data.department.value,
            relationship_type="WORKS_IN"
        )
        
        # Create supervisor relationship if applicable
        if agent_data.supervisor_id:
            await self.create_relationship(
                from_entity_id=agent_id,
                to_entity_id=agent_data.supervisor_id,
                relationship_type="REPORTS_TO"
            )
        
        # Emit creation event
        await self.event_bus.publish_staff_agent_created(
            agent_id=agent_id,
            employee_id=agent_data.employee_id,
            name=created_agent.full_name,
            department=agent_data.department.value,
            role=agent_data.role.value,
            source="staff_agent_repository"
        )
        
        logger.info(f"Created staff agent {created_agent.full_name} ({agent_data.employee_id})")
        return created_agent
    
    @with_error_handling()
    async def update_staff_agent(self, agent_id: str, updates: StaffAgentUpdate) -> Optional[StaffAgent]:
        """
        Update staff agent with department change handling and performance updates.
        
        Args:
            agent_id: Staff agent identifier
            updates: Update data
            
        Returns:
            Updated staff agent or None if not found
        """
        # Get current agent for comparison
        current_agent = await self.find_by_id(agent_id)
        if not current_agent:
            logger.warning(f"Staff agent {agent_id} not found for update")
            return None
        
        # Prepare update data
        update_data = {}
        status_changed = False
        department_changed = False
        supervisor_changed = False
        
        if updates.first_name is not None:
            update_data['first_name'] = updates.first_name
        
        if updates.last_name is not None:
            update_data['last_name'] = updates.last_name
        
        if updates.email is not None:
            update_data['email'] = updates.email
        
        if updates.phone is not None:
            update_data['phone'] = updates.phone
        
        if updates.department is not None:
            update_data['department'] = updates.department.value
            department_changed = updates.department != current_agent.department
        
        if updates.role is not None:
            update_data['role'] = updates.role.value
        
        if updates.supervisor_id is not None:
            update_data['supervisor_id'] = updates.supervisor_id
            supervisor_changed = updates.supervisor_id != current_agent.supervisor_id
        
        if updates.status is not None:
            update_data['status'] = updates.status.value
            status_changed = updates.status != current_agent.status
        
        if updates.current_task_id is not None:
            update_data['current_task_id'] = updates.current_task_id
        
        if updates.shift_start is not None:
            update_data['shift_start'] = updates.shift_start
        
        if updates.shift_end is not None:
            update_data['shift_end'] = updates.shift_end
        
        if updates.skills is not None:
            update_data['skills'] = {
                skill: level.value if hasattr(level, 'value') else level
                for skill, level in updates.skills.items()
            }
        
        if updates.certifications is not None:
            update_data['certifications'] = updates.certifications
        
        if updates.training_completed is not None:
            update_data['training_completed'] = updates.training_completed
        
        if updates.permissions is not None:
            update_data['permissions'] = updates.permissions
        
        if updates.system_access_level is not None:
            update_data['system_access_level'] = updates.system_access_level
        
        if updates.customer_satisfaction_score is not None:
            update_data['customer_satisfaction_score'] = updates.customer_satisfaction_score
        
        if updates.metadata is not None:
            update_data['metadata'] = updates.metadata
        
        update_data['updated_at'] = datetime.utcnow().isoformat()
        
        # Update agent
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent:
            # Handle department change
            if department_changed and updates.department is not None:
                await self._update_department_relationship(agent_id, updates.department.value)
            
            # Handle supervisor change
            if supervisor_changed and updates.supervisor_id is not None:
                await self._update_supervisor_relationship(agent_id, updates.supervisor_id)
            
            # Emit status change event
            if status_changed:
                await self.event_bus.publish_staff_status_change(
                    agent_id=agent_id,
                    agent_name=updated_agent.full_name,
                    previous_status=current_agent.status.value,
                    new_status=updates.status.value,
                    department=updated_agent.department.value,
                    source="staff_agent_repository"
                )
            
            logger.info(f"Updated staff agent {agent_id}")
        
        return updated_agent
    
    # Business-Specific Queries
    
    @with_error_handling()
    @with_cache(ttl=60)  # Cache for 1 minute
    async def find_staff_by_department(
        self, 
        department: Department, 
        status: Optional[StaffAgentStatus] = None,
        limit: int = 20
    ) -> List[StaffAgent]:
        """
        Find staff agents by department with optional status filter.
        
        Args:
            department: Department to filter by
            status: Optional status filter
            limit: Maximum number of results
            
        Returns:
            List of staff agents in the department
        """
        if status:
            query = """
                MATCH (a:StaffAgent {department: $department, status: $status})
                RETURN a
                ORDER BY a.last_name, a.first_name
                LIMIT $limit
            """
            params = {
                "department": department.value,
                "status": status.value,
                "limit": limit
            }
        else:
            query = """
                MATCH (a:StaffAgent {department: $department})
                RETURN a
                ORDER BY a.last_name, a.first_name
                LIMIT $limit
            """
            params = {"department": department.value, "limit": limit}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    @with_error_handling()
    @with_cache(ttl=60)
    async def find_staff_on_shift(
        self, 
        department: Optional[Department] = None,
        limit: int = 20
    ) -> List[StaffAgent]:
        """
        Find staff agents currently on shift.
        
        Args:
            department: Optional department filter
            limit: Maximum number of results
            
        Returns:
            List of staff agents on shift
        """
        now = datetime.utcnow().time()
        
        if department:
            query = """
                MATCH (a:StaffAgent {department: $department})
                WHERE a.shift_start IS NOT NULL AND a.shift_end IS NOT NULL
                RETURN a
                ORDER BY a.last_name, a.first_name
                LIMIT $limit
            """
            params = {"department": department.value, "limit": limit}
        else:
            query = """
                MATCH (a:StaffAgent)
                WHERE a.shift_start IS NOT NULL AND a.shift_end IS NOT NULL
                RETURN a
                ORDER BY a.last_name, a.first_name
                LIMIT $limit
            """
            params = {"limit": limit}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                
                # Check if actually on shift
                if agent.is_on_shift:
                    agents.append(agent)
            
            return agents
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def find_staff_by_skill(self, skill: str, level: Optional[SkillLevel] = None) -> List[StaffAgent]:
        """
        Find staff agents with specific skill.
        
        Args:
            skill: Required skill
            level: Optional minimum skill level
            
        Returns:
            List of staff agents with the specified skill
        """
        if level:
            query = """
                MATCH (a:StaffAgent)
                WHERE a.skills[$skill] = $level
                RETURN a
                ORDER BY a.last_name, a.first_name
            """
            params = {"skill": skill, "level": level.value}
        else:
            query = """
                MATCH (a:StaffAgent)
                WHERE $skill IN keys(a.skills)
                RETURN a
                ORDER BY a.last_name, a.first_name
            """
            params = {"skill": skill}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    @with_error_handling()
    async def find_by_employee_id(self, employee_id: str) -> Optional[StaffAgent]:
        """
        Find staff agent by employee ID.
        
        Args:
            employee_id: Employee ID
            
        Returns:
            Staff agent instance or None if not found
        """
        query = """
            MATCH (a:StaffAgent {employee_id: $employee_id})
            RETURN a
        """
        
        async with self._get_session() as session:
            result = await session.run(query, employee_id=employee_id)
            record = await result.single()
            
            if record:
                agent_data = dict(record["a"])
                return self._validate_entity(agent_data)
            
            return None
    
    @with_error_handling()
    @with_cache(ttl=180)
    async def find_supervisor_staff(self, supervisor_id: str) -> List[StaffAgent]:
        """
        Find staff agents reporting to a specific supervisor.
        
        Args:
            supervisor_id: Supervisor agent ID
            
        Returns:
            List of staff agents reporting to the supervisor
        """
        query = """
            MATCH (a:StaffAgent {supervisor_id: $supervisor_id})
            RETURN a
            ORDER BY a.last_name, a.first_name
        """
        
        async with self._get_session() as session:
            result = await session.run(query, supervisor_id=supervisor_id)
            agents = []
            
            async for record in result:
                agent_data = dict(record["a"])
                agent = self._validate_entity(agent_data)
                agents.append(agent)
            
            return agents
    
    # Performance and Task Management
    
    @with_error_handling()
    async def update_agent_status(
        self,
        agent_id: str,
        status: StaffAgentStatus,
        current_task_id: Optional[str] = None
    ) -> bool:
        """
        Update staff agent status with event emission.
        
        Args:
            agent_id: Staff agent identifier
            status: New status
            current_task_id: Optional current task assignment
            
        Returns:
            True if successful
        """
        # Get current agent for event emission
        current_agent = await self.find_by_id(agent_id)
        if not current_agent:
            logger.warning(f"Staff agent {agent_id} not found for status update")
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
            await self.event_bus.publish_staff_status_change(
                agent_id=agent_id,
                agent_name=updated_agent.full_name,
                previous_status=current_agent.status.value,
                new_status=status.value,
                department=updated_agent.department.value,
                task_id=current_task_id,
                source="staff_agent_repository"
            )
        
        return updated_agent is not None
    
    @with_error_handling()
    async def complete_staff_task(
        self, 
        agent_id: str, 
        task_duration: Optional[float] = None,
        satisfaction_score: Optional[float] = None
    ) -> bool:
        """
        Complete staff agent's current task and update performance metrics.
        
        Args:
            agent_id: Staff agent identifier
            task_duration: Task duration in minutes
            satisfaction_score: Customer satisfaction score
            
        Returns:
            True if completion successful
        """
        # Get agent information
        agent = await self.find_by_id(agent_id)
        if not agent:
            logger.warning(f"Staff agent {agent_id} not found for task completion")
            return False
        
        current_task_id = agent.current_task_id
        
        # Prepare performance updates
        update_data = {
            "status": StaffAgentStatus.READY.value,
            "current_task_id": None,
            "last_active_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "tasks_completed_today": agent.tasks_completed_today + 1,
            "tasks_completed_week": agent.tasks_completed_week + 1
        }
        
        # Update average task duration
        if task_duration is not None:
            if agent.average_task_duration is None:
                update_data["average_task_duration"] = task_duration
            else:
                # Calculate rolling average
                new_avg = (agent.average_task_duration + task_duration) / 2
                update_data["average_task_duration"] = new_avg
        
        # Update satisfaction score
        if satisfaction_score is not None:
            if agent.customer_satisfaction_score is None:
                update_data["customer_satisfaction_score"] = satisfaction_score
            else:
                # Calculate rolling average
                new_score = (agent.customer_satisfaction_score + satisfaction_score) / 2
                update_data["customer_satisfaction_score"] = new_score
        
        # Update agent
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent and current_task_id:
            # Emit task completion event
            await self.event_bus.publish_staff_task_completed(
                agent_id=agent_id,
                agent_name=agent.full_name,
                task_id=current_task_id,
                department=agent.department.value,
                task_duration=task_duration,
                satisfaction_score=satisfaction_score,
                source="staff_agent_repository"
            )
            
            logger.info(f"Completed task {current_task_id} for staff agent {agent_id}")
        
        return updated_agent is not None
    
    @with_error_handling()
    async def add_skill(self, agent_id: str, skill: str, level: SkillLevel) -> bool:
        """
        Add or update skill for staff agent.
        
        Args:
            agent_id: Staff agent identifier
            skill: Skill name
            level: Skill level
            
        Returns:
            True if successful
        """
        agent = await self.find_by_id(agent_id)
        if not agent:
            return False
        
        # Update skills
        updated_skills = agent.skills.copy()
        updated_skills[skill] = level
        
        update_data = {
            "skills": {skill: level.value for skill, level in updated_skills.items()},
            "updated_at": datetime.utcnow().isoformat()
        }
        
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent:
            logger.info(f"Added skill {skill} ({level.value}) to staff agent {agent_id}")
        
        return updated_agent is not None
    
    @with_error_handling()
    async def add_certification(self, agent_id: str, certification: str) -> bool:
        """
        Add certification to staff agent.
        
        Args:
            agent_id: Staff agent identifier
            certification: Certification name
            
        Returns:
            True if successful
        """
        agent = await self.find_by_id(agent_id)
        if not agent:
            return False
        
        # Check if already certified
        if certification in agent.certifications:
            return True
        
        # Add certification
        updated_certifications = agent.certifications + [certification]
        update_data = {
            "certifications": updated_certifications,
            "updated_at": datetime.utcnow().isoformat()
        }
        
        updated_agent = await self.update(agent_id, update_data)
        
        if updated_agent:
            logger.info(f"Added certification {certification} to staff agent {agent_id}")
        
        return updated_agent is not None
    
    # Analytics and Reporting
    
    @with_error_handling()
    @with_cache(ttl=600)  # Cache for 10 minutes
    async def get_department_performance(self, department: Department) -> Dict[str, Any]:
        """
        Get performance metrics for a department.
        
        Args:
            department: Department to analyze
            
        Returns:
            Dictionary with department performance metrics
        """
        query = """
            MATCH (a:StaffAgent {department: $department})
            RETURN 
                count(a) as total_staff,
                count(CASE WHEN a.status = 'ready' THEN 1 END) as ready_count,
                count(CASE WHEN a.status = 'busy' THEN 1 END) as busy_count,
                avg(a.customer_satisfaction_score) as avg_satisfaction,
                avg(a.average_task_duration) as avg_task_duration,
                sum(a.tasks_completed_today) as tasks_today,
                sum(a.tasks_completed_week) as tasks_week
        """
        
        async with self._get_session() as session:
            result = await session.run(query, department=department.value)
            record = await result.single()
            
            if record:
                return {
                    "department": department.value,
                    "total_staff": record["total_staff"],
                    "ready_count": record["ready_count"],
                    "busy_count": record["busy_count"],
                    "offline_count": record["total_staff"] - record["ready_count"] - record["busy_count"],
                    "avg_satisfaction": float(record["avg_satisfaction"]) if record["avg_satisfaction"] else None,
                    "avg_task_duration": float(record["avg_task_duration"]) if record["avg_task_duration"] else None,
                    "tasks_completed_today": record["tasks_today"],
                    "tasks_completed_week": record["tasks_week"]
                }
            
            return {"department": department.value, "total_staff": 0}
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def get_staff_status_distribution(self, department: Optional[Department] = None) -> Dict[str, int]:
        """
        Get staff status distribution.
        
        Args:
            department: Optional department filter
            
        Returns:
            Dictionary with status counts
        """
        if department:
            query = """
                MATCH (a:StaffAgent {department: $department})
                RETURN a.status as status, count(a) as count
            """
            params = {"department": department.value}
        else:
            query = """
                MATCH (a:StaffAgent)
                RETURN a.status as status, count(a) as count
            """
            params = {}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            distribution = {status.value: 0 for status in StaffAgentStatus}
            
            async for record in result:
                status = record["status"]
                count = record["count"]
                if status in distribution:
                    distribution[status] = count
            
            return distribution
    
    # Helper Methods
    
    async def _update_department_relationship(self, agent_id: str, new_department: str) -> None:
        """Update department relationship"""
        # Remove old department relationship
        query = """
            MATCH (a:StaffAgent {id: $agent_id})-[r:WORKS_IN]->(d:Department)
            DELETE r
        """
        
        async with self._get_session() as session:
            await session.run(query, agent_id=agent_id)
        
        # Create new department relationship
        await self.create_relationship(
            from_entity_id=agent_id,
            to_entity_id=new_department,
            relationship_type="WORKS_IN"
        )
    
    async def _update_supervisor_relationship(self, agent_id: str, new_supervisor_id: str) -> None:
        """Update supervisor relationship"""
        # Remove old supervisor relationship
        query = """
            MATCH (a:StaffAgent {id: $agent_id})-[r:REPORTS_TO]->(s:StaffAgent)
            DELETE r
        """
        
        async with self._get_session() as session:
            await session.run(query, agent_id=agent_id)
        
        # Create new supervisor relationship
        await self.create_relationship(
            from_entity_id=agent_id,
            to_entity_id=new_supervisor_id,
            relationship_type="REPORTS_TO"
        )