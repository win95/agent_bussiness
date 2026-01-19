"""
Staff event integration with existing real-time WebSocket system
Connects staff ontology events to the agent status monitoring infrastructure
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
from enum import Enum
import logging
import json

from app.core.websocket_manager import WebSocketManager
from app.core.event_bus import EventBus
from app.models.staff import Employee, DepartmentType, AvailabilityStatus, EmploymentStatus

logger = logging.getLogger(__name__)

class StaffEventType(str, Enum):
    """Staff event types for real-time monitoring"""
    EMPLOYEE_CREATED = "employee_created"
    EMPLOYEE_UPDATED = "employee_updated"
    EMPLOYEE_STATUS_CHANGED = "employee_status_changed"
    EMPLOYEE_ASSIGNED = "employee_assigned"
    EMPLOYEE_UNASSIGNED = "employee_unassigned"
    
    DEPARTMENT_CREATED = "department_created"
    DEPARTMENT_UPDATED = "department_updated"
    DEPARTMENT_STAFFING_CHANGED = "department_staffing_changed"
    
    SHIFT_STARTED = "shift_started"
    SHIFT_ENDED = "shift_ended"
    BREAK_STARTED = "break_started"
    BREAK_ENDED = "break_ended"
    
    TASK_ASSIGNED = "task_assigned"
    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    
    PERFORMANCE_UPDATED = "performance_updated"
    EFFICIENCY_CHANGED = "efficiency_changed"
    WORKLOAD_CHANGED = "workload_changed"

class StaffEventEmitter:
    """
    Real-time staff event emitter integrated with WebSocket system
    Bridges staff ontology events to existing agent monitoring infrastructure
    """
    
    def __init__(self, websocket_manager: WebSocketManager, event_bus: EventBus):
        self.ws_manager = websocket_manager
        self.event_bus = event_bus
        self.logger = logging.getLogger(__name__)
        
        # Register staff event handlers
        self._setup_event_handlers()
    
    def _setup_event_handlers(self):
        """Setup event handlers for staff events"""
        # Employee events
        self.event_bus.subscribe("staff.employee.created", self._handle_employee_created)
        self.event_bus.subscribe("staff.employee.updated", self._handle_employee_updated)
        self.event_bus.subscribe("staff.employee.status_changed", self._handle_status_changed)
        
        # Department events
        self.event_bus.subscribe("staff.department.updated", self._handle_department_updated)
        self.event_bus.subscribe("staff.department.staffing_changed", self._handle_staffing_changed)
        
        # Work events
        self.event_bus.subscribe("staff.task.assigned", self._handle_task_assigned)
        self.event_bus.subscribe("staff.task.completed", self._handle_task_completed)
        
        # Performance events
        self.event_bus.subscribe("staff.performance.updated", self._handle_performance_updated)
    
    async def emit_employee_created(self, employee: Employee):
        """Eulate employee created event"""
        event_data = {
            "event_type": StaffEventType.EMPLOYEE_CREATED,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "employee_id": employee.employee_id,
                "name": employee.full_name,
                "department": employee.department,
                "job_title": employee.job_title,
                "email": employee.email,
                "status": employee.employment_status,
                "efficiency_score": employee.efficiency_score,
                "workload": employee.current_workload
            }
        }
        
        await self._broadcast_event(event_data, "staff_updates")
        await self.event_bus.publish("staff.employee.created", event_data)
    
    async def emit_employee_status_changed(self, employee: Employee, old_status: str, new_status: str):
        """Emit employee status change event"""
        event_data = {
            "event_type": StaffEventType.EMPLOYEE_STATUS_CHANGED,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "employee_id": employee.employee_id,
                "name": employee.full_name,
                "department": employee.department,
                "old_status": old_status,
                "new_status": new_status,
                "availability": employee.availability_status
            }
        }
        
        await self._broadcast_event(event_data, "staff_status")
        await self.event_bus.publish("staff.employee.status_changed", event_data)
    
    async def emit_workload_changed(self, employee: Employee, old_workload: int, new_workload: int):
        """Emit workload change event"""
        event_data = {
            "event_type": StaffEventType.WORKLOAD_CHANGED,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "employee_id": employee.employee_id,
                "name": employee.full_name,
                "department": employee.department,
                "old_workload": old_workload,
                "new_workload": new_workload,
                "change": new_workload - old_workload,
                "capacity_percentage": min(100, int((new_workload / max(1, employee.recommended_workload)) * 100))
            }
        }
        
        await self._broadcast_event(event_data, "staff_workload")
        await self.event_bus.publish("staff.workload.changed", event_data)
    
    async def emit_task_assigned(self, employee_id: str, task_data: Dict[str, Any]):
        """Emit task assignment event"""
        event_data = {
            "event_type": StaffEventType.TASK_ASSIGNED,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "employee_id": employee_id,
                "task_id": task_data.get("task_id"),
                "task_type": task_data.get("task_type"),
                "priority": task_data.get("priority"),
                "department": task_data.get("department"),
                "estimated_duration": task_data.get("estimated_duration_minutes"),
                "deadline": task_data.get("deadline")
            }
        }
        
        await self._broadcast_event(event_data, "staff_tasks")
        await self.event_bus.publish("staff.task.assigned", event_data)
    
    async def emit_performance_updated(self, employee: Employee, metrics: Dict[str, Any]):
        """Emit performance update event"""
        event_data = {
            "event_type": StaffEventType.PERFORMANCE_UPDATED,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "employee_id": employee.employee_id,
                "name": employee.full_name,
                "department": employee.department,
                "efficiency_score": employee.efficiency_score,
                "performance_rating": employee.performance_rating,
                "metrics": metrics,
                "trend": metrics.get("trend", "stable")
            }
        }
        
        await self._broadcast_event(event_data, "staff_performance")
        await self.event_bus.publish("staff.performance.updated", event_data)
    
    async def emit_department_staffing_changed(self, department_id: str, department_data: Dict[str, Any]):
        """Emit department staffing change event"""
        event_data = {
            "event_type": StaffEventType.DEPARTMENT_STAFFING_CHANGED,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "department_id": department_id,
                "name": department_data.get("name"),
                "filled_positions": department_data.get("filled_positions", 0),
                "budgeted_positions": department_data.get("budgeted_positions", 0),
                "vacant_positions": department_data.get("vacant_positions", 0),
                "staffing_level": department_data.get("staffing_level", 0),
                "status": department_data.get("status", "active")
            }
        }
        
        await self._broadcast_event(event_data, "department_status")
        await self.event_bus.publish("staff.department.staffing_changed", event_data)
    
    async def _broadcast_event(self, event_data: Dict[str, Any], channel: str):
        """Broadcast event to WebSocket clients"""
        try:
            await self.ws_manager.broadcast_to_channel(channel, {
                "type": "staff_event",
                "event": event_data
            })
            self.logger.info(f"Broadcasted staff event to {channel}: {event_data['event_type']}")
        except Exception as e:
            self.logger.error(f"Failed to broadcast staff event: {e}")
    
    async def _handle_employee_created(self, event_data: Dict[str, Any]):
        """Handle employee created event"""
        await self._broadcast_event(event_data, "staff_updates")
    
    async def _handle_employee_updated(self, event_data: Dict[str, Any]):
        """Handle employee updated event"""
        await self._broadcast_event(event_data, "staff_updates")
    
    async def _handle_status_changed(self, event_data: Dict[str, Any]):
        """Handle status changed event"""
        await self._broadcast_event(event_data, "staff_status")
    
    async def _handle_department_updated(self, event_data: Dict[str, Any]):
        """Handle department updated event"""
        await self._broadcast_event(event_data, "department_updates")
    
    async def _handle_staffing_changed(self, event_data: Dict[str, Any]):
        """Handle staffing changed event"""
        await self._broadcast_event(event_data, "department_status")
    
    async def _handle_task_assigned(self, event_data: Dict[str, Any]):
        """Handle task assigned event"""
        await self._broadcast_event(event_data, "staff_tasks")
    
    async def _handle_task_completed(self, event_data: Dict[str, Any]):
        """Handle task completed event"""
        await self._broadcast_event(event_data, "staff_tasks")
    
    async def _handle_performance_updated(self, event_data: Dict[str, Any]):
        """Handle performance updated event"""
        await self._broadcast_event(event_data, "staff_performance")

class StaffRealtimeManager:
    """
    High-level manager for staff real-time events
    Integrates with existing agent status system for unified monitoring
    """
    
    def __init__(self, websocket_manager: WebSocketManager, event_bus: EventBus):
        self.event_emitter = StaffEventEmitter(websocket_manager, event_bus)
        self.ws_manager = websocket_manager
        self.event_bus = event_bus
        self.logger = logging.getLogger(__name__)
    
    async def register_employee_in_realtime(self, employee: Employee):
        """Register employee in real-time monitoring system"""
        # Map staff employee to agent system
        agent_data = {
            "agent_id": f"STAFF_{employee.employee_id}",
            "erp_agent_id": employee.employee_id,
            "name": employee.full_name,
            "agent_type": "human_staff",
            "department": employee.department,
            "capabilities": employee.skills,
            "status": "ready" if employee.availability_status == AvailabilityStatus.AVAILABLE else "busy",
            "efficiency": employee.efficiency_score / 10.0,  # Convert to 0-1 scale
            "current_workload": employee.current_workload,
            "max_workload": employee.recommended_workload
        }
        
        # Register in existing agent manager
        try:
            # This would integrate with the existing agent management system
            await self._register_with_agent_system(agent_data)
            
            # Emit creation event
            await self.event_emitter.emit_employee_created(employee)
            
            self.logger.info(f"Registered employee {employee.full_name} in real-time system")
        except Exception as e:
            self.logger.error(f"Failed to register employee in real-time system: {e}")
    
    async def update_employee_status_realtime(self, employee: Employee, old_status: str, new_status: str):
        """Update employee status in real-time system"""
        agent_id = f"STAFF_{employee.employee_id}"
        
        # Update agent system status
        agent_status = "ready" if new_status in ["active", "available"] else "busy"
        try:
            await self._update_agent_status(agent_id, agent_status)
            await self.event_emitter.emit_employee_status_changed(employee, old_status, new_status)
        except Exception as e:
            self.logger.error(f"Failed to update employee status: {e}")
    
    async def update_employee_workload_realtime(self, employee: Employee, old_workload: int, new_workload: int):
        """Update employee workload in real-time system"""
        agent_id = f"STAFF_{employee.employee_id}"
        
        try:
            # Update agent system workload
            await self._update_agent_workload(agent_id, new_workload, employee.recommended_workload)
            await self.event_emitter.emit_workload_changed(employee, old_workload, new_workload)
        except Exception as e:
            self.logger.error(f"Failed to update employee workload: {e}")
    
    async def assign_task_realtime(self, employee_id: str, task_data: Dict[str, Any]):
        """Assign task to employee in real-time"""
        agent_id = f"STAFF_{employee_id}"
        
        try:
            # Update agent system with new task
            await self._assign_task_to_agent(agent_id, task_data)
            await self.event_emitter.emit_task_assigned(employee_id, task_data)
        except Exception as e:
            self.logger.error(f"Failed to assign task in real-time: {e}")
    
    async def get_staff_dashboard_data(self) -> Dict[str, Any]:
        """Get aggregated staff data for dashboard"""
        try:
            # Get real-time data from agent system
            agents_data = await self._get_agents_data("human_staff")
            
            # Aggregate by department
            department_stats = {}
            total_staff = 0
            total_workload = 0
            ready_count = 0
            
            for agent in agents_data:
                dept = agent.get("department", "unknown")
                if dept not in department_stats:
                    department_stats[dept] = {
                        "total": 0,
                        "ready": 0,
                        "busy": 0,
                        "off_duty": 0,
                        "avg_workload": 0,
                        "avg_efficiency": 0
                    }
                
                department_stats[dept]["total"] += 1
                total_staff += 1
                total_workload += agent.get("current_workload", 0)
                
                status = agent.get("status", "unknown")
                if status == "ready":
                    department_stats[dept]["ready"] += 1
                    ready_count += 1
                elif status == "busy":
                    department_stats[dept]["busy"] += 1
                else:
                    department_stats[dept]["off_duty"] += 1
                
                department_stats[dept]["avg_workload"] += agent.get("current_workload", 0)
                department_stats[dept]["avg_efficiency"] += agent.get("efficiency", 0)
            
            # Calculate averages
            for dept_stats in department_stats.values():
                if dept_stats["total"] > 0:
                    dept_stats["avg_workload"] = dept_stats["avg_workload"] / dept_stats["total"]
                    dept_stats["avg_efficiency"] = dept_stats["avg_efficiency"] / dept_stats["total"]
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "summary": {
                    "total_staff": total_staff,
                    "ready_count": ready_count,
                    "busy_count": total_staff - ready_count,
                    "readiness_percentage": (ready_count / max(1, total_staff)) * 100,
                    "total_workload": total_workload,
                    "avg_workload_per_employee": total_workload / max(1, total_staff)
                },
                "by_department": department_stats
            }
        except Exception as e:
            self.logger.error(f"Failed to get staff dashboard data: {e}")
            return {}
    
    # Integration methods with existing agent system
    async def _register_with_agent_system(self, agent_data: Dict[str, Any]):
        """Register staff member with existing agent system"""
        # This would integrate with the existing agent manager
        # For now, we'll simulate the integration
        pass
    
    async def _update_agent_status(self, agent_id: str, status: str):
        """Update agent status in existing system"""
        # Integration with existing agent status updates
        pass
    
    async def _update_agent_workload(self, agent_id: str, workload: int, max_workload: int):
        """Update agent workload in existing system"""
        # Integration with existing agent workload tracking
        pass
    
    async def _assign_task_to_agent(self, agent_id: str, task_data: Dict[str, Any]):
        """Assign task to agent in existing system"""
        # Integration with existing agent task assignment
        pass
    
    async def _get_agents_data(self, agent_type: str) -> List[Dict[str, Any]]:
        """Get agents data from existing system"""
        # This would query the existing agent manager
        # For now, return empty list
        return []

# Export classes
__all__ = [
    'StaffEventEmitter',
    'StaffRealtimeManager',
    'StaffEventType'
]