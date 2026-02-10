"""
Chat Package
Lean chat interface for department-aware AI agent system
Integrates with dynamic workflow and agent management systems
"""

from .models import (
    ChatRequest, ChatResponse, ChatError,
    DepartmentAgentsResponse, ThreadHistoryResponse, EscalationResponse,
    AgentInfo, WorkflowExecutionInfo, MessagePriority
)
from .department_codes import (
    DepartmentCodes, map_department_code, get_department_code,
    get_department_name, is_valid_department_code
)

__all__ = [
    "ChatRequest", "ChatResponse", "ChatError",
    "DepartmentAgentsResponse", "ThreadHistoryResponse", "EscalationResponse", 
    "AgentInfo", "WorkflowExecutionInfo", "MessagePriority",
    "DepartmentCodes", "map_department_code", "get_department_code",
    "get_department_name", "is_valid_department_code"
]