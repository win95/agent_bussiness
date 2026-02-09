# ai-pms-app/workflows/dynamic/graph.py
"""
Enhanced LangGraph definition for hotel operations workflow with domain-specific flow control.
"""

from langgraph.graph import StateGraph, START, END
from .state import DynamicWorkflowState, create_default_state
from .dispatcher import analyze_initial_request, create_parallel_runner
from .validate import validate_node
from .execute_task import execute_task
from .analyze_flow import analyze_flow
from .operations_nodes import (
    analyze_operations_maintenance, analyze_operations_quality, 
    optimize_operations_resources, analyze_staff_performance_workflow,
    route_to_specific_operations_node,
    route_after_execution_with_analytics
)
from .apartment_nodes import (
    analyze_apartment_request, apartment_search_node,
    lease_application_node, maintenance_request_node, lease_renewal_node
)
from workflows.neo4j_checkpointer import neo4j_checkpointer
from core.config import settings
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Create workflow graph
workflow = StateGraph(DynamicWorkflowState)

# Define hotel-specific workflow nodes
async def start_hotel_workflow(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Initialize hotel workflow with domain context"""
    logger.info(f"Starting hotel workflow: {state.get('request_text', '')}")
    state["workflow_status"] = "started"
    state["updated_at"] = datetime.utcnow().isoformat()
    
    # Initialize hotel-specific metrics
    state["conversion_funnel"] = {
        "request_received": True,
        "analyzed": False,
        "validated": False,
        "executed": False,
        "completed": False
    }
    
    return state

async def complete_hotel_workflow(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Complete hotel workflow with business metrics"""
    logger.info(f"Completing hotel workflow: {state.get('selected_task_id')}")
    state["workflow_status"] = "completed"
    state["completed_at"] = datetime.utcnow().isoformat()
    state["updated_at"] = state["completed_at"]
    
    # Update conversion funnel
    if "conversion_funnel" in state:
        state["conversion_funnel"]["completed"] = True
    
    # Generate success message based on hotel context
    if state.get("selected_task_id") == "create_reservation":
        if state.get("booking_reference"):
            state["result_message"] = f"✅ Booking confirmed! Reference: {state['booking_reference']}"
        else:
            state["result_message"] = "🏨 Booking processed successfully"
    elif state.get("selected_task_id") == "check_availability":
        state["result_message"] = "🔍 Room availability check completed"
    elif state.get("selected_task_id") == "calculate_pricing":
        state["result_message"] = "💰 Pricing calculation completed"
    else:
        state["result_message"] = f"✅ Hotel task {state.get('selected_task_id')} completed"
    
    return state

async def handle_hotel_error(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Handle errors in hotel workflow with recovery options"""
    logger.error(f"Hotel workflow error: {state.get('workflow_status')}")
    state["workflow_status"] = "failed"
    state["updated_at"] = datetime.utcnow().isoformat()
    state["error_recovery_attempts"] += 1
    
    # Determine error recovery strategy
    if state["error_recovery_attempts"] < 3:
        state["flow_decision"] = "continue"  # Retry
        state["result_message"] = f"⚠️ Error encountered, retrying... (Attempt {state['error_recovery_attempts']})"
    else:
        state["flow_decision"] = "stop"  # Give up
        state["result_message"] = "❌ Unable to complete request after multiple attempts. Please contact staff."
    
    return state

# Property type routing function
def route_by_property_type(state: DynamicWorkflowState) -> str:
    """Route to hotel vs apartment workflow based on property type detection"""
    property_type = state.get("property_type", "hotel")
    workflow_status = state.get("workflow_status", "")
    
    logger.info(f"Routing by property type: {property_type}, status: {workflow_status}")
    
    if property_type == "apartment":
        # Route to appropriate apartment workflow node
        if workflow_status == "apartment_search":
            return "apartment_search"
        elif workflow_status == "lease_application":
            return "lease_application"
        elif workflow_status == "maintenance_request":
            return "maintenance_request"
        elif workflow_status == "lease_renewal":
            return "lease_renewal"
        else:
            # Default to apartment search for unknown apartment requests
            return "apartment_search"
    else:
        # Continue with hotel workflow
        return "validate"

# Routing after apartment operations
def route_after_apartment_operations(state: DynamicWorkflowState) -> str:
    """Determine next step after apartment-specific operations"""
    workflow_status = state.get("workflow_status")
    
    logger.info(f"Apartment operation routing: {workflow_status}")
    
    if workflow_status in ["search_complete", "application_approved", 
                          "maintenance_created", "renewal_options_presented"]:
        return "complete"
    elif workflow_status in ["application_incomplete", "renewal_incomplete"]:
        return "analyze_flow"  # Need human input
    elif workflow_status in ["search_failed", "application_denied", "lease_not_found",
                          "maintenance_failed", "renewal_error"]:
        return "handle_error"
    else:
        return "complete"

# Add nodes to workflow
workflow.add_node("start", start_hotel_workflow)
workflow.add_node("initial_analyze", analyze_initial_request)
workflow.add_node("validate", validate_node)
workflow.add_node("execute_task", execute_task)
workflow.add_node("analyze_flow", analyze_flow)
workflow.add_node("parallel_execution", create_parallel_runner)
workflow.add_node("complete", complete_hotel_workflow)
workflow.add_node("handle_error", handle_hotel_error)

# Add operations analytics nodes
workflow.add_node("analyze_operations_maintenance", analyze_operations_maintenance)
workflow.add_node("analyze_operations_quality", analyze_operations_quality)
workflow.add_node("optimize_operations_resources", optimize_operations_resources)
workflow.add_node("analyze_staff_performance_workflow", analyze_staff_performance_workflow)
workflow.add_node("route_to_specific_operations_node", route_to_specific_operations_node)

# Add apartment workflow nodes
workflow.add_node("analyze_property_type", analyze_apartment_request)
workflow.add_node("apartment_search", apartment_search_node)
workflow.add_node("lease_application", lease_application_node)
workflow.add_node("maintenance_request", maintenance_request_node)
workflow.add_node("lease_renewal", lease_renewal_node)

# Define workflow edges with hotel-specific logic
workflow.add_edge(START, "start")
workflow.add_edge("start", "initial_analyze")
workflow.add_edge("initial_analyze", "analyze_property_type")

# Conditional routing after validation
def route_after_validation(state: DynamicWorkflowState) -> str:
    """Determine next step after hotel request validation"""
    if state.get("validation_status") == "valid":
        return "execute_task"
    elif state.get("validation_status") == "needs_human":
        state["pending_human"] = True
        return "analyze_flow"  # Will route to human input
    else:
        return "handle_error"  # Validation failed

# Conditional routing after task execution
def route_after_execution(state: DynamicWorkflowState) -> str:
    """Enhanced routing to include operations analytics"""
    
    if state.get("workflow_status") == "executed":
        # Use the enhanced routing function from operations_nodes
        return route_after_execution_with_analytics(state)
    else:
        return "handle_error"

# Conditional routing after flow analysis
def route_after_flow_analysis(state: DynamicWorkflowState) -> str:
    """Determine next step based on hotel flow analysis"""
    flow_decision = state.get("flow_decision", "continue")
    
    if flow_decision == "stop":
        return "complete" if state.get("workflow_status") != "failed" else "handle_error"
    elif flow_decision == "pending_human":
        return "complete"  # End workflow pending human input
    elif flow_decision == "parallel":
        return "parallel_execution"
    elif flow_decision in ["continue", "switch"]:
        return "execute_task"
    else:
        return "complete"

# Add conditional edges
workflow.add_conditional_edges("analyze_property_type", route_by_property_type)
workflow.add_conditional_edges("validate", route_after_validation)
workflow.add_conditional_edges("execute_task", route_after_execution)
workflow.add_conditional_edges("analyze_flow", route_after_flow_analysis)
workflow.add_conditional_edges("handle_error", route_after_execution)
workflow.add_conditional_edges("parallel_execution", route_after_flow_analysis)

# Add apartment workflow conditional edges
workflow.add_conditional_edges("apartment_search", route_after_apartment_operations)
workflow.add_conditional_edges("lease_application", route_after_apartment_operations)
workflow.add_conditional_edges("maintenance_request", route_after_apartment_operations)
workflow.add_conditional_edges("lease_renewal", route_after_apartment_operations)

# Final edges
workflow.add_edge("complete", END)

# Compile with hotel-specific checkpointer and metadata
dynamic_app = workflow.compile(
    checkpointer=neo4j_checkpointer,
    debug=settings.DEBUG
)

# Hotel workflow factory function
def create_hotel_workflow(request_text: str, request_source: str = "client", guest_language: str = "en"):
    """Factory function to create a hotel workflow with initial state"""
    initial_state = create_default_state(request_text, request_source, guest_language)
    return dynamic_app.invoke(initial_state)

# Hotel workflow analytics tracking
async def track_hotel_workflow_metrics(state: DynamicWorkflowState):
    """Track business metrics for hotel workflows"""
    metrics = {
        "task_type": state.get("selected_task_id"),
        "intent_type": state.get("intent_type"),
        "completion_status": state.get("workflow_status"),
        "revenue_impact": state.get("revenue_impact", 0),
        "guest_satisfaction": state.get("guest_satisfaction_score"),
        "conversion_funnel": state.get("conversion_funnel", {}),
        "processing_time": None
    }
    
    if state.get("created_at") and state.get("completed_at"):
        start_time = datetime.fromisoformat(state["created_at"] or "")
        end_time = datetime.fromisoformat(state["completed_at"] or "")
        metrics["processing_time"] = (end_time - start_time).total_seconds()
    
    logger.info(f"Hotel workflow metrics: {metrics}")
    return metrics

logger.info("Hotel workflow graph initialized successfully")

# Wrapper class for backward compatibility
class DynamicApp:
    """Wrapper class for the compiled workflow graph"""
    
    def __init__(self):
        """Initialize DynamicApp with the compiled workflow"""
        self.workflow = dynamic_app
        self.compiled = dynamic_app
    
    def add_node(self, name: str, func):
        """Add a node to the workflow"""
        self.workflow.add_node(name, func)
    
    def add_edge(self, from_node: str, to_node: str):
        """Add an edge to the workflow"""
        self.workflow.add_edge(from_node, to_node)
    
    def add_conditional_edges(self, node: str, func):
        """Add conditional edges to a node"""
        self.workflow.add_conditional_edges(node, func)
    
    def compile(self, **kwargs):
        """Compile the workflow (already compiled)"""
        return self.compiled
    
    def invoke(self, state, **kwargs):
        """Invoke the workflow"""
        return self.workflow.invoke(state, **kwargs)