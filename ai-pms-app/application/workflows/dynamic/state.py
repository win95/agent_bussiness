# app/workflows/dynamic/state.py
"""
State definition for the single dynamic workflow.
All data for a running workflow thread is stored here.
"""

from typing import TypedDict, Annotated, Optional, List, Dict, Any
from core.langchain_compat import AnyMessage, warn_if_unavailable
from langgraph.graph.message import add_messages
from datetime import datetime

class DynamicWorkflowState(TypedDict):
    """State for the dynamic hotel workflow"""

    # Message history for context and audit
    messages: Annotated[List[AnyMessage], add_messages]

    # Request metadata
    request_text: str
    request_source: str = "client"              # "client" or "employee"
    guest_language: str = "vi"
    thread_id: Optional[str]

    # LLM analysis results
    intent: Optional[str]
    selected_task_id: Optional[str]
    action_params: Dict[str, Any] = {}

    # Agent assignment
    assigned_agent_id: Optional[str]
    assigned_agent_name: Optional[str]

    # Parallel execution tracking
    parallel_tasks: List[Dict] = []             # List of running parallel tasks with agent info

    # Flow control
    workflow_status: str = "received"           # received, analyzing, executing, parallel, pending_human, completed, failed
    flow_decision: str = "continue"             # continue, switch, parallel, stop, pending_human
    pending_human: bool = False
    human_input_required: List[str] = []

    # Results
    result_message: Optional[str]
    executed_tasks: List[Dict] = []             # History of completed tasks

    # Timestamps
    created_at: str = datetime.utcnow().isoformat()
    updated_at: str = datetime.utcnow().isoformat()