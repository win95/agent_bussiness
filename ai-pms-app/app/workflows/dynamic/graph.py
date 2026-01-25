# ai-pms-app/workflows/dynamic/graph.py
"""
Enhanced LangGraph definition for hotel operations workflow with domain-specific flow control.
"""

from langgraph.graph import StateGraph, START, END
from .langsmith_integration import trace_node_execution, get_langsmith_integration
from .state import DynamicWorkflowState, create_default_state
from .dispatcher import analyze_initial_request, create_parallel_runner
from .validate import validate_node
from .execute_task import execute_task
from .analyze_flow import analyze_flow
from .staff_nodes import get_staff_workflow_nodes
from workflows.neo4j_checkpointer import neo4j_checkpointer
from core.config import settings
import logging
from datetime import datetime

# LangSmith integration will be imported and initialized when needed

logger = logging.getLogger(__name__)

# Create workflow graph
workflow = StateGraph(DynamicWorkflowState)

# Define hotel-specific workflow nodes
@trace_node_execution("start_hotel_workflow")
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

@trace_node_execution("complete_hotel_workflow")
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

# Add nodes to workflow
workflow.add_node("start", start_hotel_workflow)
workflow.add_node("initial_analyze", analyze_initial_request)
workflow.add_node("validate", validate_node)
workflow.add_node("execute_task", execute_task)
workflow.add_node("analyze_flow", analyze_flow)
workflow.add_node("parallel_execution", create_parallel_runner)
workflow.add_node("complete", complete_hotel_workflow)
workflow.add_node("handle_error", handle_hotel_error)

# Add staff assignment nodes
staff_nodes = get_staff_workflow_nodes()
for node_name, node_func in staff_nodes.items():
    workflow.add_node(node_name, node_func)

# Define workflow edges with hotel-specific logic
workflow.add_edge(START, "start")
workflow.add_edge("start", "initial_analyze")
workflow.add_edge("initial_analyze", "validate")

# Conditional routing after validation
def route_after_validation(state: DynamicWorkflowState) -> str:
    """Determine next step after hotel request validation"""
    # Check if this is a staff task request
    if state.get("staff_task_required", False):
        return "validate_staff_task_request"
    
    if state.get("validation_status") == "valid":
        return "execute_task"
    elif state.get("validation_status") == "needs_human":
        state["pending_human"] = True
        return "analyze_flow"  # Will route to human input
    else:
        return "handle_error"  # Validation failed

# Conditional routing after task execution
def route_after_execution(state: DynamicWorkflowState) -> str:
    """Determine next step after hotel task execution"""
    # Check if staff task was assigned and needs monitoring
    if state.get("staff_task_required", False) and state.get("staff_task_id"):
        return "assign_staff_task"
    elif state.get("workflow_status") == "executed":
        return "analyze_flow"
    else:
        return "handle_error"

# Conditional routing after flow analysis
def route_after_flow_analysis(state: DynamicWorkflowState) -> str:
    """Determine next step based on hotel flow analysis"""
    flow_decision = state.get("flow_decision", "continue")
    
    # Check if staff task monitoring is needed
    if state.get("staff_task_required", False) and state.get("staff_task_id"):
        if state.get("workflow_status") in ["staff_assigned", "monitoring_staff_task"]:
            return "monitor_staff_progress"
        elif state.get("workflow_status") == "staff_task_completed":
            return "analyze_flow"
    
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
workflow.add_conditional_edges("validate", route_after_validation)
workflow.add_conditional_edges("execute_task", route_after_execution)
workflow.add_conditional_edges("analyze_flow", route_after_flow_analysis)
workflow.add_conditional_edges("handle_error", route_after_execution)
workflow.add_conditional_edges("parallel_execution", route_after_flow_analysis)

# Add staff assignment conditional edges
workflow.add_conditional_edges("validate_staff_task_request", route_after_validation)
workflow.add_conditional_edges("assign_staff_task", route_after_execution)
workflow.add_conditional_edges("monitor_staff_progress", route_after_flow_analysis)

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

# Graph visualization functions
def get_workflow_graph():
    """Get compiled workflow graph"""
    return workflow

def draw_mermaid_diagram(include_execution_data: bool = True):
    """Generate Mermaid diagram of the workflow with LangSmith status"""
    workflow = get_workflow_graph()
    integration = get_langsmith_integration()
    
    # Generate basic Mermaid diagram from LangGraph
    try:
        basic_diagram = workflow.get_graph().draw_mermaid()
    except Exception as e:
        logger.error(f"Failed to generate basic Mermaid diagram: {e}")
        return "graph TD; A[Error]"
    
    if not include_execution_data or not integration:
        return basic_diagram
    
    # Add execution status from LangSmith integration
    integration_status = add_node_status_to_mermaid(basic_diagram, integration)
    
    return integration_status

def add_node_status_to_mermaid(diagram: str, integration) -> str:
    """Add LangSmith node status to Mermaid diagram"""
    lines = diagram.split('\n')
    enhanced_lines = []
    
    # Find and enhance node definitions with status
    for line in lines:
        if '[" in line and ']' in line:
            # Extract node ID and add status
            node_part = line.split('["')[0] + '["'
            node_id = node_part.split(']')[0] if ']' in node_part else node_part
            
            status = integration.get_node_status(node_id)
            status_emoji = get_status_emoji(status)
            status_class = get_status_class(status)
            
            # Add status to node label
            if status != "disabled":
                enhanced_line = f'{node_part} {status_emoji}]:::{status_class}'
                enhanced_lines.append(enhanced_line)
            else:
                enhanced_lines.append(line)
        else:
            enhanced_lines.append(line)
    
    return '\n'.join(enhanced_lines)

def get_status_emoji(status: str) -> str:
    """Get emoji for node status"""
    status_map = {
        "completed": "✅",
        "error": "❌", 
        "running": "⏳",
        "disabled": "🔇",
        "unknown": "❓"
    }
    return status_map.get(status, "")

def get_status_class(status: str) -> str:
    """Get CSS class for node status"""
    class_map = {
        "completed": "process",
        "error": "error",
        "running": "process", 
        "disabled": "default",
        "unknown": "default"
    }
    return class_map.get(status, "default")

def show_workflow_analytics():
    """Display workflow analytics from LangSmith integration"""
    integration = get_langsmith_integration()
    
    if not integration:
        print("⚠️  LangSmith integration not enabled")
        return
    
    metrics = integration.get_execution_metrics()
    
    print("\n" + "="*60)
    print("📊 HOTEL AI WORKFLOW ANALYTICS")
    print("="*60)
    
    print(f"Total Nodes Traced: {metrics.get('total_nodes_traced', 0)}")
    print(f"Success Rate: {metrics.get('success_rate', 0)*100:.1f}%")
    print(f"Average Execution Time: {metrics.get('average_execution_time', 0):.2f}s")
    
    print("\n🔍 Node Status Breakdown:")
    nodes_by_status = metrics.get('nodes_by_status', {})
    for status, count in nodes_by_status.items():
        emoji = get_status_emoji(status)
        print(f"  {emoji} {status.title()}: {count}")
    
    print("\n" + "="*60)

def visualize_workflow(include_data: bool = True, save_file: bool = True):
    """Generate and display workflow visualization"""
    diagram = draw_mermaid_diagram(include_data)
    
    if save_file:
        with open("hotel_ai_workflow.mmd", "w") as f:
            f.write(diagram)
        print("📈 Mermaid diagram saved to hotel_ai_workflow.mmd")
    
    return diagram

def show_workflow_analytics():
    """Display workflow analytics from LangSmith traces"""
    print_workflow_analytics(workflow)

# Compile with hotel-specific checkpointer and metadata
dynamic_app = workflow.compile(
    checkpointer=neo4j_checkpointer,
    debug=settings.DEBUG
)