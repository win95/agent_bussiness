# workflows/housekeeping/housekeeping_state.py
"""
Domain-specific state for housekeeping workflows
Handles room turnover, maintenance, cleaning schedules, and facility management
"""

from typing import TypedDict, Annotated, Optional, List, Dict, Any
from core.langchain_compat import AnyMessage, warn_if_unavailable
from langgraph.graph.message import add_messages
from datetime import datetime

class HousekeepingWorkflowState(TypedDict):
    """State for housekeeping and maintenance workflows"""
    
    # Message history for context and audit
    messages: Annotated[List[AnyMessage], add_messages]
    
    # Request metadata
    request_text: str
    request_source: str  # "client", "employee", "system"
    guest_language: str
    thread_id: Optional[str]
    
    # Room/Unit information
    room_id: Optional[str]
    unit_id: Optional[str]
    property_id: Optional[str]
    room_number: Optional[str]
    room_type: Optional[str]
    
    # Task information
    task_type: Optional[str]  # "cleaning", "maintenance", "turnover", "inspection"
    task_priority: Optional[str]  # "low", "medium", "high", "emergency"
    task_description: Optional[str]
    reported_issue: Optional[str]
    
    # Staff assignment
    assigned_staff_id: Optional[str]
    assigned_staff_name: Optional[str]
    staff_role: Optional[str]  # "housekeeper", "maintenance", "supervisor"
    staff_availability: Dict[str, Any]
    
    # Scheduling
    scheduled_time: Optional[datetime]
    estimated_duration: Optional[int]  # minutes
    start_time: Optional[datetime]
    completion_time: Optional[datetime]
    
    # Status tracking
    workflow_status: str  # "requested", "assigned", "in_progress", "completed", "cancelled"
    completion_status: Optional[str]  # "completed", "partially_completed", "failed"
    quality_score: Optional[float]  # 1-5 rating
    
    # Supplies and equipment
    required_supplies: List[str]
    used_supplies: List[str]
    equipment_needed: List[str]
    
    # Guest context
    guest_id: Optional[str]
    guest_name: Optional[str]
    checkout_time: Optional[datetime]
    next_checkin_time: Optional[datetime]
    
    # Communication
    notifications_sent: List[str]
    guest_notified: bool
    staff_notified: bool
    
    # Results and outputs
    result_message: Optional[str]
    task_notes: Optional[str]
    issues_found: List[str]
    follow_up_required: bool
    follow_up_tasks: List[Dict[str, Any]]
    
    # Error handling
    error_message: Optional[str]
    retry_count: int
    
    # Audit trail
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

# Helper functions for housekeeping state
def create_initial_housekeeping_state(
    request_text: str,
    request_source: str = "employee",
    guest_language: str = "en",
    thread_id: Optional[str] = None
) -> HousekeepingWorkflowState:
    """Create initial housekeeping workflow state"""
    return HousekeepingWorkflowState(
        messages=[],
        request_text=request_text,
        request_source=request_source,
        guest_language=guest_language,
        thread_id=thread_id,
        room_id=None,
        unit_id=None,
        property_id=None,
        room_number=None,
        room_type=None,
        task_type=None,
        task_priority=None,
        task_description=None,
        reported_issue=None,
        assigned_staff_id=None,
        assigned_staff_name=None,
        staff_role=None,
        staff_availability={},
        scheduled_time=None,
        estimated_duration=None,
        start_time=None,
        completion_time=None,
        workflow_status="received",
        completion_status=None,
        quality_score=None,
        required_supplies=[],
        used_supplies=[],
        equipment_needed=[],
        guest_id=None,
        guest_name=None,
        checkout_time=None,
        next_checkin_time=None,
        notifications_sent=[],
        guest_notified=False,
        staff_notified=False,
        result_message=None,
        task_notes=None,
        issues_found=[],
        follow_up_required=False,
        follow_up_tasks=[],
        error_message=None,
        retry_count=0,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        completed_at=None
    )

def is_cleaning_task(state: HousekeepingWorkflowState) -> bool:
    """Check if this is a cleaning task"""
    return state.get('task_type') == 'cleaning' or 'clean' in state.get('request_text', '').lower()

def is_maintenance_task(state: HousekeepingWorkflowState) -> bool:
    """Check if this is a maintenance task"""
    return state.get('task_type') == 'maintenance' or any(
        keyword in state.get('request_text', '').lower()
        for keyword in ['repair', 'fix', 'broken', 'maintenance', 'issue']
    )

def is_room_turnover(state: HousekeepingWorkflowState) -> bool:
    """Check if this is a room turnover task"""
    return state.get('task_type') == 'turnover' or 'turnover' in state.get('request_text', '').lower()

def update_housekeeping_status(state: HousekeepingWorkflowState, status: str, message: str = None) -> HousekeepingWorkflowState:
    """Update housekeeping workflow status"""
    state['workflow_status'] = status
    state['updated_at'] = datetime.utcnow()
    if message:
        state['result_message'] = message
    
    return state

def assign_housekeeping_staff(state: HousekeepingWorkflowState, staff_id: str, staff_name: str, role: str) -> HousekeepingWorkflowState:
    """Assign staff to housekeeping task"""
    state['assigned_staff_id'] = staff_id
    state['assigned_staff_name'] = staff_name
    state['staff_role'] = role
    state['staff_notified'] = True
    state['updated_at'] = datetime.utcnow()
    
    return state

def add_housekeeping_issue(state: HousekeepingWorkflowState, issue: str) -> HousekeepingWorkflowState:
    """Add issue found during housekeeping"""
    state['issues_found'].append(issue)
    state['follow_up_required'] = True
    state['updated_at'] = datetime.utcnow()
    
    return state