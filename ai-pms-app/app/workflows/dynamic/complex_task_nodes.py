# app/workflows/dynamic/complex_task_nodes.py
"""
Enhanced LangGraph nodes for complex task management with AI decomposition,
multi-staff assignment, and service pricing integration.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .state import DynamicWorkflowState
from ..composition.task_decomposer import ai_task_decomposer
from ..assignment.multi_staff_assignment_engine import multi_staff_assignment_engine
from ..pricing.service_pricing_engine import service_pricing_engine
from ..core.neo4j_schemas_complex import (
    TaskLevel, TaskStatus, StaffRole
)

logger = logging.getLogger(__name__)

async def decompose_main_task(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: AI-powered task decomposition with subtask creation
    """
    logger.info(f"Decomposing main task: {state.get('request_text', '')}")
    
    try:
        # Extract main task requirements
        main_task_request = _extract_main_task_request(state)
        
        if not _should_decompose_task(main_task_request):
            state["workflow_status"] = "no_decomposition_needed"
            return state
        
        # AI decompose main task into subtasks
        decomposition_result = await ai_task_decomposer.decompose_main_task(main_task_request)
        
        if not decomposition_result.subtasks:
            state["workflow_status"] = "decomposition_failed"
            state["error_message"] = "No subtasks generated"
            return state
        
        # Store decomposition results in workflow state
        state["main_task_id"] = main_task_request["task_id"]
        state["subtask_ids"] = [subtask["task_id"] for subtask in decomposition_result.subtasks]
        state["task_dependencies"] = decomposition_result.dependencies
        state["decomposition_confidence"] = decomposition_result.decomposition_confidence
        state["estimated_total_duration"] = decomposition_result.estimated_total_duration
        
        # Update workflow status
        state["workflow_status"] = "task_decomposed"
        state["updated_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"Main task decomposed: {main_task_request['task_id']} -> {len(decomposition_result.subtasks)} subtasks")
        
        return state
        
    except Exception as e:
        logger.error(f"Task decomposition failed: {e}")
        state["workflow_status"] = "decomposition_failed"
        state["error_message"] = str(e)
        state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
        return state

async def assign_team_to_task(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: Assign optimal team to complex task with multi-staff coordination
    """
    logger.info(f"Assigning team to task: {state.get('main_task_id', '')}")
    
    try:
        # Get task and decomposition information
        main_task_id = state.get("main_task_id")
        subtasks = state.get("subtask_ids", [])
        team_composition = _extract_team_composition(state)
        
        if not main_task_id:
            state["workflow_status"] = "no_main_task_for_assignment"
            return state
        
        # Create enhanced task request for multi-staff assignment
        enhanced_task_request = {
            "task_id": main_task_id,
            "task_type": state.get("task_type", "complex_service"),
            "title": state.get("request_text", "Complex Task Assignment"),
            "priority": state.get("priority", "medium"),
            "department": state.get("department"),
            "complexity_score": state.get("complexity_score", 0.7),
            "estimated_duration": state.get("estimated_total_duration", 0),
            "required_skills": state.get("required_skills", []),
            "subtasks": subtasks,
            "time_constraints": state.get("time_constraints", {}),
            "quality_requirements": state.get("quality_requirements", {}),
            "team_composition": team_composition
        }
        
        # Get team assignment
        team_assignment = await multi_staff_assignment_engine.assign_team_to_task(
            enhanced_task_request, subtasks, team_composition
        )
        
        # Store team assignment results
        state["staff_assignments"] = {
            main_task_id: team_assignment.team_assignments
        }
        state["team_confidence_score"] = team_assignment.team_confidence_score
        state["total_estimated_cost"] = team_assignment.total_estimated_cost
        state["estimated_completion_time"] = team_assignment.estimated_completion_time
        
        # Update workflow status
        state["workflow_status"] = "team_assigned"
        state["updated_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"Team assigned to task {main_task_id}: {len(team_assignment.team_assignments)} staff members")
        
        return state
        
    except Exception as e:
        logger.error(f"Team assignment failed: {e}")
        state["workflow_status"] = "team_assignment_failed"
        state["error_message"] = str(e)
        state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
        return state

async def calculate_service_pricing(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: Calculate comprehensive service pricing with cost analysis
    """
    logger.info(f"Calculating service pricing for task: {state.get('main_task_id', '')}")
    
    try:
        # Get task and assignment information
        main_task_id = state.get("main_task_id")
        task_type = state.get("task_type", "service_pricing")
        staff_assignments = state.get("staff_assignments", {})
        
        if not main_task_id:
            state["workflow_status"] = "no_task_for_pricing"
            return state
        
        # Create pricing calculation request
        pricing_request = {
            "task_id": main_task_id,
            "service_type": task_type,
            "staff_assignments": staff_assignments.get(main_task_id, []),
            "estimated_duration": state.get("estimated_total_duration", 0),
            "complexity_score": state.get("complexity_score", 0.5),
            "quality_requirements": state.get("quality_requirements", {}),
            "material_requirements": state.get("material_requirements", {}),
            "time_constraints": state.get("time_constraints", {}),
            "customer_requirements": state.get("customer_requirements", {}),
            "profit_margin_target": state.get("profit_margin_target", 0.30)
        }
        
        # Calculate comprehensive pricing
        pricing_result = await service_pricing_engine.calculate_service_pricing(pricing_request)
        
        # Store pricing results in workflow state
        state["pricing_result"] = {
            "total_cost": pricing_result.total_cost,
            "total_billing": pricing_result.total_billing,
            "profit_margin": pricing_result.profit_margin,
            "cost_breakdown": pricing_result.cost_breakdown,
            "pricing_confidence": pricing_result.pricing_confidence,
            "customer_rate": pricing_result.customer_rate,
            "staff_hourly_rates": pricing_result.staff_hourly_rates
        }
        
        # Update workflow status
        state["workflow_status"] = "pricing_calculated"
        state["updated_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"Pricing calculated for task {main_task_id}: ${pricing_result.total_billing:.2f} (cost: ${pricing_result.total_cost:.2f})")
        
        return state
        
    except Exception as e:
        logger.error(f"Pricing calculation failed: {e}")
        state["workflow_status"] = "pricing_failed"
        state["error_message"] = str(e)
        state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
        return state

async def monitor_complex_task_progress(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    LangGraph node: Monitor progress of complex tasks with multiple staff and subtasks
    """
    logger.info(f"Monitoring complex task progress: {state.get('main_task_id', '')}")
    
    try:
        main_task_id = state.get("main_task_id")
        subtask_ids = state.get("subtask_ids", [])
        
        if not main_task_id:
            state["workflow_status"] = "no_main_task_to_monitor"
            return state
        
        # Calculate overall task completion percentage
        completion_percentage = await _calculate_overall_progress(main_task_id, subtask_ids)
        
        # Determine task completion status
        task_status = await _determine_overall_task_status(main_task_id, subtask_ids)
        
        # Get performance metrics
        performance_metrics = await _get_task_performance_metrics(main_task_id, subtask_ids)
        
        # Store progress information in workflow state
        state["task_progress"] = {
            "completion_percentage": completion_percentage,
            "main_task_status": task_status,
            "subtask_statuses": await _get_subtask_statuses(subtask_ids),
            "performance_metrics": performance_metrics,
            "estimated_remaining_time": await _calculate_remaining_time(completion_percentage, state),
            "last_updated": datetime.utcnow().isoformat()
        }
        
        # Update workflow status based on overall completion
        if task_status == "completed":
            state["workflow_status"] = "task_completed"
            state["completed_at"] = datetime.utcnow().isoformat()
        elif task_status == "failed":
            state["workflow_status"] = "task_failed"
            state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
        else:
            state["workflow_status"] = "monitoring_progress"
        
        state["updated_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"Task progress: {main_task_id} - {completion_percentage}% complete ({task_status})")
        
        return state
        
    except Exception as e:
        logger.error(f"Progress monitoring failed: {e}")
        state["workflow_status"] = "monitoring_failed"
        state["error_message"] = str(e)
        state["error_recovery_attempts"] = state.get("error_recovery_attempts", 0) + 1
        return state

# Helper functions

def _extract_main_task_request(state: DynamicWorkflowState) -> Dict[str, Any]:
    """Extract main task request for decomposition"""
    return {
        "task_id": state.get("task_id") or f"task_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        "request_text": state.get("request_text", ""),
        "task_type": _determine_service_type(state),
        "priority": state.get("priority", "medium"),
        "department": state.get("department"),
        "estimated_duration": state.get("estimated_duration", 60),
        "required_skills": state.get("required_skills", []),
        "location": state.get("location", ""),
        "time_constraints": state.get("time_constraints", {}),
        "quality_requirements": state.get("quality_requirements", {}),
        "material_requirements": state.get("material_requirements", {}),
        "customer_requirements": state.get("customer_requirements", {}),
        "profit_margin_target": state.get("profit_margin_target", 0.30),
        "decomposition_needed": True
    }

def _should_decompose_task(task_request: Dict[str, Any]) -> bool:
    """Determine if task should be decomposed"""
    
    # Tasks that benefit from decomposition
    complex_task_types = [
        "room_preparation_suite",
        "maintenance_repair_complex", 
        "event_setup",
        "vip_guest_service",
        "security_emergency"
    ]
    
    # Decomposition criteria
    estimated_duration = task_request.get("estimated_duration", 0)
    complexity_indicators = [
        task_request.get("time_constraints", {}),
        len(task_request.get("required_skills", [])) > 3,
        task_request.get("quality_requirements", {}) != {},
        task_request.get("material_requirements", {}) != {}
    ]
    
    return (
        task_request.get("task_type") in complex_task_types or
        estimated_duration > 90 or
        any(complexity_indicators)
    )

def _determine_service_type(state: DynamicWorkflowState) -> str:
    """Determine service type for pricing calculations"""
    request_text = state.get("request_text", "").lower()
    
    # Service type mapping
    if any(keyword in request_text for keyword in ["clean", "prepare", "suite", "turnover", "amenities"]):
        return "room_preparation_suite"
    elif any(keyword in request_text for keyword in ["repair", "maintain", "fix", "technical", "emergency"]):
        return "maintenance_service"
    elif any(keyword in request_text for keyword in ["service", "guest", "assist", "vip", "special"]):
        return "guest_service"
    elif any(keyword in request_text for keyword in ["event", "setup", "coordinate"]):
        return "event_service"
    elif any(keyword in request_text for keyword in ["security", "patrol", "safety"]):
        return "security_service"
    else:
        return "standard_service"

def _extract_team_composition(state: DynamicWorkflowState) -> Dict[str, Any]:
    """Extract team composition requirements"""
    return {
        "task_id": state.get("main_task_id"),
        "team_size": state.get("team_size", 3),
        "required_roles": state.get("required_roles", []),
        "role_distribution": state.get("role_distribution", {}),
        "skill_diversity": state.get("skill_diversity", {}),
        "experience_balance": state.get("experience_balance", {}),
        "team_preferences": state.get("team_preferences", [])
    }

# Private helper functions for complex task monitoring

async def _calculate_overall_progress(main_task_id: str, subtask_ids: List[str]) -> float:
    """Calculate overall completion percentage for main task"""
    # This would query Neo4j for current subtask completion status
    # For now, return mock calculation
    return 75.0  # Example: 75% complete

async def _determine_overall_task_status(main_task_id: str, subtask_ids: List[str]) -> str:
    """Determine overall task status based on subtasks"""
    # This would check completion status of all subtasks
    return "in_progress"

async def _get_subtask_statuses(subtask_ids: List[str]) -> Dict[str, str]:
    """Get current status of all subtasks"""
    # Mock implementation
    return {subtask_id: "in_progress" for subtask_id in subtask_ids}

async def _get_task_performance_metrics(main_task_id: str, subtask_ids: List[str]) -> Dict[str, Any]:
    """Get performance metrics for task monitoring"""
    # This would aggregate performance data from Neo4j
    return {
        "completion_time_variance": 15.5,  # minutes
        "quality_score": 4.2,
        "efficiency_score": 0.85,
        "customer_satisfaction": 4.6
    }

async def _calculate_remaining_time(completion_percentage: float, state: DynamicWorkflowState) -> int:
    """Calculate estimated remaining time based on progress"""
    estimated_duration = state.get("estimated_total_duration", 60)
    remaining_duration = int(estimated_duration * (1.0 - completion_percentage / 100.0))
    return remaining_duration

if __name__ == "__main__":
    print("Complex Task Workflow Nodes Module")
    print("Provides LangGraph nodes for advanced task management")