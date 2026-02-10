"""
Front Office department-specific staff models
Consolidated from multiple locations
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field

from .common import TaskPriority


class ReservationStatus(str, Enum):
    """Reservation status"""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class GuestRequestType(str, Enum):
    """Guest request types"""

    ROOM_SERVICE = "room_service"
    MAINTENANCE = "maintenance"
    CONCIERGE = "concierge"
    TRANSPORTATION = "transportation"
    INFORMATION = "information"
    COMPLAINT = "complaint"


class Reservation(BaseModel):
    """Guest reservation details"""

    reservation_id: str
    guest_name: str
    room_number: str
    check_in_date: datetime
    check_out_date: datetime
    number_of_guests: int = Field(ge=1)
    room_type: str
    rate_code: Optional[str] = None
    status: ReservationStatus = ReservationStatus.PENDING
    special_requests: List[str] = Field(default_factory=list)
    total_amount: float = Field(ge=0)
    created_by: Optional[str] = None


class GuestRequest(BaseModel):
    """Guest service request"""

    request_id: str
    guest_name: str
    room_number: str
    request_type: GuestRequestType
    description: str
    priority: TaskPriority = TaskPriority.MEDIUM
    status: str = "pending"
    created_time: datetime
    assigned_to: Optional[str] = None
    completed_time: Optional[datetime] = None
    resolution_notes: Optional[str] = None


class FrontOfficeSkills(BaseModel):
    """Front Office-specific skills"""

    languages_spoken: List[str] = Field(default_factory=list)
    software_proficiency: List[str] = Field(default_factory=list)  # PMS, booking systems, etc.
    customer_service_techniques: List[str] = Field(default_factory=list)
    conflict_resolution_skills: List[str] = Field(default_factory=list)
    upselling_techniques: List[str] = Field(default_factory=list)
    local_knowledge: List[str] = Field(default_factory=list)  # Attractions, restaurants, etc.
    certifications: List[str] = Field(default_factory=list)
    years_experience: int = Field(ge=0, le=50)
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0, default=3.0)


class FrontOfficeAssignment(BaseModel):
    """Current Front Office assignment"""

    assigned_desk: Optional[str] = None  # Reception, concierge, etc.
    current_reservations: List[Reservation] = Field(default_factory=list)
    pending_checkouts: List[Dict[str, Any]] = Field(default_factory=list)
    guest_requests_in_progress: List[GuestRequest] = Field(default_factory=list)
    current_workload: float = Field(default=0, ge=0)
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)
    check_ins_processed_today: int = Field(default=0, ge=0)
    complaints_resolved: int = Field(default=0, ge=0)


class FrontOfficePerformance(BaseModel):
    """Front Office performance metrics"""

    check_in_accuracy_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0, default=3.0)
    upselling_revenue: float = Field(default=0, ge=0)
    complaint_resolution_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    team_collaboration_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    average_check_in_time: Optional[float] = Field(None)  # Minutes per guest


class FrontOfficeStaff(BaseModel):
    """Complete Front Office staff profile"""

    employee_id: str
    front_office_skills: FrontOfficeSkills
    current_assignment: Optional[FrontOfficeAssignment] = None
    performance: Optional[Dict[str, Any]] = None
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)


# Export list for easy importing
__all__ = [
    "ReservationStatus",
    "GuestRequestType",
    "Reservation",
    "GuestRequest",
    "FrontOfficeSkills",
    "FrontOfficeAssignment",
    "FrontOfficePerformance",
    "FrontOfficeStaff",
]
