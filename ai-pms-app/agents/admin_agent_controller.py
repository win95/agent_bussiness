# app/agents/admin_agent_controller.py
"""
Admin Agent Controller - AI Agent with Full System Permissions and Skills
Comprehensive agent lifecycle management with admin capabilities
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta, timezone
import uuid

from models.domain.agent import Agent, AgentCreate, AgentUpdate, AgentStatus, AgentPermission
from models.domain.staff_agent import StaffAgent, StaffAgentCreate, StaffAgentUpdate, StaffRole
from repositories.agent_repository import AgentRepository
from repositories.staff_agent_repository import StaffAgentRepository
from agent_skills.agent_skills_manager import agent_skills_manager
from agent_skills.skill_definitions import SkillLevel, SkillCategory, skill_library
from core.neo4j_ogm import neo4j_ogm_manager as neo4j_manager
from core.event_bus import event_bus

logger = logging.getLogger(__name__)


class AdminAgentController:
    """
    Comprehensive admin agent controller with full system permissions and skills management.
    Provides agent lifecycle management, bulk operations, and emergency override capabilities.
    """

    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.agent_repository = AgentRepository()
        self.staff_agent_repository = StaffAgentRepository()
        self.skills_manager = agent_skills_manager
        self.skill_library = skill_library

    # ==================== ADMIN AGENT CREATION ====================

    async def create_admin_agent(
        self,
        name: str,
        email: Optional[str] = None,
        department_codes: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Create admin agent with full permissions and all skills.
        This is the ultimate system administrator agent.
        """
        try:
            admin_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc)

            # Prepare admin metadata
            admin_metadata = metadata or {}
            admin_metadata.update({
                "agent_type": "admin",
                "access_level": "full_system_admin",
                "created_by": "admin_controller",
                "auto_skills_assigned": True,
                "emergency_override": True,
                "system_config_access": True,
            })

            # Create base agent with maximum permissions
            agent_create = AgentCreate(
                name=name,
                group_names=department_codes or ["admin", "management", "system"],
                permissions=list(AgentPermission),  # All permissions
                metadata=admin_metadata,
            )

            # Create the agent
            agent = await self.agent_repository.create_agent(agent_create)

            # Assign all available skills at EXPERT level
            await self._assign_all_admin_skills(agent.id)

            # Create admin-specific records
            await self._create_admin_profile(agent.id, email)

            # Log admin creation
            await event_bus.publish_agent_created(
                agent_id=agent.id,
                agent_name=agent.name,
                groups=agent.group_names,
                source="admin_controller"
            )

            logger.info(f"Created admin agent {name} with ID {agent.id}")

            return {
                "success": True,
                "agent_id": agent.id,
                "agent": agent.model_dump(),
                "skills_count": len(self.skill_library.skills),
                "permissions": [p.value for p in AgentPermission],
                "created_at": now.isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to create admin agent: {e}")
            return {"success": False, "error": str(e)}

    async def create_agent(
        self,
        name: str,
        department_codes: List[str],
        permissions: List[AgentPermission] = None,
        staff_details: Optional[Dict[str, Any]] = None,
        skills: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Create regular agent with specified permissions and skills.
        Admin can create any type of agent with any level of access.
        """
        try:
            agent_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc)

            # Default permissions for agents
            if permissions is None:
                permissions = [AgentPermission.READ, AgentPermission.WRITE]

            # Create agent metadata
            metadata = {
                "agent_type": "regular",
                "created_by_admin": True,
                "created_at": now.isoformat(),
            }

            # Create base agent
            agent_create = AgentCreate(
                name=name,
                group_names=department_codes,
                permissions=permissions,
                metadata=metadata,
            )

            agent = await self.agent_repository.create_agent(agent_create)

            # Create staff agent if staff details provided
            staff_agent = None
            if staff_details:
                staff_create = StaffAgentCreate(
                    agent_id=agent.id,
                    employee_id=staff_details.get("employee_id", f"EMP{agent_id[:8].upper()}"),
                    department=department_codes[0] if department_codes else "general",
                    role=staff_details.get("role", StaffRole.AGENT),
                    email=staff_details.get("email"),
                    phone=staff_details.get("phone"),
                    hire_date=staff_details.get("hire_date", now.date()),
                )
                staff_agent = await self.staff_agent_repository.create_staff_agent(staff_create)

            # Assign requested skills
            if skills:
                for skill_id in skills:
                    await self.skills_manager.assign_skill_to_agent(
                        agent_id=agent.id,
                        skill_id=skill_id,
                        level=SkillLevel.INTERMEDIATE,
                        certified=True
                    )

            # Log creation
            await event_bus.publish_agent_created(
                agent_id=agent.id,
                agent_name=agent.name,
                groups=agent.group_names,
                source="admin_controller"
            )

            logger.info(f"Created agent {name} with ID {agent.id}")

            return {
                "success": True,
                "agent_id": agent.id,
                "agent": agent.model_dump(),
                "staff_agent": staff_agent.model_dump() if staff_agent else None,
                "assigned_skills": skills or [],
                "created_at": now.isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to create agent: {e}")
            return {"success": False, "error": str(e)}

    # ==================== AGENT UPDATE OPERATIONS ====================

    async def update_agent(
        self,
        agent_id: str,
        name: Optional[str] = None,
        permissions: Optional[List[AgentPermission]] = None,
        status: Optional[AgentStatus] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Update agent with admin override capabilities."""
        try:
            # Prepare update data
            update_data = {}
            if name is not None:
                update_data["name"] = name
            if permissions is not None:
                update_data["permissions"] = [p.value for p in permissions]
            if status is not None:
                update_data["status"] = status.value
            if metadata is not None:
                update_data["metadata"] = metadata

            agent_update = AgentUpdate(**update_data)
            updated_agent = await self.agent_repository.update_agent(agent_id, agent_update)

            if not updated_agent:
                return {"success": False, "error": f"Agent {agent_id} not found"}

            logger.info(f"Updated agent {agent_id}")
            return {
                "success": True,
                "agent_id": agent_id,
                "updated_fields": list(update_data.keys()),
                "agent": updated_agent.model_dump(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to update agent {agent_id}: {e}")
            return {"success": False, "error": str(e)}

    async def suspend_agent(self, agent_id: str, reason: str = "") -> Dict[str, Any]:
        """Suspend agent with admin authority."""
        return await self.update_agent(
            agent_id=agent_id,
            status=AgentStatus.OFFLINE,
            metadata={"suspended_by_admin": True, "suspension_reason": reason}
        )

    async def reactivate_agent(self, agent_id: str) -> Dict[str, Any]:
        """Reactivate suspended agent."""
        return await self.update_agent(
            agent_id=agent_id,
            status=AgentStatus.READY,
            metadata={"reactivated_by_admin": True}
        )

    # ==================== SKILLS MANAGEMENT ====================

    async def assign_all_skills_to_agent(self, agent_id: str, level: SkillLevel = SkillLevel.EXPERT) -> Dict[str, Any]:
        """
        Assign all available skills to an agent at specified level.
        Admin can grant comprehensive skill sets instantly.
        """
        try:
            assigned_skills = []
            errors = []

            for skill_id, skill_def in self.skill_library.skills.items():
                try:
                    result = await self.skills_manager.assign_skill_to_agent(
                        agent_id=agent_id,
                        skill_id=skill_id,
                        level=level,
                        certified=True,  # Admin grants certification
                        valid_until=datetime.now(timezone.utc) + timedelta(days=365 * 10)  # 10 years
                    )
                    if result["success"]:
                        assigned_skills.append(skill_id)
                    else:
                        errors.append(f"Failed to assign {skill_id}: {result.get('error', 'Unknown error')}")
                except Exception as e:
                    errors.append(f"Error assigning {skill_id}: {str(e)}")

            logger.info(f"Assigned {len(assigned_skills)} skills to agent {agent_id}")

            return {
                "success": True,
                "agent_id": agent_id,
                "assigned_skills_count": len(assigned_skills),
                "assigned_skills": assigned_skills,
                "errors": errors,
                "skill_level": level.value,
                "certified": True,
                "valid_until": (datetime.now(timezone.utc) + timedelta(days=365 * 10)).isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to assign all skills to agent {agent_id}: {e}")
            return {"success": False, "error": str(e)}

    async def set_agent_permissions(self, agent_id: str, permissions: List[AgentPermission]) -> Dict[str, Any]:
        """Set specific permissions for an agent."""
        return await self.update_agent(
            agent_id=agent_id,
            permissions=permissions
        )

    # ==================== BULK OPERATIONS ====================

    async def bulk_create_agents(
        self,
        agents_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Create multiple agents in a single operation.
        Each agent data dict follows create_agent() parameters.
        """
        try:
            created_agents = []
            errors = []

            for i, agent_data in enumerate(agents_data):
                try:
                    result = await self.create_agent(**agent_data)
                    if result["success"]:
                        created_agents.append(result)
                    else:
                        errors.append({
                            "index": i,
                            "agent_data": agent_data,
                            "error": result.get("error", "Unknown error")
                        })
                except Exception as e:
                    errors.append({
                        "index": i,
                        "agent_data": agent_data,
                        "error": str(e)
                    })

            logger.info(f"Bulk created {len(created_agents)} agents, {len(errors)} failed")

            return {
                "success": True,
                "total_requested": len(agents_data),
                "created_count": len(created_agents),
                "failed_count": len(errors),
                "created_agents": created_agents,
                "errors": errors,
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            logger.error(f"Bulk agent creation failed: {e}")
            return {"success": False, "error": str(e)}

    async def bulk_update_agents(
        self,
        updates: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Update multiple agents in a single operation.
        Each update dict contains agent_id and update fields.
        """
        try:
            updated_agents = []
            errors = []

            for i, update_data in enumerate(updates):
                try:
                    agent_id = update_data.pop("agent_id")
                    result = await self.update_agent(agent_id=agent_id, **update_data)
                    if result["success"]:
                        updated_agents.append(result)
                    else:
                        errors.append({
                            "index": i,
                            "agent_id": agent_id,
                            "error": result.get("error", "Unknown error")
                        })
                except Exception as e:
                    errors.append({
                        "index": i,
                        "update_data": update_data,
                        "error": str(e)
                    })

            logger.info(f"Bulk updated {len(updated_agents)} agents, {len(errors)} failed")

            return {
                "success": True,
                "total_requested": len(updates),
                "updated_count": len(updated_agents),
                "failed_count": len(errors),
                "updated_agents": updated_agents,
                "errors": errors,
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            logger.error(f"Bulk agent update failed: {e}")
            return {"success": False, "error": str(e)}

    # ==================== AGENT QUERY OPERATIONS ====================

    async def get_all_agents(
        self,
        status: Optional[AgentStatus] = None,
        group_names: Optional[List[str]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get all agents with filtering options."""
        try:
            # Build query parameters
            query_params = {"limit": limit, "offset": offset}
            if status:
                query_params["status"] = status.value
            if group_names:
                query_params["group_names"] = group_names

            # Get agents from repository
            agents = await self.agent_repository.find_many(query_params)
            total_count = await self.agent_repository.count(query_params)

            return {
                "success": True,
                "agents": [agent.model_dump() for agent in agents],
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "filters": {
                    "status": status.value if status else None,
                    "group_names": group_names
                }
            }

        except Exception as e:
            logger.error(f"Failed to get agents: {e}")
            return {"success": False, "error": str(e)}

    async def get_agent_details(self, agent_id: str) -> Dict[str, Any]:
        """Get comprehensive agent details including skills and profile."""
        try:
            # Get basic agent info
            agent = await self.agent_repository.find_by_id(agent_id)
            if not agent:
                return {"success": False, "error": f"Agent {agent_id} not found"}

            # Get skills
            agent_skills = await self.skills_manager.get_agent_skills(agent_id)

            # Get workload
            workload = await self.skills_manager.calculate_agent_workload(agent_id)

            # Get availability
            availability = await self.skills_manager.get_agent_availability(agent_id)

            # Get performance
            performance = await self.skills_manager.get_agent_performance_summary(agent_id)

            # Get complete profile
            profile = await self.skills_manager.get_agent_complete_profile(agent_id)

            return {
                "success": True,
                "agent": agent.model_dump(),
                "agent_skills": agent_skills,
                "workload": workload,
                "availability": availability,
                "performance": performance,
                "complete_profile": profile,
            }

        except Exception as e:
            logger.error(f"Failed to get agent details for {agent_id}: {e}")
            return {"success": False, "error": str(e)}

    # ==================== PRIVATE HELPER METHODS ====================

    async def _assign_all_admin_skills(self, agent_id: str) -> None:
        """Assign all available skills to admin agent at EXPERT level."""
        for skill_id, skill_def in self.skill_library.skills.items():
            await self.skills_manager.assign_skill_to_agent(
                agent_id=agent_id,
                skill_id=skill_id,
                level=SkillLevel.EXPERT,
                certified=True,
                valid_until=datetime.now(timezone.utc) + timedelta(days=365 * 20)  # 20 years
            )

    async def _create_admin_profile(self, agent_id: str, email: Optional[str] = None) -> None:
        """Create admin-specific profile record."""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run(
                    """
                    MATCH (a:Agent {id: $agent_id})
                    CREATE (a)-[:HAS_ADMIN_PROFILE]->(admin:AdminProfile {
                        profile_id: $profile_id,
                        agent_id: $agent_id,
                        email: $email,
                        access_level: $access_level,
                        emergency_override: $emergency_override,
                        system_config_access: $system_config_access,
                        created_at: $created_at
                    })
                """,
                    agent_id=agent_id,
                    profile_id=str(uuid.uuid4()),
                    email=email,
                    access_level="full_system_admin",
                    emergency_override=True,
                    system_config_access=True,
                    created_at=datetime.now(timezone.utc),
                )
        except Exception as e:
            logger.error(f"Failed to create admin profile for {agent_id}: {e}")


# Global admin controller instance
admin_agent_controller = AdminAgentController()