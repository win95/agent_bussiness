"""
Chat-Workflow Integration Layer
Seamless integration between chat system and dynamic workflows
Provides workflow state management and execution tracking for chat context
"""

import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from uuid import uuid4

from workflows.dynamic.state import DynamicWorkflowState, create_default_state
from workflows.dynamic.graph import dynamic_app
from core.langchain_compat import RunnableConfig

logger = logging.getLogger(__name__)


class ChatWorkflowAdapter:
    """
    Adapter for integrating chat requests with dynamic workflow system
    Provides workflow execution with chat-specific context and state management
    """
    
    def __init__(self):
        self.dynamic_workflow = dynamic_app
        self.logger = logger
    
    async def execute_chat_workflow(
        self,
        chat_request: Dict[str, Any],
        department_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute dynamic workflow with chat-specific context
        
        Args:
            chat_request: Chat request with message, user, preferences
            department_context: Department information and agent context
        
        Returns:
            Workflow execution result with business outcome and metadata
        """
        try:
            # Create workflow state optimized for chat
            workflow_state = self._create_chat_workflow_state(
                chat_request, department_context
            )
            
            # Configure workflow for chat execution
            config = self._create_workflow_config(chat_request)
            
            # Execute workflow
            logger.info(f"Executing chat workflow: {chat_request.get('message', '')[:50]}...")
            
            execution_start = datetime.utcnow()
            result = await self.dynamic_workflow.ainvoke(workflow_state, config)
            execution_end = datetime.utcnow()
            
            # Extract business-relevant information
            business_outcome = self._extract_business_outcome(result)
            
            # Create execution metadata
            execution_metadata = {
                "workflow_id": config["configurable"]["thread_id"],
                "execution_time_ms": int((execution_end - execution_start).total_seconds() * 1000),
                "steps_executed": self._extract_execution_steps(result),
                "success": self._determine_execution_success(result),
                "business_outcome": business_outcome,
                "agent_assignments": self._extract_agent_assignments(result),
                "department_actions": self._extract_department_actions(result)
            }
            
            return {
                "success": execution_metadata["success"],
                "workflow_state": result,
                "metadata": execution_metadata,
                "response_suggestions": self._generate_response_suggestions(result, department_context)
            }
            
        except Exception as e:
            self.logger.error(f"Chat workflow execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "workflow_id": str(uuid4()),
                "metadata": {
                    "error": True,
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
    
    def _create_chat_workflow_state(
        self, 
        chat_request: Dict[str, Any], 
        department_context: Optional[Dict[str, Any]]
    ) -> DynamicWorkflowState:
        """
        Create workflow state optimized for chat processing
        
        Args:
            chat_request: Chat request details
            department_context: Department and agent context
        
        Returns:
            DynamicWorkflowState for chat execution
        """
        # Create base state
        base_state = create_default_state(
            request_text=chat_request.get("message", ""),
            request_source="chat",
            guest_language=chat_request.get("language", "en")
        )
        
        # Add chat-specific context
        chat_context = {
            "chat_mode": True,
            "user_id": chat_request.get("user_id"),
            "session_id": chat_request.get("session_id"),
            "message_id": chat_request.get("message_id"),
            "priority": int(chat_request.get("priority", 2)),
            "require_human_agent": chat_request.get("require_human_agent", False),
            "preferred_agent": chat_request.get("preferred_agent_id")
        }
        
        # Merge additional context
        additional_context = chat_request.get("additional_context", {})
        chat_context.update(additional_context)
        
        # Add department context if provided
        if department_context:
            base_state["department_context"] = {
                **department_context,
                "chat_context": chat_context
            }
        else:
            base_state["department_context"] = {"chat_context": chat_context}
        
        # Set workflow status for chat processing
        base_state["workflow_status"] = "received"
        base_state["flow_decision"] = "continue"
        
        return base_state
    
    def _create_workflow_config(self, chat_request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create workflow configuration for chat execution
        
        Args:
            chat_request: Chat request details
        
        Returns:
            LangGraph configuration with thread ID and metadata
        """
        thread_id = chat_request.get("thread_id") or str(uuid4())
        
        config = RunnableConfig(
            configurable={
                "thread_id": thread_id,
                "chat_mode": True,
                "priority": int(chat_request.get("priority", 2)),
                "max_execution_time_ms": chat_request.get("max_response_time_ms", 30000)
            }
        )
        
        return config
    
    def _extract_business_outcome(self, workflow_result: DynamicWorkflowState) -> Optional[str]:
        """
        Extract business-relevant outcome from workflow result
        
        Args:
            workflow_result: Complete workflow state after execution
        
        Returns:
            Business outcome string (booking_ref, task_id, etc.) or None
        """
        if workflow_result.get("workflow_status") == "completed":
            # Check for booking reference
            if workflow_result.get("booking_reference"):
                return f"booking_{workflow_result['booking_reference']}"
            
            # Check for created tasks
            executed_tasks = workflow_result.get("executed_tasks", [])
            if executed_tasks:
                task_ids = [task.get("task_id") for task in executed_tasks if task.get("task_id")]
                if task_ids:
                    return f"tasks_{','.join(task_ids[:3])}"  # First 3 tasks
            
            # Check for room assignments
            room_assignments = workflow_result.get("room_assignments", [])
            if room_assignments:
                return f"rooms_{len(room_assignments)}_assigned"
            
            # Check for guest notifications
            notifications = workflow_result.get("guest_notifications", [])
            if notifications:
                return f"notifications_{len(notifications)}_sent"
        
        return None
    
    def _extract_execution_steps(self, workflow_result: DynamicWorkflowState) -> List[Dict[str, Any]]:
        """
        Extract step-by-step execution information from workflow result
        
        Args:
            workflow_result: Complete workflow state
        
        Returns:
            List of execution steps with timing and status
        """
        steps = []
        
        # Add initial analysis step
        steps.append({
            "step": "initial_analysis",
            "status": "completed",
            "description": "Analyzed request and determined intent",
            "timestamp": workflow_result.get("created_at", datetime.utcnow().isoformat())
        })
        
        # Add agent assignment step if present
        if workflow_result.get("assigned_agent_id"):
            steps.append({
                "step": "agent_assignment",
                "status": "completed", 
                "description": f"Assigned to agent: {workflow_result.get('assigned_agent_name', 'Unknown')}",
                "agent_id": workflow_result.get("assigned_agent_id"),
                "timestamp": workflow_result.get("updated_at", datetime.utcnow().isoformat())
            })
        
        # Add task execution steps
        executed_tasks = workflow_result.get("executed_tasks", [])
        for i, task in enumerate(executed_tasks):
            steps.append({
                "step": f"task_execution_{i+1}",
                "status": "completed",
                "description": task.get("task_description", "Executed task"),
                "task_id": task.get("task_id"),
                "task_type": task.get("task_type", "unknown"),
                "timestamp": task.get("timestamp", datetime.utcnow().isoformat())
            })
        
        # Add completion step
        if workflow_result.get("workflow_status") == "completed":
            steps.append({
                "step": "workflow_completion",
                "status": "completed",
                "description": workflow_result.get("result_message", "Request completed successfully"),
                "timestamp": workflow_result.get("updated_at", datetime.utcnow().isoformat())
            })
        elif workflow_result.get("workflow_status") == "failed":
            steps.append({
                "step": "workflow_failure",
                "status": "failed", 
                "description": workflow_result.get("error_message", "Workflow failed"),
                "timestamp": workflow_result.get("updated_at", datetime.utcnow().isoformat())
            })
        
        return steps
    
    def _determine_execution_success(self, workflow_result: DynamicWorkflowState) -> bool:
        """
        Determine if workflow execution was successful
        
        Args:
            workflow_result: Complete workflow state
        
        Returns:
            True if successful, False otherwise
        """
        status = workflow_result.get("workflow_status", "")
        return status in ["completed", "pending_human"]
    
    def _extract_agent_assignments(self, workflow_result: DynamicWorkflowState) -> List[Dict[str, Any]]:
        """
        Extract agent assignment information from workflow result
        
        Args:
            workflow_result: Complete workflow state
        
        Returns:
            List of agent assignments with details
        """
        assignments = []
        
        if workflow_result.get("assigned_agent_id"):
            assignments.append({
                "agent_id": workflow_result.get("assigned_agent_id"),
                "agent_name": workflow_result.get("assigned_agent_name"),
                "department": workflow_result.get("department_context", {}).get("target_department"),
                "role": workflow_result.get("assigned_agent_role", "agent"),
                "assignment_timestamp": workflow_result.get("updated_at"),
                "capabilities": workflow_result.get("agent_capabilities", [])
            })
        
        # Add parallel task assignments if present
        parallel_tasks = workflow_result.get("parallel_tasks", [])
        for task in parallel_tasks:
            if task.get("assigned_agent_id"):
                assignments.append({
                    "agent_id": task.get("assigned_agent_id"),
                    "agent_name": task.get("assigned_agent_name"),
                    "department": task.get("department"),
                    "role": task.get("agent_role", "support_agent"),
                    "task_id": task.get("task_id"),
                    "assignment_timestamp": task.get("timestamp"),
                    "capabilities": task.get("agent_capabilities", [])
                })
        
        return assignments
    
    def _extract_department_actions(self, workflow_result: DynamicWorkflowState) -> List[Dict[str, Any]]:
        """
        Extract department-specific actions from workflow result
        
        Args:
            workflow_result: Complete workflow state
        
        Returns:
            List of department actions and their outcomes
        """
        actions = []
        
        # Extract actions from executed tasks
        executed_tasks = workflow_result.get("executed_tasks", [])
        for task in executed_tasks:
            action = {
                "action_type": task.get("task_type", "unknown"),
                "department": task.get("department", "unknown"),
                "description": task.get("task_description", ""),
                "status": task.get("status", "completed"),
                "outcome": task.get("outcome", "success"),
                "timestamp": task.get("timestamp")
            }
            actions.append(action)
        
        # Add business rule validations if present
        if workflow_result.get("business_rules_applied"):
            rules_applied = workflow_result.get("business_rules_applied", [])
            for rule in rules_applied:
                actions.append({
                    "action_type": "business_rule_validation",
                    "department": rule.get("department", "management"),
                    "description": rule.get("rule_description", ""),
                    "status": rule.get("status", "applied"),
                    "outcome": rule.get("validation_result", "passed"),
                    "timestamp": rule.get("timestamp")
                })
        
        return actions
    
    def _generate_response_suggestions(
        self, 
        workflow_result: DynamicWorkflowState, 
        department_context: Optional[Dict[str, Any]]
    ) -> List[str]:
        """
        Generate contextual response suggestions based on workflow result
        
        Args:
            workflow_result: Complete workflow state
            department_context: Department and agent context
        
        Returns:
            List of relevant suggestions for the user
        """
        suggestions = []
        
        # Add workflow completion suggestions
        if workflow_result.get("workflow_status") == "completed":
            suggestions.append("Your request has been processed successfully")
            
            # Add specific suggestions based on executed tasks
            executed_tasks = workflow_result.get("executed_tasks", [])
            if any(task.get("task_type") == "reservation" for task in executed_tasks):
                suggestions.append("Check your email for booking confirmation")
                suggestions.append("Arrival information has been sent to your phone")
            
            if any(task.get("task_type") == "maintenance" for task in executed_tasks):
                suggestions.append("Maintenance team will notify you when on the way")
                suggestions.append("Emergency contacts available 24/7")
        
        # Add pending human input suggestions
        elif workflow_result.get("workflow_status") == "pending_human":
            suggestions.append("Your request requires additional information")
            suggestions.append("A human agent will contact you shortly")
            suggestions.append("You can provide more details to expedite processing")
        
        # Add error recovery suggestions
        elif workflow_result.get("workflow_status") == "failed":
            suggestions.append("Please try again or contact support directly")
            suggestions.append("You can request human agent assistance")
            suggestions.append("Check your request details and try again")
        
        # Add department-specific suggestions
        if department_context and department_context.get("target_department"):
            dept = department_context.get("target_department")
            if dept == "FD":
                suggestions.append("Have your ID ready for check-in")
                suggestions.append("Check-in starts at 3:00 PM")
            elif dept == "HK":
                suggestions.append("Room cleaning typically takes 30 minutes")
                suggestions.append("Extra amenities available upon request")
            elif dept == "MT":
                suggestions.append("Emergency maintenance available 24/7")
                suggestions.append("Non-urgent issues handled within 4 hours")
        
        return suggestions[:8]  # Limit to 8 suggestions


class ChatWorkflowManager:
    """
    High-level manager for chat-workflow integration
    Provides workflow state persistence and execution tracking
    """
    
    def __init__(self):
        self.adapter = ChatWorkflowAdapter()
        self.active_workflows: Dict[str, Dict[str, Any]] = {}
        self.logger = logger
    
    async def execute_chat_workflow(
        self,
        chat_request: Dict[str, Any],
        department_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute chat workflow with tracking and state management
        
        Args:
            chat_request: Chat request details
            department_context: Department and agent context
        
        Returns:
            Enhanced workflow execution result with tracking information
        """
        try:
            # Execute workflow through adapter
            result = await self.adapter.execute_chat_workflow(chat_request, department_context)
            
            # Track execution
            workflow_id = result.get("metadata", {}).get("workflow_id")
            if workflow_id:
                self.active_workflows[workflow_id] = {
                    "chat_request": chat_request,
                    "department_context": department_context,
                    "execution_result": result,
                    "started_at": datetime.utcnow().isoformat(),
                    "last_updated": datetime.utcnow().isoformat()
                }
            
            # Add execution tracking to result
            result["tracking"] = {
                "workflow_id": workflow_id,
                "tracked": workflow_id in self.active_workflows,
                "execution_count": len(self.active_workflows)
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Chat workflow management failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "tracking": {"tracked": False}
            }
    
    async def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status and details of tracked workflow
        
        Args:
            workflow_id: Workflow identifier
        
        Returns:
            Workflow tracking information or None if not found
        """
        return self.active_workflows.get(workflow_id)
    
    async def update_workflow_tracking(
        self, 
        workflow_id: str, 
        updates: Dict[str, Any]
    ) -> bool:
        """
        Update tracking information for active workflow
        
        Args:
            workflow_id: Workflow identifier
            updates: Updates to apply
        
        Returns:
            True if updated, False if not found
        """
        if workflow_id in self.active_workflows:
            self.active_workflows[workflow_id].update(updates)
            self.active_workflows[workflow_id]["last_updated"] = datetime.utcnow().isoformat()
            return True
        return False
    
    async def cleanup_completed_workflows(self, max_age_hours: int = 24) -> int:
        """
        Clean up completed workflow tracking records
        
        Args:
            max_age_hours: Maximum age in hours to keep records
        
        Returns:
            Number of workflows cleaned up
        """
        cutoff_time = datetime.utcnow()
        current_workflows = list(self.active_workflows.keys())
        
        for workflow_id in current_workflows:
            workflow_info = self.active_workflows[workflow_id]
            if workflow_id in self.active_workflows:  # Check still exists
                started_at = datetime.fromisoformat(workflow_info.get("started_at", ""))
                age_hours = (cutoff_time - started_at).total_seconds() / 3600
                
                if age_hours > max_age_hours:
                    # Check if workflow is complete
                    execution_result = workflow_info.get("execution_result", {})
                    if execution_result.get("success") or execution_result.get("metadata", {}).get("workflow_status") in ["completed", "failed"]:
                        del self.active_workflows[workflow_id]
                        logger.debug(f"Cleaned up completed workflow: {workflow_id}")
        
        return len(current_workflows) - len(self.active_workflows)


# Global workflow manager instance
chat_workflow_manager = ChatWorkflowManager()