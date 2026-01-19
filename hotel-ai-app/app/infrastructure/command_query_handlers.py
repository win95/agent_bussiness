"""
Command and Query Handlers for CQRS

Implementation of command and query handlers for event sourcing system.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

from .event_sourcing import Command, Query, DomainEvent
from .aggregates import StaffMemberAggregate, TaskAggregate, StaffStatus, TaskStatus, TaskPriority

logger = logging.getLogger(__name__)

class CommandHandler:
    """Base command handler."""
    
    def __init__(self, event_store):
        self.event_store = event_store
        self.aggregates: Dict[str, Any] = {}
    
    async def get_aggregate(self, aggregate_type: str, aggregate_id: str):
        """Get aggregate from store."""
        key = f"{aggregate_type}:{aggregate_id}"
        
        if key not in self.aggregates:
            if aggregate_type == "staff_member":
                self.aggregates[key] = StaffMemberAggregate(aggregate_id)
            elif aggregate_type == "task":
                self.aggregates[key] = TaskAggregate(aggregate_id)
            else:
                raise ValueError(f"Unknown aggregate type: {aggregate_type}")
            
            # Load events from store
            events = await self.event_store.get_events(aggregate_id)
            self.aggregates[key].load_from_history(events)
        
        return self.aggregates[key]

class StaffCommandHandler(CommandHandler):
    """Staff command handler."""
    
    async def handle_create_staff_member(self, command: Command) -> List[DomainEvent]:
        """Handle create staff member command."""
        data = command.data
        
        # Create aggregate
        aggregate = StaffMemberAggregate.create(
            name=data["name"],
            email=data["email"],
            position=data["position"],
            department=data["department"],
            hire_date=datetime.fromisoformat(data["hire_date"]) if data.get("hire_date") else None
        )
        
        # Get events
        events = aggregate.get_uncommitted_events()
        
        # Save to store
        await self.event_store.save_events(events)
        
        # Mark as committed
        aggregate.mark_events_as_committed()
        
        logger.info(f"Created staff member: {aggregate.aggregate_id}")
        return events
    
    async def handle_update_staff_member(self, command: Command) -> List[DomainEvent]:
        """Handle update staff member command."""
        aggregate_id = command.aggregate_id
        expected_version = command.expected_version
        
        # Get aggregate
        aggregate = await self.get_aggregate("staff_member", aggregate_id)
        
        # Update details
        data = command.data
        aggregate.update_details(
            name=data.get("name"),
            email=data.get("email"),
            position=data.get("position"),
            department=data.get("department")
        )
        
        # Get events
        events = aggregate.get_uncommitted_events()
        
        # Save to store
        await self.event_store.save_events(events, expected_version)
        
        # Mark as committed
        aggregate.mark_events_as_committed()
        
        logger.info(f"Updated staff member: {aggregate_id}")
        return events
    
    async def handle_change_staff_status(self, command: Command) -> List[DomainEvent]:
        """Handle change staff status command."""
        aggregate_id = command.aggregate_id
        expected_version = command.expected_version
        
        # Get aggregate
        aggregate = await self.get_aggregate("staff_member", aggregate_id)
        
        # Change status
        data = command.data
        new_status = StaffStatus(data["new_status"])
        reason = data.get("reason")
        
        aggregate.change_status(new_status, reason)
        
        # Get events
        events = aggregate.get_uncommitted_events()
        
        # Save to store
        await self.event_store.save_events(events, expected_version)
        
        # Mark as committed
        aggregate.mark_events_as_committed()
        
        logger.info(f"Changed staff status: {aggregate_id} -> {new_status.value}")
        return events
    
    async def handle_record_performance(self, command: Command) -> List[DomainEvent]:
        """Handle record performance command."""
        aggregate_id = command.aggregate_id
        expected_version = command.expected_version
        
        # Get aggregate
        aggregate = await self.get_aggregate("staff_member", aggregate_id)
        
        # Record performance
        data = command.data
        aggregate.record_performance(
            performance_metrics=data["performance_metrics"],
            period=data["period"],
            evaluator_id=data.get("evaluator_id")
        )
        
        # Get events
        events = aggregate.get_uncommitted_events()
        
        # Save to store
        await self.event_store.save_events(events, expected_version)
        
        # Mark as committed
        aggregate.mark_events_as_committed()
        
        logger.info(f"Recorded performance: {aggregate_id}")
        return events

class TaskCommandHandler(CommandHandler):
    """Task command handler."""
    
    async def handle_create_task(self, command: Command) -> List[DomainEvent]:
        """Handle create task command."""
        data = command.data
        
        # Create aggregate
        aggregate = TaskAggregate.create(
            title=data["title"],
            description=data["description"],
            priority=TaskPriority(data.get("priority", "normal")),
            due_date=datetime.fromisoformat(data["due_date"]) if data.get("due_date") else None,
            created_by=data.get("created_by")
        )
        
        # Get events
        events = aggregate.get_uncommitted_events()
        
        # Save to store
        await self.event_store.save_events(events)
        
        # Mark as committed
        aggregate.mark_events_as_committed()
        
        logger.info(f"Created task: {aggregate.task_id}")
        return events
    
    async def handle_assign_task(self, command: Command) -> List[DomainEvent]:
        """Handle assign task command."""
        aggregate_id = command.aggregate_id
        expected_version = command.expected_version
        
        # Get aggregate
        aggregate = await self.get_aggregate("task", aggregate_id)
        
        # Assign task
        data = command.data
        assigned_to = data["assigned_to"]
        assigned_by = data["assigned_by"]
        
        aggregate.assign_to(assigned_to, assigned_by)
        
        # Get events
        events = aggregate.get_uncommitted_events()
        
        # Save to store
        await self.event_store.save_events(events, expected_version)
        
        # Mark as committed
        aggregate.mark_events_as_committed()
        
        logger.info(f"Assigned task: {aggregate.task_id} -> {assigned_to}")
        return events
    
    async def handle_change_task_status(self, command: Command) -> List[DomainEvent]:
        """Handle change task status command."""
        aggregate_id = command.aggregate_id
        expected_version = command.expected_version
        
        # Get aggregate
        aggregate = await self.get_aggregate("task", aggregate_id)
        
        # Change status
        data = command.data
        new_status = TaskStatus(data["new_status"])
        changed_by = data["changed_by"]
        
        aggregate.change_status(new_status, changed_by)
        
        # Get events
        events = aggregate.get_uncommitted_events()
        
        # Save to store
        await self.event_store.save_events(events, expected_version)
        
        # Mark as committed
        aggregate.mark_events_as_committed()
        
        logger.info(f"Changed task status: {aggregate.task_id} -> {new_status.value}")
        return events

class QueryHandler:
    """Base query handler."""
    
    def __init__(self, event_store):
        self.event_store = event_store
        self.read_models: Dict[str, Any] = {}
    
    async def get_aggregate_state(self, aggregate_type: str, aggregate_id: str) -> Dict[str, Any]:
        """Get aggregate state from events."""
        events = await self.event_store.get_events(aggregate_id)
        
        if not events:
            return {}
        
        if aggregate_type == "staff_member":
            aggregate = StaffMemberAggregate(aggregate_id)
            aggregate.load_from_history(events)
        elif aggregate_type == "task":
            aggregate = TaskAggregate(aggregate_id)
            aggregate.load_from_history(events)
        else:
            raise ValueError(f"Unknown aggregate type: {aggregate_type}")
        
        # Convert to dictionary
        state = {
            "aggregate_id": aggregate.aggregate_id,
            "version": aggregate.version,
            "created_at": aggregate.created_at.isoformat() if aggregate.created_at else None,
            "updated_at": aggregate.updated_at.isoformat() if aggregate.updated_at else None
        }
        
        # Add type-specific fields
        if isinstance(aggregate, StaffMemberAggregate):
            state.update({
                "name": aggregate.name,
                "email": aggregate.email,
                "position": aggregate.position,
                "department": aggregate.department,
                "status": aggregate.status.value,
                "hire_date": aggregate.hire_date.isoformat() if aggregate.hire_date else None,
                "performance_records": aggregate.performance_records,
                "active_tasks": aggregate.active_tasks
            })
        elif isinstance(aggregate, TaskAggregate):
            state.update({
                "task_id": aggregate.task_id,
                "title": aggregate.title,
                "description": aggregate.description,
                "status": aggregate.status.value,
                "priority": aggregate.priority.value,
                "due_date": aggregate.due_date.isoformat() if aggregate.due_date else None,
                "assigned_to": aggregate.assigned_to,
                "created_by": aggregate.created_by,
                "completed_at": aggregate.completed_at.isoformat() if aggregate.completed_at else None,
                "assignment_history": aggregate.assignment_history
            })
        
        return state

class StaffQueryHandler(QueryHandler):
    """Staff query handler."""
    
    async def handle_get_staff_member(self, query: Query) -> Dict[str, Any]:
        """Handle get staff member query."""
        staff_id = query.parameters["staff_id"]
        
        state = await self.get_aggregate_state("staff_member", staff_id)
        
        if not state:
            return {"error": "Staff member not found"}
        
        return state
    
    async def handle_list_staff_members(self, query: Query) -> List[Dict[str, Any]]:
        """Handle list staff members query."""
        # Get all staff member events
        events = await self.event_store.get_events_by_type("staff_member_created")
        
        # Extract staff member IDs
        staff_ids = [event.metadata.aggregate_id for event in events]
        
        # Get states
        staff_members = []
        for staff_id in staff_ids:
            state = await self.get_aggregate_state("staff_member", staff_id)
            if state:
                staff_members.append(state)
        
        # Apply filters
        filters = query.parameters.get("filters", {})
        if "department" in filters:
            staff_members = [s for s in staff_members if s["department"] == filters["department"]]
        if "status" in filters:
            staff_members = [s for s in staff_members if s["status"] == filters["status"]]
        
        return staff_members
    
    async def handle_get_staff_performance(self, query: Query) -> Dict[str, Any]:
        """Handle get staff performance query."""
        staff_id = query.parameters["staff_id"]
        
        state = await self.get_aggregate_state("staff_member", staff_id)
        
        if not state:
            return {"error": "Staff member not found"}
        
        return {
            "staff_id": staff_id,
            "performance_records": state.get("performance_records", [])
        }

class TaskQueryHandler(QueryHandler):
    """Task query handler."""
    
    async def handle_get_task(self, query: Query) -> Dict[str, Any]:
        """Handle get task query."""
        task_id = query.parameters.get("task_id") or query.aggregate_id
        
        state = await self.get_aggregate_state("task", task_id)
        
        if not state:
            return {"error": "Task not found"}
        
        return state
    
    async def handle_list_tasks(self, query: Query) -> List[Dict[str, Any]]:
        """Handle list tasks query."""
        # Get all task events
        events = await self.event_store.get_events_by_type("task_created")
        
        # Extract task IDs
        task_ids = [event.data["task_id"] for event in events]
        
        # Get states
        tasks = []
        for task_id in task_ids:
            state = await self.get_aggregate_state("task", task_id)
            if state:
                tasks.append(state)
        
        # Apply filters
        filters = query.parameters.get("filters", {})
        if "status" in filters:
            tasks = [t for t in tasks if t["status"] == filters["status"]]
        if "assigned_to" in filters:
            tasks = [t for t in tasks if t["assigned_to"] == filters["assigned_to"]]
        if "priority" in filters:
            tasks = [t for t in tasks if t["priority"] == filters["priority"]]
        
        return tasks
    
    async def handle_get_staff_tasks(self, query: Query) -> List[Dict[str, Any]]:
        """Handle get staff tasks query."""
        staff_id = query.parameters["staff_id"]
        
        # Get all tasks
        tasks = await self.handle_list_tasks(Query(
            query_type="list_tasks",
            parameters={}
        ))
        
        # Filter by assigned staff
        staff_tasks = [t for t in tasks if t.get("assigned_to") == staff_id]
        
        return staff_tasks

# Command and Query Handler Factory
class HandlerFactory:
    """Factory for creating command and query handlers."""
    
    def __init__(self, event_store):
        self.event_store = event_store
        self.staff_command_handler = StaffCommandHandler(event_store)
        self.task_command_handler = TaskCommandHandler(event_store)
        self.staff_query_handler = StaffQueryHandler(event_store)
        self.task_query_handler = TaskQueryHandler(event_store)
    
    def get_command_handler(self, command_type: str):
        """Get command handler by type."""
        if command_type == "create_staff_member":
            return self.staff_command_handler.handle_create_staff_member
        elif command_type == "update_staff_member":
            return self.staff_command_handler.handle_update_staff_member
        elif command_type == "change_staff_status":
            return self.staff_command_handler.handle_change_staff_status
        elif command_type == "record_performance":
            return self.staff_command_handler.handle_record_performance
        elif command_type == "create_task":
            return self.task_command_handler.handle_create_task
        elif command_type == "assign_task":
            return self.task_command_handler.handle_assign_task
        elif command_type == "change_task_status":
            return self.task_command_handler.handle_change_task_status
        else:
            raise ValueError(f"Unknown command type: {command_type}")
    
    def get_query_handler(self, query_type: str):
        """Get query handler by type."""
        if query_type == "get_staff_member":
            return self.staff_query_handler.handle_get_staff_member
        elif query_type == "list_staff_members":
            return self.staff_query_handler.handle_list_staff_members
        elif query_type == "get_staff_performance":
            return self.staff_query_handler.handle_get_staff_performance
        elif query_type == "get_task":
            return self.task_query_handler.handle_get_task
        elif query_type == "list_tasks":
            return self.task_query_handler.handle_list_tasks
        elif query_type == "get_staff_tasks":
            return self.task_query_handler.handle_get_staff_tasks
        else:
            raise ValueError(f"Unknown query type: {query_type}")