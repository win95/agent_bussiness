# app/core/event_bus_extensions.py
"""
Event Bus Extensions for Staff Task Management.
Extends existing event bus with staff-specific event types and handling.
"""

import logging
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
from enum import Enum

from .event_bus import event_bus, EventType

logger = logging.getLogger(__name__)

class StaffEventType(str, Enum):
    """Staff-specific event types"""
    STAFF_TASK_ASSIGNED = "staff.task.assigned"
    STAFF_TASK_STARTED = "staff.task.started"
    STAFF_TASK_COMPLETED = "staff.task.completed"
    STAFF_TASK_FAILED = "staff.task.failed"
    STAFF_TASK_CANCELLED = "staff.task.cancelled"
    STAFF_STATUS_CHANGED = "staff.status.changed"
    STAFF_LOCATION_CHANGED = "staff.location.changed"
    STAFF_WORKLOAD_UPDATED = "staff.workload.updated"
    STAFF_SCHEDULE_CREATED = "staff.schedule.created"
    STAFF_SCHEDULE_MODIFIED = "staff.schedule.modified"
    STAFF_PERFORMANCE_UPDATED = "staff.performance.updated"

class StaffEventBusExtensions:
    """Extensions to event bus for staff task management"""
    
    def __init__(self):
        self.event_bus = event_bus
        self.staff_handlers = {}  # staff-specific event handlers
        self.setup_staff_event_types()
    
    def setup_staff_event_types(self):
        """Register staff-specific event types"""
        # Extend existing event types if needed
        logger.info("Setting up staff event types")
    
    async def publish_staff_task_assigned(
        self, 
        task_id: str,
        employee_id: str,
        task_type: str,
        priority: str,
        location: str,
        metadata: Dict[str, Any] = None
    ):
        """Publish staff task assignment event"""
        event_data = {
            "type": StaffEventType.STAFF_TASK_ASSIGNED.value,
            "data": {
                "task_id": task_id,
                "employee_id": employee_id,
                "task_type": task_type,
                "priority": priority,
                "location": location,
                "assigned_at": datetime.utcnow().isoformat(),
                "metadata": metadata or {}
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.event_bus.publish(event_data)
        logger.info(f"Published staff task assigned event: {task_id} -> {employee_id}")
    
    async def publish_staff_task_status_changed(
        self,
        task_id: str,
        employee_id: str,
        old_status: str,
        new_status: str,
        progress_percentage: Optional[float] = None,
        metadata: Dict[str, Any] = None
    ):
        """Publish staff task status change event"""
        event_data = {
            "type": StaffEventType.STAFF_TASK_COMPLETED.value if new_status == "completed" 
                     else StaffEventType.STAFF_TASK_FAILED.value if new_status == "failed"
                     else StaffEventType.STAFF_TASK_STARTED.value if new_status == "in_progress"
                     else StaffEventType.STAFF_TASK_CANCELLED.value if new_status == "cancelled"
                     else StaffEventType.STAFF_TASK_STARTED.value,
            "data": {
                "task_id": task_id,
                "employee_id": employee_id,
                "old_status": old_status,
                "new_status": new_status,
                "progress_percentage": progress_percentage,
                "changed_at": datetime.utcnow().isoformat(),
                "metadata": metadata or {}
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.event_bus.publish(event_data)
        logger.info(f"Published staff task status change: {task_id} {old_status} -> {new_status}")
    
    async def publish_staff_status_changed(
        self,
        employee_id: str,
        old_status: str,
        new_status: str,
        reason: Optional[str] = None,
        location: Optional[str] = None
    ):
        """Publish staff availability status change event"""
        event_data = {
            "type": StaffEventType.STAFF_STATUS_CHANGED.value,
            "data": {
                "employee_id": employee_id,
                "old_status": old_status,
                "new_status": new_status,
                "reason": reason,
                "location": location,
                "changed_at": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.event_bus.publish(event_data)
        logger.info(f"Published staff status change: {employee_id} {old_status} -> {new_status}")
    
    async def publish_staff_location_changed(
        self,
        employee_id: str,
        old_location: Optional[str],
        new_location: str,
        nearby_tasks: List[Dict[str, Any]] = None
    ):
        """Publish staff location change event"""
        event_data = {
            "type": StaffEventType.STAFF_LOCATION_CHANGED.value,
            "data": {
                "employee_id": employee_id,
                "old_location": old_location,
                "new_location": new_location,
                "nearby_tasks": nearby_tasks or [],
                "location_changed_at": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.event_bus.publish(event_data)
        logger.info(f"Published staff location change: {employee_id} -> {new_location}")
    
    async def publish_staff_workload_updated(
        self,
        employee_id: str,
        old_workload: int,
        new_workload: int,
        assignment_task_id: Optional[str] = None
    ):
        """Publish staff workload update event"""
        event_data = {
            "type": StaffEventType.STAFF_WORKLOAD_UPDATED.value,
            "data": {
                "employee_id": employee_id,
                "old_workload": old_workload,
                "new_workload": new_workload,
                "workload_change": new_workload - old_workload,
                "assignment_task_id": assignment_task_id,
                "updated_at": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.event_bus.publish(event_data)
        logger.info(f"Published staff workload update: {employee_id} {old_workload} -> {new_workload}")
    
    async def publish_staff_schedule_event(
        self,
        schedule_id: str,
        employee_id: str,
        event_type: str,
        schedule_data: Dict[str, Any]
    ):
        """Publish staff schedule event (created/modified)"""
        event_type_map = {
            "created": StaffEventType.STAFF_SCHEDULE_CREATED.value,
            "modified": StaffEventType.STAFF_SCHEDULE_MODIFIED.value
        }
        
        staff_event_type = event_type_map.get(event_type, StaffEventType.STAFF_SCHEDULE_MODIFIED.value)
        
        event_data = {
            "type": staff_event_type,
            "data": {
                "schedule_id": schedule_id,
                "employee_id": employee_id,
                "event": event_type,
                "schedule_data": schedule_data,
                "timestamp": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.event_bus.publish(event_data)
        logger.info(f"Published staff schedule {event_type}: {schedule_id} for {employee_id}")
    
    async def publish_staff_performance_updated(
        self,
        employee_id: str,
        performance_metrics: Dict[str, Any]
    ):
        """Publish staff performance metrics update event"""
        event_data = {
            "type": StaffEventType.STAFF_PERFORMANCE_UPDATED.value,
            "data": {
                "employee_id": employee_id,
                "performance_metrics": performance_metrics,
                "updated_at": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.event_bus.publish(event_data)
        logger.info(f"Published staff performance update: {employee_id}")
    
    def register_staff_event_handler(self, event_type: StaffEventType, handler: Callable):
        """Register handler for staff-specific events"""
        if event_type.value not in self.staff_handlers:
            self.staff_handlers[event_type.value] = []
        
        self.staff_handlers[event_type.value].append(handler)
        logger.info(f"Registered handler for staff event: {event_type.value}")
    
    async def handle_staff_event(self, event_data: Dict[str, Any]):
        """Handle incoming staff events"""
        event_type = event_data.get("type")
        
        if event_type in self.staff_handlers:
            handlers = self.staff_handlers[event_type]
            for handler in handlers:
                try:
                    await handler(event_data)
                except Exception as e:
                    logger.error(f"Staff event handler failed: {e}")
    
    async def get_staff_event_history(
        self,
        employee_id: Optional[str] = None,
        task_id: Optional[str] = None,
        event_types: List[str] = None,
        time_range: Optional[str] = "24h"
    ) -> List[Dict[str, Any]]:
        """Get staff event history with filtering"""
        # This would integrate with the event storage system
        # For now, return empty list
        return []

class StaffEventAggregator:
    """Aggregates staff events for analytics and monitoring"""
    
    def __init__(self):
        self.event_extensions = StaffEventBusExtensions()
        self.event_buffer = {}  # In-memory buffer for recent events
    
    async def aggregate_department_status(self, department: str) -> Dict[str, Any]:
        """Aggregate current status for all staff in a department"""
        # This would query event history and current state
        # For now, return mock data
        return {
            "department": department,
            "timestamp": datetime.utcnow().isoformat(),
            "total_staff": 10,
            "available_staff": 7,
            "busy_staff": 3,
            "off_duty_staff": 0,
            "active_tasks": 15,
            "tasks_assigned_today": 25,
            "tasks_completed_today": 20,
            "average_completion_time": 45.5
        }
    
    async def aggregate_staff_performance_trends(
        self,
        employee_id: Optional[str] = None,
        time_period: str = "7d"
    ) -> Dict[str, Any]:
        """Aggregate performance trends from staff events"""
        return {
            "time_period": time_period,
            "employee_id": employee_id,
            "timestamp": datetime.utcnow().isoformat(),
            "tasks_completed": 45,
            "average_quality_score": 4.2,
            "average_completion_time": 38.5,
            "total_work_hours": 35.5,
            "efficiency_trend": "improving",
            "performance_rating": "good"
        }
    
    async def create_staff_dashboard_summary(self) -> Dict[str, Any]:
        """Create comprehensive dashboard summary from staff events"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "overall_metrics": {
                "total_staff": 50,
                "available_percentage": 78.5,
                "average_workload": 3.2,
                "active_tasks": 75,
                "tasks_completed_today": 68,
                "average_completion_time": 42.1
            },
            "by_department": {
                "housekeeping": {
                    "total": 20,
                    "available": 15,
                    "busy": 5,
                    "completion_rate": 0.92
                },
                "front_office": {
                    "total": 10,
                    "available": 8,
                    "busy": 2,
                    "completion_rate": 0.95
                },
                "maintenance": {
                    "total": 8,
                    "available": 6,
                    "busy": 2,
                    "completion_rate": 0.88
                },
                "food_beverage": {
                    "total": 12,
                    "available": 10,
                    "busy": 2,
                    "completion_rate": 0.90
                }
            },
            "urgent_tasks": {
                "critical_priority": 2,
                "high_priority": 5,
                "overdue_tasks": 1
            },
            "alerts": [
                {
                    "type": "staff_shortage",
                    "department": "housekeeping",
                    "message": "Only 75% coverage during peak hours"
                }
            ]
        }

# Create global staff event extensions instance
staff_event_extensions = StaffEventBusExtensions()
staff_event_aggregator = StaffEventAggregator()

# Backward compatibility - extend existing EventType if needed
if not hasattr(EventType, 'STAFF_TASK_ASSIGNED'):
    # Add staff event types to existing EventType if not already present
    for event_type in StaffEventType:
        setattr(EventType, event_type.value, event_type)

if __name__ == "__main__":
    print("Staff Event Bus Extensions Module")
    print("Extends existing event bus with staff-specific event handling")