# workflows/reservations/reservation_state.py
"""
Domain-specific state for reservation workflows
Handles hotel reservations, apartment leases, and booking management
"""

from typing import TypedDict, Annotated, Optional, List, Dict, Any
from core.langchain_compat import AnyMessage, warn_if_unavailable
from langgraph.graph.message import add_messages
from datetime import datetime

class ReservationWorkflowState(TypedDict):
    """State for reservation and lease workflows"""
    
    # Message history for context and audit
    messages: Annotated[List[AnyMessage], add_messages]
    
    # Request metadata
    request_text: str
    request_source: str  # "client", "employee", "system"
    guest_language: str
    thread_id: Optional[str]
    
    # Reservation/Lease details
    reservation_type: Optional[str]  # "hotel_reservation", "apartment_lease"
    checkin_date: Optional[str]
    checkout_date: Optional[str]
    lease_start_date: Optional[str]
    lease_end_date: Optional[str]
    
    # Guest/Tenant information
    guest_info: Dict[str, Any]
    tenant_info: Dict[str, Any]
    guest_name: Optional[str]
    guest_email: Optional[str]
    guest_phone: Optional[str]
    number_of_guests: Optional[int]
    
    # Room/Unit information
    room_type: Optional[str]
    room_id: Optional[str]
    unit_id: Optional[str]
    unit_type: Optional[str]  # "studio", "one_bedroom", "two_bedroom", "three_bedroom"
    property_id: Optional[str]
    
    # Pricing and payment
    nightly_rate: Optional[float]
    monthly_rent: Optional[float]
    total_amount: Optional[float]
    payment_method: Optional[str]
    payment_status: Optional[str]
    
    # Workflow status
    workflow_status: str  # "searching", "checking_availability", "booking", "confirmed", "cancelled"
    assigned_agent_id: Optional[str]
    assigned_agent_name: Optional[str]
    
    # Results and outputs
    result_message: Optional[str]
    reservation_id: Optional[str]
    confirmation_number: Optional[str]
    booking_reference: Optional[str]
    
    # Error handling
    error_message: Optional[str]
    retry_count: int
    
    # Audit trail
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

# Helper functions for reservation state
def create_initial_reservation_state(
    request_text: str,
    request_source: str = "client",
    guest_language: str = "en",
    thread_id: Optional[str] = None
) -> ReservationWorkflowState:
    """Create initial reservation workflow state"""
    return ReservationWorkflowState(
        messages=[],
        request_text=request_text,
        request_source=request_source,
        guest_language=guest_language,
        thread_id=thread_id,
        reservation_type=None,
        checkin_date=None,
        checkout_date=None,
        lease_start_date=None,
        lease_end_date=None,
        guest_info={},
        tenant_info={},
        guest_name=None,
        guest_email=None,
        guest_phone=None,
        number_of_guests=None,
        room_type=None,
        room_id=None,
        unit_id=None,
        unit_type=None,
        property_id=None,
        nightly_rate=None,
        monthly_rent=None,
        total_amount=None,
        payment_method=None,
        payment_status=None,
        workflow_status="received",
        assigned_agent_id=None,
        assigned_agent_name=None,
        result_message=None,
        reservation_id=None,
        confirmation_number=None,
        booking_reference=None,
        error_message=None,
        retry_count=0,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        completed_at=None
    )

def is_hotel_reservation(state: ReservationWorkflowState) -> bool:
    """Check if this is a hotel reservation"""
    return state.get('reservation_type') == 'hotel_reservation' or (
        state.get('checkin_date') and state.get('checkout_date')
    )

def is_apartment_lease(state: ReservationWorkflowState) -> bool:
    """Check if this is an apartment lease"""
    return state.get('reservation_type') == 'apartment_lease' or (
        state.get('lease_start_date') and state.get('lease_end_date')
    )

def update_reservation_status(state: ReservationWorkflowState, status: str, message: str = None) -> ReservationWorkflowState:
    """Update reservation workflow status"""
    state['workflow_status'] = status
    state['updated_at'] = datetime.utcnow()
    if message:
        state['result_message'] = message
    
    return state

def add_reservation_error(state: ReservationWorkflowState, error: str) -> ReservationWorkflowState:
    """Add error to reservation state"""
    state['error_message'] = error
    state['retry_count'] = state.get('retry_count', 0) + 1
    state['updated_at'] = datetime.utcnow()
    return state