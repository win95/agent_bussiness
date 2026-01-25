# app/agents/staff_agent_manager.py
"""
Staff Agent Manager - Bridge between staff models and existing agent management system.
Provides intelligent task assignment with schedule awareness and real-time status tracking.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import uuid

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas_staff import (
    StaffNodeFactory, StaffRelationshipFactory,
    StaffTaskStatus, StaffAvailabilityStatus, StaffDepartment
)
from core.event_bus import event_bus, EventType
from .neo4j_agent_manager import neo4j_agent_manager

logger = logging.getLogger(__name__)

class StaffAgentManager:
    """Bridge between staff management and agent system with intelligent task assignment"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.event_bus = event_bus
        self.agent_manager = neo4j_agent_manager
    
    async def create_staff_agent(self, employee_data: Dict[str, Any]) -> str:
        """
        Create staff member as agent in Neo4j with department group membership
        """
        employee_id = employee_data["employee_id"]
        department = employee_data["department"]
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # 1. Create StaffEmployee node
                staff_node = StaffNodeFactory.create_staff_employee(employee_data)
                await session.run("""
                    CREATE (s:StaffEmployee $properties)
                """, properties=staff_node["properties"])
                
                # 2. Create corresponding Agent node for workflow integration
                agent_id = await self.agent_manager.create_agent(
                    erp_agent_id=employee_id,
                    erp_type="staff_management",
                    name=employee_data["name"],
                    group_names=[department, "staff"],
                    permissions=["staff_tasks", "schedule_management"],
                    status="available"
                )
                
                # 3. Link staff to agent
                await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    MATCH (a:Agent {erp_agent_id: $employee_id})
                    MERGE (s)-[:CORRESPONDS_TO_AGENT]->(a)
                """, employee_id=employee_id)
                
                # 4. Create department relationship
                await session.run("""
                    MERGE (d:Department {name: $department})
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    MERGE (s)-[:MEMBER_OF_DEPARTMENT]->(d)
                """, employee_id=employee_id, department=department)
                
                # 5. Create skills relationships
                for skill in employee_data.get("skills", []):
                    await session.run("""
                        MERGE (skill:Skill {name: $skill_name})
                        MATCH (s:StaffEmployee {employee_id: $employee_id})
                        MERGE (s)-[:HAS_SKILL {proficiency_level: 'intermediate', certified: false}]->(skill)
                    """, employee_id=employee_id, skill_name=skill)
                
                logger.info(f"Created staff agent: {employee_id} ({agent_id})")
                return agent_id
                
        except Exception as e:
            logger.error(f"Failed to create staff agent {employee_id}: {e}")
            raise
    
    async def assign_task_to_staff(
        self, 
        task_request: Dict[str, Any],
        preferred_employee_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Intelligent task assignment to optimal staff member
        """
        task_id = str(uuid.uuid4())
        
        try:
            # 1. Create task in Neo4j
            await self._create_staff_task(task_request, task_id)
            
            # 2. Find optimal staff candidate
            if preferred_employee_id:
                candidate = await self._validate_preferred_staff(preferred_employee_id, task_request)
                if not candidate["is_valid"]:
                    raise ValueError(f"Preferred staff {preferred_employee_id} not available: {candidate['reason']}")
                best_candidate = {"employee_id": preferred_employee_id, "score": 1.0}
            else:
                best_candidate = await self._find_optimal_staff(task_request)
            
            # 3. Assign task to staff
            assignment = await self._create_task_assignment(task_id, best_candidate["employee_id"])
            
            # 4. Update staff status and workload
            await self._update_staff_workload(best_candidate["employee_id"], 1)
            await self._update_staff_status(best_candidate["employee_id"], StaffAvailabilityStatus.BUSY)
            
            # 5. Update agent status for workflow integration
            await self.agent_manager.update_agent_status(
                erp_agent_id=best_candidate["employee_id"],
                status="busy",
                current_task_id=task_id
            )
            
            # 6. Emit real-time events
            await self._emit_task_assignment_event(task_id, best_candidate["employee_id"], task_request)
            
            logger.info(f"Assigned task {task_id} to staff {best_candidate['employee_id']}")
            
            return {
                "task_id": task_id,
                "employee_id": best_candidate["employee_id"],
                "assignment_score": best_candidate["score"],
                "assigned_at": datetime.utcnow().isoformat(),
                "status": "assigned"
            }
            
        except Exception as e:
            logger.error(f"Failed to assign task: {e}")
            raise
    
    async def find_available_staff(
        self, 
        department: Optional[str] = None,
        required_skills: List[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Find available staff members with filtering
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (s:StaffEmployee {availability_status: $available_status})
                """
                params = {"available_status": StaffAvailabilityStatus.AVAILABLE.value}
                
                # Add department filter if specified
                if department:
                    query += """
                        MATCH (s)-[:MEMBER_OF_DEPARTMENT]->(d:Department {name: $department})
                    """
                    params["department"] = department
                
                # Add skills filter if specified
                if required_skills:
                    query += """
                        WHERE size([(s)-[:HAS_SKILL]->(skill) WHERE skill.name IN $required_skills]) >= size($required_skills)
                    """
                    params["required_skills"] = required_skills
                
                query += """
                    RETURN s.employee_id as employee_id,
                           s.name as name,
                           s.department as department,
                           s.efficiency_score as efficiency_score,
                           s.current_workload as workload,
                           s.skills as skills,
                           s.availability_status as status
                    ORDER BY s.efficiency_score DESC, s.current_workload ASC
                    LIMIT $limit
                """
                params["limit"] = limit
                
                result = await session.run(query, **params)
                staff_list = [dict(record) async for record in result]
                
                logger.info(f"Found {len(staff_list)} available staff for department {department}")
                return staff_list
                
        except Exception as e:
            logger.error(f"Failed to find available staff: {e}")
            return []
    
    async def update_task_status(
        self, 
        task_id: str, 
        new_status: StaffTaskStatus,
        employee_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update task status and staff availability
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                # Update task status
                update_fields = {
                    "status": new_status.value,
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                if new_status == StaffTaskStatus.IN_PROGRESS:
                    update_fields["started_at"] = datetime.utcnow().isoformat()
                elif new_status in [StaffTaskStatus.COMPLETED, StaffTaskStatus.CANCELLED]:
                    update_fields["completed_at"] = datetime.utcnow().isoformat()
                    if metadata:
                        update_fields["completion_notes"] = metadata.get("notes")
                        update_fields["quality_score"] = metadata.get("quality_score")
                
                await session.run("""
                    MATCH (t:StaffTask {task_id: $task_id})
                    SET t += $update_fields
                """, task_id=task_id, update_fields=update_fields)
                
                # Update staff status if task is completed or cancelled
                if new_status in [StaffTaskStatus.COMPLETED, StaffTaskStatus.CANCELLED]:
                    await self._update_staff_workload(employee_id, -1)
                    await self._update_staff_status(employee_id, StaffAvailabilityStatus.AVAILABLE)
                    
                    # Update agent status
                    await self.agent_manager.update_agent_status(
                        erp_agent_id=employee_id,
                        status="ready",
                        current_task_id=None
                    )
                
                # Emit status change event
                await self._emit_task_status_change_event(task_id, employee_id, new_status, metadata)
                
                logger.info(f"Updated task {task_id} status to {new_status.value}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to update task status: {e}")
            return False
    
    async def get_staff_workload(self, employee_id: str) -> Dict[str, Any]:
        """
        Get current workload and schedule information for staff member
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    OPTIONAL MATCH (t:StaffTask {assigned_to: $employee_id, status: $in_progress})
                    OPTIONAL MATCH (sched:StaffSchedule {employee_id: $employee_id})
                    RETURN s.current_workload as workload,
                           s.availability_status as availability,
                           count(t) as active_tasks,
                           sched.shift_start as shift_start,
                           sched.shift_end as shift_end,
                           sched.break_times as breaks
                """, employee_id=employee_id, in_progress=StaffTaskStatus.IN_PROGRESS.value)
                
                record = await result.single()
                if record:
                    return {
                        "employee_id": employee_id,
                        "current_workload": record["workload"],
                        "availability_status": record["availability"],
                        "active_tasks": record["active_tasks"],
                        "shift_start": record["shift_start"],
                        "shift_end": record["shift_end"],
                        "break_times": record["break_times"]
                    }
                
                return {}
                
        except Exception as e:
            logger.error(f"Failed to get staff workload: {e}")
            return {}
    
    # Private helper methods
    
    async def _create_staff_task(self, task_request: Dict[str, Any], task_id: str):
        """Create staff task node in Neo4j"""
        task_node = StaffNodeFactory.create_staff_task({
            **task_request,
            "task_id": task_id
        })
        
        async with self.neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (t:StaffTask $properties)
            """, properties=task_node["properties"])
            
            # Create skill requirements
            for skill in task_request.get("required_skills", []):
                await session.run("""
                    MERGE (skill:Skill {name: $skill_name})
                    MATCH (t:StaffTask {task_id: $task_id})
                    MERGE (t)-[:REQUIRES_SKILL]->(skill)
                """, task_id=task_id, skill_name=skill)
    
    async def _find_optimal_staff(self, task_request: Dict[str, Any]) -> Dict[str, Any]:
        """Find optimal staff using scoring algorithm"""
        # This will be enhanced with the StaffAssignmentEngine
        candidates = await self.find_available_staff(
            department=task_request.get("department"),
            required_skills=task_request.get("required_skills", []),
            limit=10
        )
        
        if not candidates:
            raise ValueError("No available staff found for task requirements")
        
        # Simple scoring for now - will be enhanced in AssignmentEngine
        best_candidate = candidates[0]
        best_candidate["score"] = 1.0
        
        return best_candidate
    
    async def _validate_preferred_staff(self, employee_id: str, task_request: Dict[str, Any]) -> Dict[str, Any]:
        """Validate if preferred staff is suitable for task"""
        staff_info = await self._get_staff_info(employee_id)
        
        if not staff_info:
            return {"is_valid": False, "reason": "Staff not found"}
        
        if staff_info["availability_status"] != StaffAvailabilityStatus.AVAILABLE.value:
            return {"is_valid": False, "reason": "Staff not available"}
        
        required_skills = task_request.get("required_skills", [])
        staff_skills = staff_info.get("skills", [])
        
        if not all(skill in staff_skills for skill in required_skills):
            return {"is_valid": False, "reason": "Missing required skills"}
        
        return {"is_valid": True, "reason": "Valid candidate"}
    
    async def _get_staff_info(self, employee_id: str) -> Optional[Dict[str, Any]]:
        """Get staff member information"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    RETURN s.*
                """, employee_id=employee_id)
                
                record = await result.single()
                return dict(record) if record else None
                
        except Exception as e:
            logger.error(f"Failed to get staff info: {e}")
            return None
    
    async def _create_task_assignment(self, task_id: str, employee_id: str) -> Dict[str, Any]:
        """Create task assignment relationship"""
        async with self.neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (t:StaffTask {task_id: $task_id})
                MATCH (s:StaffEmployee {employee_id: $employee_id})
                SET t.assigned_to = $employee_id,
                    t.status = $assigned_status
                MERGE (t)-[:ASSIGNED_TO {assigned_at: $assigned_at}]->(s)
            """, task_id=task_id, employee_id=employee_id, 
                 assigned_status=StaffTaskStatus.ASSIGNED.value,
                 assigned_at=datetime.utcnow().isoformat())
        
        return {"task_id": task_id, "employee_id": employee_id}
    
    async def _update_staff_workload(self, employee_id: str, workload_change: int):
        """Update staff member's current workload"""
        async with self.neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (s:StaffEmployee {employee_id: $employee_id})
                SET s.current_workload = coalesce(s.current_workload, 0) + $change,
                    s.updated_at = $updated_at
            """, employee_id=employee_id, change=workload_change,
                 updated_at=datetime.utcnow().isoformat())
    
    async def _update_staff_status(self, employee_id: str, status: StaffAvailabilityStatus):
        """Update staff member's availability status"""
        async with self.neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (s:StaffEmployee {employee_id: $employee_id})
                SET s.availability_status = $status,
                    s.updated_at = $updated_at
            """, employee_id=employee_id, status=status.value,
                 updated_at=datetime.utcnow().isoformat())
    
    async def _emit_task_assignment_event(self, task_id: str, employee_id: str, task_request: Dict[str, Any]):
        """Emit task assignment event"""
        await self.event_bus.publish({
            "type": EventType.STAFF_TASK_ASSIGNED.value,
            "data": {
                "task_id": task_id,
                "employee_id": employee_id,
                "task_type": task_request.get("task_type"),
                "priority": task_request.get("priority"),
                "location": task_request.get("location"),
                "assigned_at": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        })
    
    async def _emit_task_status_change_event(self, task_id: str, employee_id: str, status: StaffTaskStatus, metadata: Dict[str, Any]):
        """Emit task status change event"""
        await self.event_bus.publish({
            "type": EventType.STAFF_TASK_STATUS_CHANGED.value,
            "data": {
                "task_id": task_id,
                "employee_id": employee_id,
                "old_status": None,  # Could be tracked if needed
                "new_status": status.value,
                "metadata": metadata,
                "changed_at": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        })

# Create global staff agent manager instance
staff_agent_manager = StaffAgentManager()