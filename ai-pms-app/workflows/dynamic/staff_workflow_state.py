# ai-pms-app/workflows/dynamic/staff_workflow_state.py
"""
Enhanced Staff-Centric Workflow State
Replaces DynamicWorkflowState with staff agent coordination capabilities
Preserves all existing business rules while enabling multi-agent coordination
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

class StaffWorkflowState(TypedDict):
    """Enhanced staff-centric workflow state with multi-agent coordination"""

    # === CORE REQUEST METADATA (Preserve existing) ===
    messages: Annotated[List[AnyMessage], add_messages]
    request_text: str
    request_source: str                          # "client", "employee", "system"
    guest_language: str
    thread_id: Optional[str]

    # === LLM ANALYSIS RESULTS (Preserve existing) ===
    intent: Optional[str]
    selected_task_id: Optional[str]
    action_params: Dict[str, Any]
    confidence: Optional[float]

    # === PROPERTY CONTEXT (Enhanced) ===
    property_context: Dict[str, Any]            # Multi-property metadata
    property_type: Optional[str]                  # "hotel", "apartment", "mixed"
    property_id: Optional[str]                    # Specific property ID
    
    # === AGENT COORDINATION CONTEXT (NEW) ===
    agent_coordination: Dict[str, Any]              # Multi-agent coordination state
    primary_agent_id: Optional[str]              # Lead agent for request
    supporting_agents: List[str]                  # Supporting agents
    coordination_protocol: Optional[str]            # sequential, parallel, collaborative
    agent_handoffs: List[Dict[str, Any]]        # Agent handoff history
    coordination_state: Optional[Dict[str, Any]]   # Current coordination status
    
    # === DEPARTMENT CONTEXT (NEW) ===
    requesting_department: Optional[str]            # Department initiating request
    involved_departments: List[str]                # All departments involved
    cross_department_coordination: bool            # Flag for cross-department work
    department_approval_required: bool              # Department-level approval needed
    department_approval_status: Optional[str]       # Approval workflow status
    
    # === BUSINESS RULES CONTEXT (Preserved + Enhanced) ===
    risk_assessment: Dict[str, Any]             # Risk level and factors
    confirmation_required: bool                    # Multi-factor confirmation needed
    human_escalation_triggered: bool             # Human intervention flag
    business_rule_violations: List[str]          # Business rule violations
    compliance_checks: List[Dict[str, Any]]       # Business compliance results
    
    # === SKILL & AUTHORITY CONTEXT (NEW) ===
    required_skills: List[str]                    # Skills needed for request
    available_skills: Dict[str, List[str]]         # Available skills by department
    authority_level_required: int                  # Minimum authority level
    delegated_authority: Dict[str, Any]           # Temporary authority grants
    skill_matching_results: Dict[str, Any]        # Skill matching scores
    
    # === EXECUTION CONTEXT (Enhanced) ===
    execution_plan: List[Dict[str, Any]]          # Step-by-step execution plan
    parallel_tasks: List[Dict[str, Any]]          # Parallel task definitions
    task_dependencies: Dict[str, List[str]]        # Task dependency graph
    agent_workload: Dict[str, Dict[str, Any]]     # Current agent workload
    execution_history: List[Dict[str, Any]]        # Execution history
    
    # === COMPLIANCE & AUDIT (Preserved + Enhanced) ===
    audit_trail: List[Dict[str, Any]]            # Complete action audit
    compliance_checks: List[Dict[str, Any]]       # Business compliance results
    business_metrics: Dict[str, Any]              # KPI tracking
    error_recovery_state: Dict[str, Any]           # Error recovery tracking
    
    # === HOTEL-SPECIFIC CONTEXT (Preserved) ===
    hotel_context: Dict[str, Any]               # Hotel-specific metadata
    requires_rooms: bool
    requires_guests: bool
    requires_pricing: bool
    intent_type: Optional[str]                  # Specific hotel intent classification
    
    # === APARTMENT-SPECIFIC CONTEXT (Preserved) ===
    requires_leasing: bool                       # Lease-related operations
    requires_maintenance_request: bool            # Maintenance operations
    requires_tenant_screening: bool               # Tenant screening
    requires_lease_management: bool               # Lease administration
    
    # === OPERATION RESULTS (Enhanced) ===
    result_message: Optional[str]
    executed_tasks: List[Dict]                  # History of completed tasks
    booking_reference: Optional[str]             # Generated booking reference
    room_assignments: List[Dict]               # Room assignment history
    guest_notifications: List[Dict]             # Notification history
    staff_coordination_results: Dict[str, Any]     # Staff coordination outcomes
    
    # === FLOW CONTROL (Preserved + Enhanced) ===
    workflow_status: str                        # received, analyzing, executing, parallel, pending_human, completed, failed
    flow_decision: str                          # continue, switch, parallel, stop, pending_human
    pending_human: bool
    human_input_required: List[str]
    error_recovery_attempts: int
    completion_reason: Optional[str]                # staff_coordination_complete, human_completed, etc.

def create_default_staff_state(
    request_text: str,
    request_source: str = "client",
    guest_language: str = "en",
    thread_id: Optional[str] = None
) -> StaffWorkflowState:
    """Create default staff workflow state with all required fields initialized"""
    
    return StaffWorkflowState(
        # Core request metadata
        messages=[],
        request_text=request_text,
        request_source=request_source,
        guest_language=guest_language,
        thread_id=thread_id,
        
        # Agent coordination context (initialized)
        agent_coordination={},
        primary_agent_id=None,
        supporting_agents=[],
        coordination_protocol=None,
        agent_handoffs=[],
        coordination_state={},
        
        # Department context (initialized)
        requesting_department=None,
        involved_departments=[],
        cross_department_coordination=False,
        department_approval_required=False,
        department_approval_status=None,
        
        # Business rules context (initialized)
        risk_assessment={},
        confirmation_required=False,
        human_escalation_triggered=False,
        business_rule_violations=[],
        compliance_checks=[],
        
        # Skill & authority context (initialized)
        required_skills=[],
        available_skills={},
        authority_level_required=1,
        delegated_authority={},
        skill_matching_results={},
        
        # Execution context (initialized)
        execution_plan=[],
        parallel_tasks=[],
        task_dependencies={},
        agent_workload={},
        execution_history=[],
        
        # Compliance & audit (initialized)
        audit_trail=[],
        # compliance_checks=[],  # Already initialized above
        business_metrics={},
        error_recovery_state={"attempts": 0},
        
        # Property context (preserve existing initialization)
        property_context={},
        property_type=None,
        property_id=None,
        
        # Hotel-specific context (preserve existing initialization)
        hotel_context={},
        requires_rooms=False,
        requires_guests=False,
        requires_pricing=False,
        intent_type=None,
        
        # Apartment-specific context (preserve existing initialization)
        requires_leasing=False,
        requires_maintenance_request=False,
        requires_tenant_screening=False,
        requires_lease_management=False,
        
        # LLM analysis (preserve existing initialization)
        intent=None,
        selected_task_id=None,
        action_params={},
        confidence=0.0,
        
        # Operation results (initialized)
        result_message=None,
        executed_tasks=[],
        booking_reference=None,
        room_assignments=[],
        guest_notifications=[],
        staff_coordination_results={},
        
        # Flow control (preserve existing initialization)
        workflow_status="received",
        flow_decision="continue",
        pending_human=False,
        human_input_required=[],
        error_recovery_attempts=0,
        completion_reason=None
    )

def extract_department_from_agent_id(ontology_id: str) -> Optional[str]:
    """Extract department code from staff agent ontology ID"""
    if not ontology_id or not ontology_id.startswith("ONTO-"):
        return None
    
    # Extract department code (ONTO-FD-123456 -> FD)
    parts = ontology_id.split("-")
    if len(parts) >= 2:
        return parts[1]
    
    return None

def extract_staff_reference_from_ontology_id(ontology_id: str) -> Optional[str]:
    """Extract staff reference from ontology ID"""
    if not ontology_id or not ontology_id.startswith("ONTO-"):
        return None
    
    # For now, we'll generate based on pattern
    dept_code = extract_department_from_agent_id(ontology_id)
    if dept_code:
        # Generate staff reference from ontology number
        parts = ontology_id.split("-")
        if len(parts) >= 3:
            number = parts[2]
            dept_num = int(number[-4:])  # Last 4 digits
            return f"{dept_code}-{dept_num:04d}"
    
    return None

def is_staff_agent_state(state: StaffWorkflowState) -> bool:
    """Check if state is a staff workflow state"""
    return 'agent_coordination' in state and 'primary_agent_id' in state

def get_agent_coordination_summary(state: StaffWorkflowState) -> Dict[str, Any]:
    """Get summary of agent coordination for monitoring"""
    
    return {
        "primary_agent": state.get("primary_agent_id"),
        "supporting_agents_count": len(state.get("supporting_agents", [])),
        "coordination_protocol": state.get("coordination_protocol"),
        "involved_departments": state.get("involved_departments", []),
        "cross_department_coordination": state.get("cross_department_coordination", False),
        "coordination_state": state.get("coordination_state", {}),
        "handoffs_count": len(state.get("agent_handoffs", []))
    }