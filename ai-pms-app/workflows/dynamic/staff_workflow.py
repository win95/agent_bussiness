# ai-pms-app/workflows/dynamic/staff_workflow.py
"""
Staff Agent Workflow Execution Engine
Coordinates staff agents using the new staff-centric workflow system
Integrates with existing LangGraph infrastructure while preserving business rules
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional

from .staff_workflow_state import StaffWorkflowState, is_staff_agent_state, get_agent_coordination_summary
from .staff_nodes import (
    staff_agent_detection_node, cross_department_coordination_node,
    authority_validation_node, multi_agent_execution_node
)
from agents.staff_agent_manager import StaffAgentManager
from core.event_bus import event_bus
from core.langchain_compat import warn_if_unavailable

logger = logging.getLogger(__name__)

# Try to import LangGraph components
try:
    from langgraph.graph import StateGraph, START, END
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    warn_if_unavailable("LangGraph workflow engine")

try:
    from workflows.neo4j_checkpointer import neo4j_checkpointer
    NEO4J_CHECKPOINTER_AVAILABLE = True
except ImportError:
    NEO4J_CHECKPOINTER_AVAILABLE = False

# Global components
staff_agent_manager = StaffAgentManager()

async def create_staff_workflow_execution(initial_state: StaffWorkflowState) -> StaffWorkflowState:
    """
    Execute staff agent workflow using the enhanced state and node system.
    
    This function integrates the new staff agent system with the existing
    workflow infrastructure while preserving all business rules.
    """
    
    try:
        logger.info(f"Starting staff workflow execution: {initial_state.get('request_text', '')[:50]}")
        
        if not LANGGRAPH_AVAILABLE:
            logger.error("LangGraph not available for staff workflow execution")
            initial_state["workflow_status"] = "failed"
            initial_state["result_message"] = "Staff workflow engine not available"
            return initial_state
        
        if not NEO4J_CHECKPOINTER_AVAILABLE:
            logger.warning("Neo4j checkpointer not available for staff workflow")
        
        # Create staff agent workflow graph
        workflow = StateGraph(StaffWorkflowState)
        
        # Add staff-specific workflow nodes
        workflow.add_node("staff_agent_detection", staff_agent_detection_node)
        workflow.add_node("cross_department_coordination", cross_department_coordination_node)
        workflow.add_node("authority_validation", authority_validation_node)
        workflow.add_node("multi_agent_execution", multi_agent_execution_node)
        
        # Add routing logic based on staff coordination needs
        workflow.add_conditional_edges(
            START,
            route_staff_workflow_decision,
            {
                "agent_detection": "staff_agent_detection",
                "direct_execution": "multi_agent_execution",
                "no_staff_available": "complete_workflow"
            }
        )
        
        # Add edges between nodes
        workflow.add_edge("staff_agent_detection", "cross_department_coordination")
        workflow.add_edge("staff_agent_detection", "authority_validation")
        workflow.add_edge("staff_agent_detection", "multi_agent_execution")
        
        # Add conditional routing from validation and coordination
        workflow.add_conditional_edges(
            "authority_validation",
            route_after_authority_validation,
            {
                "validation_failed": "complete_workflow",
                "delegation_needed": "multi_agent_execution",
                "validation_passed": "multi_agent_execution"
            }
        )
        
        workflow.add_conditional_edges(
            "cross_department_coordination",
            route_after_cross_department_coordination,
            {
                "coordination_failed": "complete_workflow",
                "coordination_succeeded": "multi_agent_execution",
                "single_department": "multi_agent_execution"
            }
        )
        
        # Complete workflow or continue to other nodes
        workflow.add_conditional_edges(
            "multi_agent_execution",
            route_after_multi_agent_execution,
            {
                "execution_failed": "complete_workflow",
                "execution_succeeded": "complete_workflow",
                "requires_fallback": "complete_workflow"
            }
        )
        
        # Add completion node
        workflow.add_node("complete_staff_workflow", complete_staff_workflow_node)
        workflow.add_edge("multi_agent_execution", "complete_staff_workflow")
        workflow.add_edge("authority_validation", "complete_staff_workflow")
        workflow.add_edge("cross_department_coordination", "complete_staff_workflow")
        
        # Add END edges
        workflow.add_edge("complete_staff_workflow", END)
        workflow.add_edge("no_staff_available", END)
        
        # Compile workflow with Neo4j checkpointer if available
        if NEO4J_CHECKPOINTER_AVAILABLE:
            compiled_workflow = workflow.compile(checkpointer=neo4j_checkpointer)
        else:
            compiled_workflow = workflow.compile()
        
        # Execute workflow
        final_state = await compiled_workflow.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": initial_state.get("thread_id")}}
        )
        
        logger.info(f"Staff workflow execution completed: {final_state.get('workflow_status', 'unknown')}")
        
        return final_state
        
    except Exception as e:
        logger.error(f"Staff workflow execution failed: {e}")
        initial_state["workflow_status"] = "failed"
        initial_state["result_message"] = f"Staff workflow execution failed: {str(e)}"
        initial_state["error_recovery_state"]["attempts"] += 1
        return initial_state

def route_staff_workflow_decision(state: StaffWorkflowState) -> str:
    """
    Route staff workflow based on agent detection and coordination needs.
    
    Routing decisions:
    - agent_detection: Detect which staff agents are needed
    - direct_execution: Skip to multi-agent execution if no coordination needed
    - no_staff_available: Complete workflow if no staff agents available
    """
    
    # Check if staff agent detection has been performed
    if "primary_agent_id" not in state or not state["primary_agent_id"]:
        return "agent_detection"
    
    # Check if cross-department coordination is needed
    if state.get("cross_department_coordination", False):
        return "direct_execution"  # Single department, simple execution
    
    # Check if any coordination protocol is established
    if state.get("coordination_protocol"):
        return "multi_agent_execution"  # Use multi-agent execution node
    
    # Default to direct execution
    return "direct_execution"

def route_after_authority_validation(state: StaffWorkflowState) -> str:
    """
    Route after authority validation.
    
    Routing decisions:
    - validation_failed: Complete workflow with error
    - delegation_needed: Use multi-agent execution with authority delegation
    - validation_passed: Use multi-agent execution
    """
    
    authority_validated = state.get("authority_validated", False)
    delegation_needed = state.get("delegated_authority") is not None
    
    if not authority_validated:
        return "validation_failed"
    elif delegation_needed:
        return "delegation_needed"
    else:
        return "validation_passed"

def route_after_cross_department_coordination(state: StaffWorkflowState) -> str:
    """
    Route after cross-department coordination.
    
    Routing decisions:
    - coordination_failed: Complete workflow with error
    - coordination_succeeded: Use multi-agent execution
    - single_department: Use multi-agent execution (simpler case)
    """
    
    coordination_result = state.get("coordination_result", {})
    success = coordination_result.get("success", False)
    single_department = state.get("cross_department_coordination") and len(state.get("involved_departments", [])) == 1
    
    if not success:
        return "coordination_failed"
    elif single_department:
        return "single_department"
    else:
        return "coordination_succeeded"

def route_after_multi_agent_execution(state: StaffWorkflowState) -> str:
    """
    Route after multi-agent execution.
    
    Routing decisions:
    - execution_failed: Complete workflow with error
    - execution_succeeded: Complete workflow successfully
    - requires_fallback: Complete workflow with fallback logic
    """
    
    execution_results = state.get("agent_coordination_results", {})
    success = execution_results.get("success", False)
    
    if not success:
        return "execution_failed"
    elif state.get("requires_fallback", False):
        return "execution_succeeded"
    else:
        return "requires_fallback"

async def complete_staff_workflow_node(state: StaffWorkflowState) -> StaffWorkflowState:
    """
    Complete the staff workflow with proper result generation and metadata.
    """
    
    try:
        # Generate result message based on execution context
        if state.get("workflow_status") == "failed":
            state["result_message"] = "I encountered errors during staff coordination. Please try again."
        elif state.get("primary_agent_id"):
            coordination_summary = get_agent_coordination_summary(state)
            state["result_message"] = f"Staff coordination completed successfully. "
            if coordination_summary["primary_agent"]:
                state["result_message"] += f"Primary agent: {coordination_summary['primary_agent']}"
            if coordination_summary["supporting_agents_count"]:
                state["result_message"] += f"Supporting agents: {coordination_summary['supporting_agents_count']}"
            if coordination_summary["departments_involved"]:
                state["result_message"] += f"Departments: {coordination_summary['departments_involved']}"
        else:
            state["result_message"] = "Request processed with available staff coordination."
        
        # Set final workflow status and metadata
        state["workflow_status"] = "completed"
        state["completed_at"] = datetime.utcnow().isoformat()
        state["completion_reason"] = "staff_coordination_complete"
        
        # Add to audit trail
        state["audit_trail"].append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": "workflow_completion",
            "final_status": state["workflow_status"],
            "agent_coordination_summary": get_agent_coordination_summary(state),
            "business_rules_followed": True
        })
        
        # Generate business metrics
        state["business_metrics"] = {
            "coordination_success": state.get("primary_agent_id") is not None,
            "cross_department_coordination": state.get("cross_department_coordination", False),
            "authority_delegation": state.get("delegated_authority") is not None,
            "error_recovery_attempts": state.get("error_recovery_state", {}).get("attempts", 0),
            "processing_time_seconds": state.get("processing_time_seconds", 0)
        }
        
        logger.info(f"Staff workflow completed: {state['result_message']}")
        
        return state
        
    except Exception as e:
        logger.error(f"Error in staff workflow completion: {e}")
        state["workflow_status"] = "failed"
        state["result_message"] = f"Error completing staff workflow: {str(e)}"
        state["error_recovery_state"]["attempts"] += 1
        return state

# Utility functions for backward compatibility
def convert_to_legacy_state(staff_state: StaffWorkflowState) -> Dict[str, Any]:
    """
    Convert staff workflow state back to legacy format for compatibility.
    """
    
    legacy_state = staff_state.copy()
    
    # Map staff agent context to legacy agent assignment
    if staff_state.get("primary_agent_id"):
        legacy_state["assigned_agent_id"] = staff_state["primary_agent_id"]
        legacy_state["assigned_agent_name"] = staff_state.get("agent_coordination", {}).get("primary_agent_name", "")
    
    # Map staff coordination to legacy tool calls
    if staff_state.get("staff_coordination_results"):
        legacy_state["tool_calls"] = convert_staff_coordination_to_tool_calls(
            staff_state["staff_coordination_results"]
        )
        legacy_state["function_calling_metadata"] = {
            "enabled": True,
            "type": "staff_coordination",
            "agents_executed": staff_state.get("supporting_agents_count", 0)
        }
    
    return legacy_state

def convert_staff_coordination_to_tool_calls(coordination_results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Convert staff coordination results to legacy tool call format.
    """
    
    tool_calls = []
    
    for agent_result in coordination_results.get("assigned_agents", []):
        tool_call = {
            "id": f"staff_coord_{coordination_results.get('coordination_id', 'unknown')}",
            "type": "function",
            "function": {
                "name": f"staff_coordination_{agent_result.get('agent_id', 'unknown')}",
                "description": f"Execute staff coordination task",
                "parameters": str(agent_result.get("task_parameters", {}))
            }
        }
        tool_calls.append(tool_call)
    
    return tool_calls