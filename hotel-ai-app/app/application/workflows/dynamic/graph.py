# app/workflows/dynamic/graph.py
"""
Main LangGraph definition - single dynamic workflow with parallel support
"""

from langgraph.graph import StateGraph, START, END
from .state import DynamicWorkflowState
from .dispatcher import analyze_initial_request, create_parallel_runner
from .validate import validate_node
from .execute_task import execute_task
from .analyze_flow import analyze_flow
from app.application.workflows.neo4j_checkpointer import neo4j_checkpointer
from app.core.config import settings

workflow = StateGraph(DynamicWorkflowState)

# Nodes
workflow.add_node("initial_analyze", analyze_initial_request)
workflow.add_node("validate", validate_node)
workflow.add_node("execute_task", execute_task)
workflow.add_node("analyze_flow", analyze_flow)

# Parallel execution placeholder
workflow.add_node("parallel_execution", lambda s: s)  # Will be replaced dynamically

# Main flow
workflow.add_edge(START, "initial_analyze")
workflow.add_edge("initial_analyze", "validate")

workflow.add_conditional_edges(
    "validate",
    lambda s: "execute_task" if s["validation_status"] == "valid" else "analyze_flow"
)

workflow.add_edge("execute_task", "analyze_flow")

# Flow decisions
workflow.add_conditional_edges(
    "analyze_flow",
    lambda s: s["flow_decision"],
    {
        "continue": "execute_task",
        "switch": "execute_task",
        "parallel": "parallel_execution",
        "stop": END,
        "pending_human": END
    }
)

# workflow.add_node("parallel_execution", create_parallel_runner)

workflow.add_edge("parallel_execution", "analyze_flow")


# Add metadata/tags to traces
dynamic_app = workflow.compile(
    checkpointer=neo4j_checkpointer
)