# ai-pms-app/ai-pms-app/models/workflow/dynamic_state.py
"""
Dynamic Workflow State Models
Consolidated from multiple locations:
- workflows/dynamic/state.py
- application/workflows/dynamic/state.py
- app/workflows/dynamic/state.py
"""

from typing import TypedDict, Annotated, Optional, List, Dict, Any
from datetime import datetime

# Import langchain compatibility with fallback
from core.langchain_compat import (
    LANGCHAIN_AVAILABLE, AnyMessage, warn_if_unavailable
)

# Try to import langgraph message annotation with fallback
try:
    from langgraph.graph.message import add_messages
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    # Fallback message concatenation function
    def add_messages(left: List[AnyMessage], right: List[AnyMessage]) -> List[AnyMessage]:
        """Fallback message concatenation function"""
        return (left or []) + (right or [])

class DynamicWorkflowState(TypedDict):
    """Enhanced state for dynamic hotel workflow with domain-specific context"""
    
    # Core workflow fields
    request_id: Annotated[str, "Unique identifier for this workflow thread"]
    request_text: str
    request_source: Annotated[str, "Source of request: client, api, etc."]
    guest_language: Annotated[str, "Language code for guest messages"]
    responses: Annotated[List[Dict[str, Any]], "Accumulated assistant responses"]
    workflow_status: Annotated[str, "Current status: received, analyzing, etc."]
    
    # Agent management
    assigned_agent_id: Optional[str]
    agent_name: Optional[str]
    agent_role: Optional[str]
    
    # Timing
    created_at: Annotated[str, "When workflow was created"]
    updated_at: Annotated[str, "When workflow was last updated"]
    started_at: Optional[str]
    completed_at: Optional[str]
    timeout_at: Optional[str]
    
    # Task management
    current_step: Optional[str]
    next_step: Optional[str]
    step_result: Optional[Dict[str, Any]]
    step_context: Optional[Dict[str, Any]]
    
    # Property management (hotel + apartment)
    property_type: Annotated[str, "Type of property: hotel, apartment, extended_stay"]
    is_extended_stay: Annotated[bool, "Whether this is an extended stay booking"]
    stay_duration: Optional[int]  # Number of nights
    
    # Hotel-specific fields
    room_type: Optional[str]
    checkin_date: Optional[str]
    checkout_date: Optional[str]
    number_of_guests: Optional[int]
    hotel_id: Optional[str]
    
    # Apartment-specific fields
    apartment_id: Optional[str]
    unit_type: Optional[str]
    lease_application: Optional[Dict[str, Any]]
    lease_result: Optional[Dict[str, Any]]
    
    # Pricing and financial data
    base_price: Optional[float]
    final_price: Optional[float]
    currency: Annotated[str, "Currency for pricing"]
    payment_method: Optional[str]
    
    # ERP integration
    erp_reference: Optional[str]
    booking_reference: Optional[str]
    booking_status: Optional[str]
    
    # AI and automation
    confidence_score: Optional[float]
    needs_human_review: Annotated[bool, "Whether step requires human intervention"]
    ai_recommendation: Optional[str]
    
    # Metadata and analytics
    tags: Annotated[List[str], "Tags for categorization and search"]
    priority: Annotated[str, "Priority level: low, medium, high, critical"]
    department: Annotated[str, "Department responsible for workflow"]
    
    # System status and errors
    error_message: Optional[str]
    retry_count: Annotated[int, "Number of retries for current step"]
    last_error: Optional[Dict[str, Any]]
    
    # Performance metrics
    processing_time: Optional[float]
    token_usage: Optional[Dict[str, int]]
    cost_estimate: Optional[float]
    
    # Compliance and audit
    compliance_checks: Annotated[List[str], "Completed compliance validations"]
    audit_trail: Annotated[List[str], "Audit trail for this workflow"]
    data_retention_days: Annotated[int, "Days to retain workflow data"]
    
    # Notifications
    notification_preferences: Annotated[Dict[str, Any], "User notification preferences"]
    alert_channels: Annotated[List[str], "Active alert channels"]
    last_notification: Optional[Dict[str, Any]]
    
    # Session management
    thread_id: Annotated[str, "Associated conversation thread"]
    session_context: Annotated[Dict[str, Any], "Session context data"]
    user_id: Optional[str]
    user_preferences: Optional[Dict[str, Any]]
    
    # Localization
    timezone: Annotated[str, "User timezone for timestamps"]
    locale: Annotated[str, "Locale for date/number formatting"]
    currency_format: Annotated[str, "Local currency display format"]
    
    # Integration endpoints
    webhook_url: Optional[str]
    callback_url: Optional[str]
    external_reference_id: Optional[str]
    
    def __str__(self):
        """String representation for debugging"""
        return f"DynamicWorkflowState(id={self.get('request_id', 'unknown')}, status={self.get('workflow_status', 'unknown')})"

def create_default_state(
    request_text: str, 
    request_source: str = "client", 
    guest_language: str = "en",
    property_type: str = "hotel",
    is_extended_stay: bool = False,
    stay_duration: Optional[int] = None
) -> DynamicWorkflowState:
    """
    Create default workflow state with basic parameters
    """
    
    if LANGCHAIN_AVAILABLE:
        from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
    else:
        from core.langchain_compat import SystemMessage, HumanMessage, AIMessage
        warn_if_unavailable("LangChain message fallbacks")
    
    current_time = datetime.utcnow().isoformat()
    
    return {
        "request_id": f"req_{int(datetime.utcnow().timestamp() * 1000)}",
        "request_text": request_text,
        "request_source": request_source,
        "guest_language": guest_language,
        "responses": [],
        "workflow_status": "received",
        "assigned_agent_id": None,
        "agent_name": None,
        "agent_role": None,
        "created_at": current_time,
        "updated_at": current_time,
        "started_at": None,
        "completed_at": None,
        "timeout_at": None,
        "current_step": None,
        "next_step": "analyze_request",
        "step_result": None,
        "step_context": {},
        "property_type": property_type,
        "is_extended_stay": is_extended_stay,
        "stay_duration": stay_duration,
        "room_type": None,
        "checkin_date": None,
        "checkout_date": None,
        "number_of_guests": None,
        "hotel_id": None,
        "apartment_id": None,
        "unit_type": None,
        "lease_application": None,
        "lease_result": None,
        "base_price": None,
        "final_price": None,
        "currency": "USD",
        "payment_method": None,
        "erp_reference": None,
        "booking_reference": None,
        "booking_status": None,
        "confidence_score": 0.95,
        "needs_human_review": False,
        "ai_recommendation": None,
        "tags": ["new_request"],
        "priority": "medium",
        "department": "reservations",
        "error_message": None,
        "retry_count": 0,
        "last_error": None,
        "processing_time": None,
        "token_usage": None,
        "cost_estimate": None,
        "compliance_checks": [],
        "audit_trail": [],
        "data_retention_days": 30,
        "notification_preferences": {"email": True, "sms": False},
        "alert_channels": ["email", "in_app"],
        "last_notification": None,
        "thread_id": None,
        "session_context": {},
        "user_id": None,
        "user_preferences": {},
        "timezone": "UTC",
        "locale": "en_US",
        "currency_format": "${symbol}",
        "webhook_url": None,
        "callback_url": None,
        "external_reference_id": None
    }