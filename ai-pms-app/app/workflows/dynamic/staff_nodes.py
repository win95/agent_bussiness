# app/workflows/dynamic/staff_nodes.py
"""
Staff Assignment Workflow Nodes - LangGraph nodes for staff task integration.
Intelligent staff task assignment and monitoring within dynamic hotel workflows.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .state import DynamicWorkflowState
from ..agents.staff_agent_manager import staff_agent_manager
from ..assignment.staff_assignment_engine import staff_assignment_engine
from ..status.staff_status_tracker import staff_status_tracker
from ..core.neo4j_schemas_staff import StaffTaskStatus, StaffDepartment

logger = logging.getLogger(__name__)

async def assign_staff_task(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: Assign task to appropriate staff member using AI scoring
    """
    logger.info(f"Assigning staff task for request: {state.get('request_text', '')}")
    
    try:
        # Extract task requirements from workflow state
        task_requirements = _extract_task_requirements(state)
        
        if not task_requirements.get("task_type"):
            state["workflow_status"] = "staff_assignment_failed"
            state["error_message"] = "No staff task type specified"
            return state
        
        # Check if this is a staff-specific task
        if not _is_staff_task(task_requirements.get("task_type")):
            state["workflow_status"] = "no_staff_task_required"
            return state
        
        # Get assignment recommendations
        recommendations = await staff_assignment_engine.get_assignment_recommendations(
            task_requirements, num_recommendations=3
        )
        
        if not recommendations:
            state["workflow_status"] = "no_available_staff"
            state["pending_human"] = True
            state["human_input_required"] = ["No available staff for task - manual assignment needed"]
            return state
        
        # Assign to top recommendation
        optimal_staff = recommendations[0]
        
        # Create task assignment
        assignment_result = await staff_agent_manager.assign_task_to_staff(
            task_requirements=task_requirements,
            preferred_employee_id=optimal_staff["employee_id"]
        )
        
        if assignment_result["status"] != "assigned":
            state["workflow_status"] = "staff_assignment_failed"
            state["error_message"] = f"Assignment failed: {assignment_result.get('error', 'Unknown error')}"
            return state
        
        # Update workflow state with assignment details
        state["staff_assignments"] = [assignment_result]
        state["staff_task_id"] = assignment_result["task_id"]
        state["assigned_staff_id"] = optimal_staff["employee_id"]
        state["staff_assignment_score"] = optimal_staff["total_score"]
        state["workflow_status"] = "staff_assigned"
        state["pending_human"] = True  # Wait for staff to complete task
        state["updated_at"] = datetime.utcnow().isoformat()
        
        # Log assignment details
        logger.info(f"Staff task assigned: {assignment_result['task_id']} "
                   f"to {optimal_staff['employee_id']} with score {optimal_staff['total_score']:.3f}")
        
        return state
        
    except Exception as e:
        logger.error(f"Staff task assignment failed: {e}")
        state["workflow_status"] = "staff_assignment_failed"
        state["error_message"] = str(e)
        state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
        return state

async def monitor_staff_progress(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: Monitor staff task completion and status updates
    """
    if not state.get("staff_task_id"):
        state["workflow_status"] = "no_staff_task_to_monitor"
        return state
    
    task_id = state["staff_task_id"]
    employee_id = state.get("assigned_staff_id")
    
    try:
        # Get current task progress
        task_progress = await staff_status_tracker.get_task_progress(
            task_id, include_history=False
        )
        
        if not task_progress:
            state["workflow_status"] = "staff_task_not_found"
            state["error_message"] = f"Task {task_id} not found"
            return state
        
        # Update workflow state with progress information
        state["staff_progress"] = {
            "task_id": task_progress.task_id,
            "employee_id": task_progress.employee_id,
            "status": task_progress.status.value,
            "progress_percentage": task_progress.progress_percentage,
            "estimated_completion": task_progress.estimated_completion.isoformat() if task_progress.estimated_completion else None,
            "notes": task_progress.notes,
            "last_updated": task_progress.last_updated.isoformat()
        }
        
        # Check task completion status
        if task_progress.status == StaffTaskStatus.COMPLETED:
            state["workflow_status"] = "staff_task_completed"
            state["staff_completion_time"] = task_progress.last_updated.isoformat()
            state["result_message"] = f"✅ Staff task {task_id} completed successfully"
            
            # Get quality score if available
            if task_progress.notes and "quality_score" in task_progress.notes:
                state["staff_quality_score"] = task_progress.notes["quality_score"]
            
            logger.info(f"Staff task completed: {task_id} by {employee_id}")
            
        elif task_progress.status == StaffTaskStatus.FAILED:
            state["workflow_status"] = "staff_task_failed"
            state["error_message"] = f"Staff task {task_id} failed"
            state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
            
            logger.warning(f"Staff task failed: {task_id} by {employee_id}")
            
        elif task_progress.status == StaffTaskStatus.CANCELLED:
            state["workflow_status"] = "staff_task_cancelled"
            state["result_message"] = f"Staff task {task_id} was cancelled"
            
        else:
            # Task still in progress, continue monitoring
            state["workflow_status"] = "monitoring_staff_task"
            state["pending_human"] = True
        
        state["updated_at"] = datetime.utcnow().isoformat()
        return state
        
    except Exception as e:
        logger.error(f"Staff progress monitoring failed: {e}")
        state["workflow_status"] = "staff_monitoring_failed"
        state["error_message"] = str(e)
        state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
        return state

async def validate_staff_task_request(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: Validate staff task request before assignment
    """
    task_requirements = _extract_task_requirements(state)
    
    validation_result = {
        "is_valid": True,
        "errors": [],
        "warnings": []
    }
    
    # Validate required fields
    if not task_requirements.get("task_type"):
        validation_result["errors"].append("Task type is required")
    
    if not task_requirements.get("department"):
        validation_result["errors"].append("Department is required")
    
    # Validate task type
    valid_task_types = [
        "room_cleaning", "maintenance", "guest_service", 
        "food_beverage", "security", "concierge"
    ]
    
    if (task_requirements.get("task_type") not in valid_task_types and 
        not task_requirements.get("task_type", "").startswith("custom_")):
        validation_result["errors"].append(f"Invalid task type: {task_requirements.get('task_type')}")
    
    # Validate department
    valid_departments = [dept.value for dept in StaffDepartment]
    if task_requirements.get("department") not in valid_departments:
        validation_result["errors"].append(f"Invalid department: {task_requirements.get('department')}")
    
    # Validate duration
    duration = task_requirements.get("estimated_duration", 30)
    if duration <= 0 or duration > 480:  # Max 8 hours
        validation_result["errors"].append("Task duration must be between 1 minute and 8 hours")
    
    # Set validation status
    state["staff_task_validation"] = validation_result
    
    if validation_result["errors"]:
        state["workflow_status"] = "staff_task_validation_failed"
        state["error_message"] = "; ".join(validation_result["errors"])
    else:
        state["workflow_status"] = "staff_task_validated"
    
    state["updated_at"] = datetime.utcnow().isoformat()
    return state

async def analyze_staff_performance_impact(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: Analyze performance impact of staff task assignment
    """
    if not state.get("assigned_staff_id"):
        state["workflow_status"] = "no_staff_assignment_to_analyze"
        return state
    
    employee_id = state["assigned_staff_id"]
    task_requirements = _extract_task_requirements(state)
    
    try:
        # Analyze assignment impact
        impact_analysis = await staff_assignment_engine.analyze_assignment_impact(
            employee_id, task_requirements
        )
        
        state["staff_assignment_impact"] = impact_analysis
        
        # Check for potential issues
        warnings = []
        
        if impact_analysis.get("workload_increase_percentage", 0) > 50:
            warnings.append("High workload increase - may affect performance")
        
        if impact_analysis.get("skill_match_score", 0) < 0.7:
            warnings.append("Low skill match - may require supervision")
        
        if impact_analysis.get("schedule_conflicts"):
            warnings.append("Schedule conflicts detected")
        
        state["staff_impact_warnings"] = warnings
        
        if warnings:
            state["workflow_status"] = "staff_assignment_has_warnings"
        else:
            state["workflow_status"] = "staff_assignment_optimal"
        
        state["updated_at"] = datetime.utcnow().isoformat()
        return state
        
    except Exception as e:
        logger.error(f"Staff performance impact analysis failed: {e}")
        state["workflow_status"] = "staff_impact_analysis_failed"
        state["error_message"] = str(e)
        return state

# Helper functions

def _extract_task_requirements(state: DynamicWorkflowState) -> Dict[str, Any]:
    """Extract task requirements from workflow state"""
    action_params = state.get("action_params", {})
    
    # Handle both direct task specification and LLM analysis
    task_requirements = {
        "task_type": action_params.get("task_type") or state.get("staff_task_type"),
        "title": action_params.get("title") or f"Task from request: {state.get('request_text', '')[:50]}",
        "description": action_params.get("description") or state.get("request_text", ""),
        "priority": action_params.get("priority", "medium"),
        "department": action_params.get("department") or _infer_department(state),
        "required_skills": action_params.get("required_skills", []) or _extract_skills_from_request(state),
        "location": action_params.get("location") or _extract_location_from_request(state),
        "estimated_duration": action_params.get("duration", 30),  # Default 30 minutes
        "created_by": state.get("assigned_agent_id") or "workflow_system"
    }
    
    return task_requirements

def _is_staff_task(task_type: str) -> bool:
    """Check if task type requires staff assignment"""
    staff_task_patterns = [
        "clean", "maintenance", "repair", "service", "deliver", 
        "inspect", "check", "setup", "prepare", "assist",
        "housekeeping", "security", "concierge", "bell"
    ]
    
    task_type_lower = (task_type or "").lower()
    
    # Direct task type match
    if task_type_lower in ["room_cleaning", "maintenance", "guest_service", "food_beverage", "security"]:
        return True
    
    # Pattern matching for natural language requests
    return any(pattern in task_type_lower for pattern in staff_task_patterns)

def _infer_department(state: DynamicWorkflowState) -> Optional[str]:
    """Infer department from request context"""
    request_text = state.get("request_text", "").lower()
    
    # Department keyword mapping
    department_keywords = {
        "housekeeping": ["room", "clean", "towel", "linen", "housekeep", "maid"],
        "front_office": ["check", "reception", "front desk", "bell", "concierge"],
        "food_beverage": ["food", "drink", "restaurant", "bar", "room service", "dining"],
        "maintenance": ["repair", "fix", "broken", "maintenance", "technical"],
        "security": ["security", "safety", "emergency", "guard"]
    }
    
    for department, keywords in department_keywords.items():
        if any(keyword in request_text for keyword in keywords):
            return department
    
    # Default to front office if no clear indication
    return "front_office"

def _extract_skills_from_request(state: DynamicWorkflowState) -> List[str]:
    """Extract required skills from natural language request"""
    request_text = state.get("request_text", "").lower()
    
    # Simple skill keyword extraction
    skill_keywords = {
        "cleaning": ["clean", "tidy", "organize"],
        "maintenance": ["repair", "fix", "broken"],
        "customer_service": ["help", "assist", "guest", "customer"],
        "security": ["security", "safety", "emergency"],
        "multilingual": ["spanish", "french", "german", "chinese"],
        "technical": ["tv", "wifi", "internet", "plumbing", "electrical"]
    }
    
    found_skills = []
    for skill, keywords in skill_keywords.items():
        if any(keyword in request_text for keyword in keywords):
            found_skills.append(skill)
    
    return found_skills

def _extract_location_from_request(state: DynamicWorkflowState) -> Optional[str]:
    """Extract location from natural language request"""
    request_text = state.get("request_text", "").lower()
    
    # Simple location patterns
    location_patterns = [
        r"room\s*(\d+)",
        r"floor\s*(\d+)",
        r"(?:in|at|to)\s+([a-z]+\s*\d*)",
    ]
    
    import re
    
    for pattern in location_patterns:
        match = re.search(pattern, request_text)
        if match:
            return match.group(1).strip()
    
    return None

# Node factory function for easy integration
def get_staff_workflow_nodes():
    """Get all staff workflow nodes for LangGraph integration"""
    return {
        "assign_staff_task": assign_staff_task,
        "monitor_staff_progress": monitor_staff_progress,
        "validate_staff_task_request": validate_staff_task_request,
        "analyze_staff_performance_impact": analyze_staff_performance_impact
    }

if __name__ == "__main__":
    print("Staff Workflow Nodes Module")
    print("Provides LangGraph nodes for staff task assignment and monitoring")