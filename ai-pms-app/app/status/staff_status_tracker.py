# app/status/staff_status_tracker.py
"""
Staff Status Tracker - Real-time staff and task status monitoring system.
Provides comprehensive status tracking with real-time updates and event emission.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from enum import Enum
import json

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas_staff import (
    StaffTaskStatus, StaffAvailabilityStatus
)
from core.event_bus import event_bus

logger = logging.getLogger(__name__)

class StatusChangeType(str, Enum):
    TASK_ASSIGNED = "task_assigned"
    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    STAFF_LOCATION_CHANGED = "staff_location_changed"
    STAFF_STATUS_CHANGED = "staff_status_changed"
    WORKLOAD_UPDATED = "workload_updated"

@dataclass
class StatusUpdate:
    """Staff status update information"""
    employee_id: str
    update_type: StatusChangeType
    old_status: Optional[str]
    new_status: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None
    source: str = "staff_tracker"

@dataclass
class TaskProgress:
    """Task progress tracking"""
    task_id: str
    employee_id: str
    status: StaffTaskStatus
    progress_percentage: float
    estimated_completion: Optional[datetime]
    notes: Optional[str]
    last_updated: datetime

class StaffStatusTracker:
    """Real-time staff status tracking and monitoring system"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.event_bus = event_bus
        self.active_sessions = {}  # Track active staff sessions
    
    async def update_task_status(
        self, 
        task_id: str, 
        new_status: StaffTaskStatus,
        employee_id: str,
        progress_percentage: Optional[float] = None,
        notes: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update task status and trigger real-time updates
        """
        try:
            # Get current task status for change tracking
            current_status = await self._get_task_status(task_id)
            
            async with self.neo4j_manager.get_session() as session:
                # Update task status in Neo4j
                update_fields = {
                    "status": new_status.value,
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                if new_status == StaffTaskStatus.IN_PROGRESS:
                    update_fields["started_at"] = datetime.utcnow().isoformat()
                elif new_status in [StaffTaskStatus.COMPLETED, StaffTaskStatus.FAILED]:
                    update_fields["completed_at"] = datetime.utcnow().isoformat()
                    if notes:
                        update_fields["completion_notes"] = notes
                
                if progress_percentage is not None:
                    update_fields["progress_percentage"] = progress_percentage
                
                await session.run("""
                    MATCH (t:StaffTask {task_id: $task_id})
                    SET t += $update_fields
                """, task_id=task_id, update_fields=update_fields)
                
                # Update staff status based on task status
                await self._update_staff_status_from_task(employee_id, new_status, current_status)
                
                # Create status update record
                status_update = StatusUpdate(
                    employee_id=employee_id,
                    update_type=self._map_task_to_status_change(new_status),
                    old_status=current_status,
                    new_status=new_status.value,
                    timestamp=datetime.utcnow(),
                    metadata=metadata or {}
                )
                
                # Emit real-time status change event
                await self._emit_status_change_event(status_update)
                
                # Update active sessions
                await self._update_active_session(employee_id, task_id, new_status, progress_percentage)
                
                logger.info(f"Updated task {task_id} status to {new_status.value} for staff {employee_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to update task status: {e}")
            return False
    
    async def update_staff_availability(
        self, 
        employee_id: str, 
        new_status: StaffAvailabilityStatus,
        reason: Optional[str] = None,
        location: Optional[str] = None
    ) -> bool:
        """
        Update staff availability status with real-time notifications
        """
        try:
            # Get current status
            current_status = await self._get_staff_availability(employee_id)
            
            async with self.neo4j_manager.get_session() as session:
                # Update staff status
                update_fields = {
                    "availability_status": new_status.value,
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                if location:
                    update_fields["current_location"] = location
                
                await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    SET s += $update_fields
                """, employee_id=employee_id, update_fields=update_fields)
                
                # Create status update record
                status_update = StatusUpdate(
                    employee_id=employee_id,
                    update_type=StatusChangeType.STAFF_STATUS_CHANGED,
                    old_status=current_status,
                    new_status=new_status.value,
                    timestamp=datetime.utcnow(),
                    metadata={"reason": reason, "location": location}
                )
                
                # Emit status change event
                await self._emit_status_change_event(status_update)
                
                logger.info(f"Updated staff {employee_id} availability to {new_status.value}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to update staff availability: {e}")
            return False
    
    async def track_staff_location(
        self, 
        employee_id: str, 
        location: str,
        timestamp: Optional[datetime] = None
    ) -> bool:
        """
        Track staff member location and provide location-based task suggestions
        """
        try:
            update_time = timestamp or datetime.utcnow()
            
            async with self.neo4j_manager.get_session() as session:
                # Update location
                await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    SET s.current_location = $location,
                        s.location_updated_at = $timestamp,
                        s.updated_at = $timestamp
                """, employee_id=employee_id, location=location, timestamp=update_time.isoformat())
                
                # Create location history record
                await session.run("""
                    CREATE (l:LocationLog {
                        employee_id: $employee_id,
                        location: $location,
                        timestamp: $timestamp
                    })
                """, employee_id=employee_id, location=location, timestamp=update_time.isoformat())
                
                # Check for nearby pending tasks
                nearby_tasks = await self._find_nearby_pending_tasks(employee_id, location)
                
                # Create status update
                status_update = StatusUpdate(
                    employee_id=employee_id,
                    update_type=StatusChangeType.STAFF_LOCATION_CHANGED,
                    old_status=None,
                    new_status=location,
                    timestamp=update_time,
                    metadata={"nearby_tasks": nearby_tasks}
                )
                
                # Emit location update event
                await self._emit_status_change_event(status_update)
                
                logger.info(f"Updated staff {employee_id} location to {location}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to track staff location: {e}")
            return False
    
    async def get_task_progress(
        self, 
        task_id: str,
        include_history: bool = False
    ) -> Optional[TaskProgress]:
        """
        Get current task progress with optional history
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (t:StaffTask {task_id: $task_id})
                    RETURN t.assigned_to as employee_id,
                           t.status as status,
                           t.progress_percentage as progress,
                           t.started_at as started_at,
                           t.estimated_duration as duration,
                           t.completion_notes as notes,
                           t.updated_at as last_updated
                """, task_id=task_id)
                
                record = await result.single()
                if not record:
                    return None
                
                # Calculate estimated completion time
                estimated_completion = None
                if record["status"] == StaffTaskStatus.IN_PROGRESS.value and record["started_at"]:
                    duration_minutes = record["duration"] or 30  # Default 30 minutes
                    started_time = datetime.fromisoformat(record["started_at"])
                    estimated_completion = started_time + timedelta(minutes=duration_minutes)
                
                progress = TaskProgress(
                    task_id=task_id,
                    employee_id=record["employee_id"],
                    status=StaffTaskStatus(record["status"]),
                    progress_percentage=record["progress"] or 0.0,
                    estimated_completion=estimated_completion,
                    notes=record["notes"],
                    last_updated=datetime.fromisoformat(record["last_updated"])
                )
                
                # Add history if requested
                if include_history:
                    progress.history = await self._get_task_history(task_id)
                
                return progress
                
        except Exception as e:
            logger.error(f"Failed to get task progress: {e}")
            return None
    
    async def get_staff_real_time_status(self, employee_id: str) -> Dict[str, Any]:
        """
        Get comprehensive real-time status for staff member
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    OPTIONAL MATCH (t:StaffTask {assigned_to: $employee_id, status: $in_progress})
                    OPTIONAL MATCH (shift:StaffSchedule {employee_id: $employee_id})
                    WHERE date(shift.date) = date()
                    RETURN s.employee_id as employee_id,
                           s.name as name,
                           s.availability_status as availability,
                           s.current_workload as workload,
                           s.current_location as location,
                           s.efficiency_score as efficiency,
                           count(t) as active_tasks,
                           shift.shift_start as shift_start,
                           shift.shift_end as shift_end,
                           s.updated_at as last_updated
                """, employee_id=employee_id, in_progress=StaffTaskStatus.IN_PROGRESS.value)
                
                record = await result.single()
                if not record:
                    return {}
                
                # Get active session info
                session_info = self.active_sessions.get(employee_id, {})
                
                status_data = {
                    "employee_id": record["employee_id"],
                    "name": record["name"],
                    "availability_status": record["availability"],
                    "current_workload": record["workload"],
                    "location": record["location"],
                    "efficiency_score": record["efficiency"],
                    "active_tasks": record["active_tasks"],
                    "shift": {
                        "start": record["shift_start"],
                        "end": record["shift_end"]
                    },
                    "last_updated": record["last_updated"],
                    "session_info": session_info
                }
                
                # Add performance metrics
                status_data["performance_metrics"] = await self._get_performance_metrics(employee_id)
                
                return status_data
                
        except Exception as e:
            logger.error(f"Failed to get staff real-time status: {e}")
            return {}
    
    async def get_department_status_overview(
        self, 
        department: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get real-time status overview for department or all staff
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (s:StaffEmployee)
                """
                params = {}
                
                if department:
                    query += """
                        MATCH (s)-[:MEMBER_OF_DEPARTMENT]->(d:Department {name: $department})
                    """
                    params["department"] = department
                
                query += """
                    OPTIONAL MATCH (t:StaffTask {assigned_to: s.employee_id, status: $in_progress})
                    RETURN s.department as dept,
                           s.availability_status as status,
                           count(t) as active_tasks,
                           avg(s.efficiency_score) as avg_efficiency,
                           sum(s.current_workload) as total_workload,
                           count(s) as total_staff
                    GROUP BY s.department, s.availability_status
                """
                params["in_progress"] = StaffTaskStatus.IN_PROGRESS.value
                
                result = await session.run(query, **params)
                
                # Aggregate by department
                dept_stats = {}
                total_stats = {
                    "available": 0,
                    "busy": 0,
                    "off_duty": 0,
                    "unavailable": 0
                }
                
                async for record in result:
                    dept = record["dept"] or "unassigned"
                    status = record["status"]
                    
                    if dept not in dept_stats:
                        dept_stats[dept] = {
                            "available": 0,
                            "busy": 0,
                            "off_duty": 0,
                            "unavailable": 0,
                            "total_staff": 0,
                            "active_tasks": 0,
                            "avg_efficiency": 0,
                            "total_workload": 0
                        }
                    
                    dept_stats[dept][status] = record["total_staff"]
                    dept_stats[dept]["total_staff"] += record["total_staff"]
                    dept_stats[dept]["active_tasks"] += record["active_tasks"]
                    dept_stats[dept]["avg_efficiency"] = record["avg_efficiency"]
                    dept_stats[dept]["total_workload"] += record["total_workload"]
                    
                    if not department:  # Only aggregate totals for overall view
                        total_stats[status] += record["total_staff"]
                
                return {
                    "department": department,
                    "timestamp": datetime.utcnow().isoformat(),
                    "department_stats": dept_stats if department else dept_stats,
                    "overall_stats": total_stats if not department else dept_stats.get(department, {}),
                    "active_sessions": len(self.active_sessions)
                }
                
        except Exception as e:
            logger.error(f"Failed to get department status overview: {e}")
            return {}
    
    # Private helper methods
    
    async def _get_task_status(self, task_id: str) -> Optional[str]:
        """Get current task status"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (t:StaffTask {task_id: $task_id})
                    RETURN t.status as status
                """, task_id=task_id)
                
                record = await result.single()
                return record["status"] if record else None
                
        except Exception as e:
            logger.error(f"Failed to get task status: {e}")
            return None
    
    async def _get_staff_availability(self, employee_id: str) -> Optional[str]:
        """Get current staff availability status"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    RETURN s.availability_status as status
                """, employee_id=employee_id)
                
                record = await result.single()
                return record["status"] if record else None
                
        except Exception as e:
            logger.error(f"Failed to get staff availability: {e}")
            return None
    
    def _map_task_to_status_change(self, task_status: StaffTaskStatus) -> StatusChangeType:
        """Map task status to status change type"""
        mapping = {
            StaffTaskStatus.ASSIGNED: StatusChangeType.TASK_ASSIGNED,
            StaffTaskStatus.IN_PROGRESS: StatusChangeType.TASK_STARTED,
            StaffTaskStatus.COMPLETED: StatusChangeType.TASK_COMPLETED,
            StaffTaskStatus.FAILED: StatusChangeType.TASK_FAILED
        }
        return mapping.get(task_status, StatusChangeType.TASK_ASSIGNED)
    
    async def _update_staff_status_from_task(
        self, 
        employee_id: str, 
        new_task_status: StaffTaskStatus,
        old_task_status: Optional[str]
    ) -> bool:
        """Update staff status based on task status change"""
        try:
            # Determine new staff status based on task status
            if new_task_status in [StaffTaskStatus.ASSIGNED, StaffTaskStatus.IN_PROGRESS]:
                new_staff_status = StaffAvailabilityStatus.BUSY
            elif new_task_status in [StaffTaskStatus.COMPLETED, StaffTaskStatus.FAILED, StaffTaskStatus.CANCELLED]:
                new_staff_status = StaffAvailabilityStatus.AVAILABLE
            else:
                return True  # No staff status change needed
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    SET s.availability_status = $new_status,
                        s.updated_at = $timestamp
                """, employee_id=employee_id, new_status=new_staff_status.value,
                     timestamp=datetime.utcnow().isoformat())
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update staff status from task: {e}")
            return False
    
    async def _update_active_session(
        self, 
        employee_id: str, 
        task_id: str, 
        task_status: StaffTaskStatus,
        progress_percentage: Optional[float] = None
    ):
        """Update active session tracking"""
        if employee_id not in self.active_sessions:
            self.active_sessions[employee_id] = {
                "current_task": task_id,
                "session_start": datetime.utcnow(),
                "last_activity": datetime.utcnow(),
                "progress_updates": []
            }
        
        session = self.active_sessions[employee_id]
        session["current_task"] = task_id
        session["last_activity"] = datetime.utcnow()
        
        if progress_percentage is not None:
            session["progress_updates"].append({
                "timestamp": datetime.utcnow(),
                "progress": progress_percentage
            })
        
        # Clean up old sessions (inactive for more than 4 hours)
        await self._cleanup_inactive_sessions()
    
    async def _cleanup_inactive_sessions(self):
        """Remove inactive staff sessions"""
        current_time = datetime.utcnow()
        inactive_threshold = timedelta(hours=4)
        
        inactive_employees = []
        for employee_id, session in self.active_sessions.items():
            if current_time - session["last_activity"] > inactive_threshold:
                inactive_employees.append(employee_id)
        
        for employee_id in inactive_employees:
            del self.active_sessions[employee_id]
            logger.info(f"Cleaned up inactive session for {employee_id}")
    
    async def _find_nearby_pending_tasks(
        self, 
        employee_id: str, 
        location: str,
        max_tasks: int = 5
    ) -> List[Dict[str, Any]]:
        """Find pending tasks near staff member's location"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (t:StaffTask {status: $pending_status})
                    WHERE t.location CONTAINS $location
                    OPTIONAL MATCH (s:StaffEmployee {employee_id: $employee_id})
                    WHERE all(skill IN t.required_skills WHERE skill IN s.skills)
                    RETURN t.task_id as task_id,
                           t.title as title,
                           t.priority as priority,
                           t.location as location,
                           t.estimated_duration as duration
                    ORDER BY t.priority DESC, t.created_at ASC
                    LIMIT $max_tasks
                """, pending_status=StaffTaskStatus.PENDING.value, 
                     location=location.lower(), employee_id=employee_id,
                     max_tasks=max_tasks)
                
                return [dict(record) async for record in result]
                
        except Exception as e:
            logger.error(f"Failed to find nearby tasks: {e}")
            return []
    
    async def _get_performance_metrics(self, employee_id: str) -> Dict[str, Any]:
        """Get performance metrics for staff member"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (t:StaffTask {assigned_to: $employee_id})
                    WHERE t.completed_at >= date() - duration('P30D')
                    RETURN count(t) as completed_tasks,
                           avg(t.quality_score) as avg_quality,
                           sum(t.estimated_duration) as total_duration
                """, employee_id=employee_id)
                
                record = await result.single()
                return {
                    "completed_tasks_last_30d": record["completed_tasks"] or 0,
                    "average_quality_score": record["avg_quality"] or 0.0,
                    "total_worked_hours_30d": (record["total_duration"] or 0) / 60
                }
                
        except Exception as e:
            logger.error(f"Failed to get performance metrics: {e}")
            return {}
    
    async def _get_task_history(self, task_id: str) -> List[Dict[str, Any]]:
        """Get task status change history"""
        # This would require additional history tracking implementation
        return []
    
    async def _emit_status_change_event(self, status_update: StatusUpdate):
        """Emit status change event to event bus"""
        event_data = {
            "type": f"staff.{status_update.update_type.value}",
            "data": {
                "employee_id": status_update.employee_id,
                "old_status": status_update.old_status,
                "new_status": status_update.new_status,
                "timestamp": status_update.timestamp.isoformat(),
                "metadata": status_update.metadata,
                "source": status_update.source
            }
        }
        
        try:
            await self.event_bus.publish(event_data)
        except Exception as e:
            logger.error(f"Failed to emit status change event: {e}")

# Import dataclass for type annotation
from dataclasses import dataclass

# Create global staff status tracker instance
staff_status_tracker = StaffStatusTracker()