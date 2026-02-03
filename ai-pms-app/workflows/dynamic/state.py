# ai-pms-app/workflows/dynamic/state.py
"""
Enhanced state definition for dynamic hotel workflow.
All data for a running workflow thread is stored here with hotel domain context.
"""

from typing import TypedDict, Annotated, Optional, List, Dict, Any
from datetime import datetime

# Import langchain compatibility
from core.langchain_compat import (
    LANGCHAIN_AVAILABLE, AnyMessage, warn_if_unavailable
)

# Try to import langgraph message annotation
try:
    from langgraph.graph.message import add_messages
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    # Fallback message annotation
    def add_messages(left: List[AnyMessage], right: List[AnyMessage]) -> List[AnyMessage]:
        """Fallback message concatenation function"""
        return (left or []) + (right or [])
    
    warn_if_unavailable("LangGraph message annotation")

# Warn about availability
if not LANGCHAIN_AVAILABLE:
    warn_if_unavailable("LangChain message types")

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

    # Property domain context (supports hotel and apartment)
    property_context: Dict[str, Any]            # Multi-property metadata
    property_type: Optional[str]                  # "hotel", "apartment", "mixed"
    property_id: Optional[str]                    # Specific property ID
    
    # Hotel-specific context
    hotel_context: Dict[str, Any]               # Hotel-specific metadata
    requires_rooms: bool
    requires_guests: bool
    requires_pricing: bool
    intent_type: Optional[str]                  # Specific hotel intent classification
    
    # Apartment-specific context
    requires_leasing: bool                       # Lease-related operations
    requires_maintenance_request: bool            # Maintenance operations
    requires_tenant_screening: bool               # Tenant screening
    requires_lease_management: bool               # Lease administration
    
    # Apartment-specific data
    unit_id: Optional[str]                      # Specific apartment unit
    lease_id: Optional[str]                     # Current lease
    lease_details: Optional[Dict[str, Any]]       # Current lease information
    tenant_info: Optional[Dict[str, Any]]        # Tenant information
    maintenance_requests: List[Dict]              # Active maintenance requests
    lease_renewal_pending: bool                  # Lease renewal status

    # Agent assignment
    assigned_agent_id: Optional[str]
    assigned_agent_name: Optional[str]
    agent_capabilities: List[str]                # Multi-property operation capabilities

    # Parallel execution tracking
    parallel_tasks: List[Dict]                  # Running parallel tasks with agent info
    task_dependencies: Dict[str, List[str]]      # Task dependency mapping

    # Flow control
    workflow_status: str                        # received, analyzing, executing, parallel, pending_human, completed, failed
    flow_decision: str                          # continue, switch, parallel, stop, pending_human
    pending_human: bool
    human_input_required: List[str]
    error_recovery_attempts: int

    # Hotel operation results
    result_message: Optional[str]
    executed_tasks: List[Dict]                  # History of completed tasks
    booking_reference: Optional[str]             # Generated booking reference
    room_assignments: List[Dict]               # Room assignment history
    guest_notifications: List[Dict]             # Notification history

    # Business metrics
    conversion_funnel: Dict[str, bool]          # Track conversion steps
    revenue_impact: Optional[float]             # Revenue impact of workflow
    guest_satisfaction_score: Optional[float]   # Guest satisfaction metrics
    
    # Residential metrics
    occupancy_rate: Optional[float]              # Property occupancy
    tenant_satisfaction_score: Optional[float]    # Tenant satisfaction
    maintenance_response_time: Optional[float]    # Service metrics
    rent_collection_rate: Optional[float]          # Financial metrics

    # Extended stay specific
    stay_type: Optional[str]                     # "daily", "weekly", "monthly", "hybrid"
    extended_stay_config: Optional[Dict[str, Any]]
    pricing_strategy: Optional[str]              # Selected pricing strategy
    extended_stay_savings: Optional[float]       # Savings vs standard rates
    
    # Property conversion tracking
    hotel_to_apartment_conversion: bool           # Track hotel->apartment transitions
    cross_property_eligibility: bool              # Eligible for cross-property offers
    conversion_options: List[Dict[str, Any]]      # Available conversion options
    
    # Long-term analytics
    projected_revenue: Optional[float]           # Projected total revenue
    occupancy_forecast: Optional[Dict[str, Any]] # Occupancy predictions
    conversion_potential: Optional[float]         # Cross-property conversion potential

    # Operations analytics integration
    operations_analytics: Optional[Dict[str, Any]]        # Overall analytics results
    maintenance_predictions: Optional[List[Dict]]         # Predictive maintenance
    quality_analysis: Optional[List[Dict]]                # Quality metrics
    resource_optimization: Optional[List[Dict]]           # Resource recommendations
    staff_analysis: Optional[List[Dict]]                 # Staff insights

    # Timestamps
    created_at: str
    updated_at: str
    completed_at: Optional[str]                 # Workflow completion timestamp

# Default state factory
def create_default_state(request_text: str, request_source: str = "client", guest_language: str = "en") -> DynamicWorkflowState:
    """Create a default workflow state with multi-property context initialization"""
    now = datetime.utcnow().isoformat()
    return DynamicWorkflowState(
        messages=[],
        request_text=request_text,
        request_source=request_source,
        guest_language=guest_language,
        thread_id=None,
        intent=None,
        selected_task_id=None,
        action_params={},
        confidence=None,
        property_context={},
        property_type=None,
        property_id=None,
        hotel_context={},
        requires_rooms=False,
        requires_guests=False,
        requires_pricing=False,
        intent_type=None,
        requires_leasing=False,
        requires_maintenance_request=False,
        requires_tenant_screening=False,
        requires_lease_management=False,
        unit_id=None,
        lease_id=None,
        lease_details=None,
        tenant_info=None,
        maintenance_requests=[],
        lease_renewal_pending=False,
        assigned_agent_id=None,
        assigned_agent_name=None,
        agent_capabilities=[],
        parallel_tasks=[],
        task_dependencies={},
        workflow_status="received",
        flow_decision="continue",
        pending_human=False,
        human_input_required=[],
        error_recovery_attempts=0,
        result_message=None,
        executed_tasks=[],
        booking_reference=None,
        room_assignments=[],
        guest_notifications=[],
        conversion_funnel={},
        revenue_impact=None,
        guest_satisfaction_score=None,
        occupancy_rate=None,
        tenant_satisfaction_score=None,
        maintenance_response_time=None,
        rent_collection_rate=None,
        stay_type=None,
        extended_stay_config=None,
        pricing_strategy=None,
        extended_stay_savings=None,
        hotel_to_apartment_conversion=False,
        cross_property_eligibility=False,
        conversion_options=[],
        projected_revenue=None,
        occupancy_forecast=None,
        conversion_potential=None,
        operations_analytics=None,
        maintenance_predictions=None,
        quality_analysis=None,
        resource_optimization=None,
        staff_analysis=None,
        created_at=now,
        updated_at=now,
        completed_at=None
    )