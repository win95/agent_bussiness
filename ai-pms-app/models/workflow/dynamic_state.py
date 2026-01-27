"""
Dynamic Workflow State Models
Consolidated from multiple locations:
- workflows/dynamic/state.py
- application/workflows/dynamic/state.py
- app/workflows/dynamic/state.py
"""
from typing import TypedDict, Annotated, Optional, List, Dict, Any
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from datetime import datetime

class DynamicWorkflowState(TypedDict):
    """Enhanced state for dynamic hotel workflow with domain-specific context"""

    # Message history for context and audit
    messages: Annotated[List[AnyMessage], add_messages]

    # Request metadata
    request_text: str
    request_source: str                          # "client", "employee", "system"
    guest_language: str
    thread_id: Optional[str]

    # LLM analysis results
    intent: Optional[str]
    selected_task_id: Optional[str]
    action_params: Dict[str, Any]
    confidence: Optional[float]

    # Hotel domain context
    hotel_context: Dict[str, Any]               # Hotel-specific metadata
    requires_rooms: bool
    requires_guests: bool
    requires_pricing: bool
    intent_type: Optional[str]                  # Specific hotel intent classification

    # Agent assignment
    assigned_agent_id: Optional[str]
    assigned_agent_name: Optional[str]
    agent_capabilities: List[str]                # Hotel operation capabilities

    # Parallel execution tracking
    parallel_tasks: List[Dict]                  # Running parallel tasks with agent info
    task_dependencies: Dict[str, List[str]]      # Task dependency mapping

    # Flow control
    workflow_status: str                        # received, analyzing, executing, parallel, pending_human, completed, failed
    flow_decision: str                          # continue, switch, parallel, stop, pending_human
    pending_human: bool
    human_input_required: List[str]

    # Timing and performance
    started_at: Optional[datetime]
    last_node_executed: Optional[str]
    execution_time_seconds: Optional[float]
    retry_count: int = 0
    max_retries: int = 3

    # Error handling
    error_message: Optional[str]
    error_code: Optional[str]
    recovery_attempts: int = 0

    # Results and output
    result_data: Dict[str, Any]                 # Final workflow results
    action_taken: List[Dict[str, Any]]           # Actions executed during workflow
    audit_log: List[Dict[str, Any]]             # Audit trail of all actions

__all__ = [
    'DynamicWorkflowState'
]