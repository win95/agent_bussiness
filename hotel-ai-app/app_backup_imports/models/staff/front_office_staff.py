"""
Front Office department-specific staff models
"""
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator

from .employee_base import EmployeeBase
from .common import ShiftSchedule, AvailabilityStatus, TaskPriority

class FrontOfficeRoleType(str, Enum):
    RECEPTIONIST = "receptionist"
    FRONT_DESK_AGENT = "front_desk_agent"
    CONCIERGE = "concierge"
    GUEST_SERVICE_AGENT = "guest_service_agent"
    NIGHT_AUDITOR = "night_auditor"
    FRONT_OFFICE_MANAGER = "front_office_manager"
    RESERVATION_AGENT = "reservation_agent"
    BELL_STAFF = "bell_staff"
    VALET_PARKER = "valet_parker"
    DOORPERSON = "doorperson"

class GuestRequestType(str, Enum):
    CHECK_IN = "check_in"
    CHECK_OUT = "check_out"
    ROOM_CHANGE = "room_change"
    LATE_CHECKOUT = "late_checkout"
    EARLY_CHECKIN = "early_checkin"
    WAKE_UP_CALL = "wake_up_call"
    ROOM_SERVICE = "room_service"
    TRANSPORTATION = "transportation"
    INFORMATION = "information"
    COMPLAINT = "complaint"
    SPECIAL_REQUEST = "special_request"

class RoomType(str, Enum):
    STANDARD = "standard"
    DELUXE = "deluxe"
    SUITE = "suite"
    EXECUTIVE_SUITE = "executive_suite"
    PRESIDENTIAL_SUITE = "presidential_suite"
    CONNECTING = "connecting"
    FAMILY = "family"
    HANDICAPPED = "handicapped"

class Reservation(BaseModel):
    """Guest reservation details"""
    reservation_id: str
    guest_name: str
    guest_contact: str
    check_in_date: date
    check_out_date: date
    room_type: RoomType
    room_number: Optional[str] = None
    number_of_guests: int = Field(ge=1, le=10)
    rate_code: str
    total_amount: float = Field(ge=0)
    status: str = "confirmed"  # confirmed, checked_in, checked_out, cancelled, no_show
    special_requests: List[str] = Field(default_factory=list)
    loyalty_member_id: Optional[str] = None
    payment_method: str
    agent_id: Optional[str] = None  # which staff handled this reservation
    
    @validator('check_out_date')
    def validate_dates(cls, v, values):
        if 'check_in_date' in values and v <= values['check_in_date']:
            raise ValueError('Check-out date must be after check-in date')
        return v

class GuestRequest(BaseModel):
    """Guest service request"""
    request_id: str
    guest_name: str
    room_number: Optional[str] = None
    request_type: GuestRequestType
    priority: TaskPriority
    description: str
    requested_time: datetime
    requested_completion_time: Optional[datetime] = None
    status: str = "pending"  # pending, in_progress, completed, cancelled
    assigned_agent_id: Optional[str] = None
    completed_time: Optional[datetime] = None
    guest_satisfaction: Optional[int] = Field(None, ge=1, le=5)
    notes: Optional[str] = None

class FrontOfficeSkills(BaseModel):
    """Front Office-specific skills and certifications"""
    roles: List[FrontOfficeRoleType] = []
    languages_spoken: List[str] = Field(default_factory=list, description="Language codes: en, es, fr, etc.")
    computer_systems: List[str] = Field(default_factory=list, description="PMS, POS, etc.")
    customer_service_techniques: List[str] = Field(default_factory=list)
    upselling_techniques: List[str] = Field(default_factory=list)
    conflict_resolution_skills: List[str] = Field(default_factory=list)
    local_knowledge_level: float = Field(ge=1.0, le=5.0, default=3.0)
    financial_authority_level: float = Field(ge=0, le=10000.0)  # max compensation amount
    certifications: List[str] = Field(default_factory=list)  # cpr, first_aid, hospitality_cert
    years_experience: int = Field(ge=0, le=50)
    average_checkins_per_shift: float = Field(ge=0, le=50.0)
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0, default=3.0)

class FrontOfficeAssignment(BaseModel):
    """Current Front Office assignment details"""
    current_guests_served: List[str] = Field(default_factory=list)  # guest names/IDs
    pending_requests: List[GuestRequest] = Field(default_factory=list)
    requests_in_progress: List[GuestRequest] = Field(default_factory=list)
    completed_requests_today: List[GuestRequest] = Field(default_factory=list)
    workstation_number: Optional[str] = None
    shift_supervisor_id: Optional[str] = None
    team_members: List[str] = Field(default_factory=list)
    assigned_sections: List[str] = Field(default_factory=list)  # desk areas, floor sections
    
    @property
    def current_workload(self) -> int:
        """Calculate current workload score"""
        active_requests = len(self.pending_requests) + len(self.requests_in_progress)
        guest_pressure = len(self.current_guests_served) * 2
        return active_requests + guest_pressure

class FrontOfficePerformance(BaseModel):
    """Front Office performance metrics"""
    checkins_processed_today: int = 0
    checkouts_processed_today: int = 0
    reservations_created_today: int = 0
    guest_requests_handled_today: int = 0
    average_checkin_time: float = Field(ge=1.0, le=30.0)  # minutes
    average_checkout_time: float = Field(ge=1.0, le=20.0)  # minutes
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0)
    upselling_revenue_today: float = Field(ge=0)
    complaint_resolution_rate: float = Field(ge=0.0, le=1.0)
    no_show_rate: float = Field(ge=0.0, le=1.0)
    loyalty_program_signups: int = 0
    positive_reviews_received: int = 0
    team_collaboration_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    accuracy_score: float = Field(ge=1.0, le=5.0)  # billing, reservations accuracy

class FrontOfficeStaff(EmployeeBase):
    """Complete Front Office staff profile"""
    department: str = Field(default="front_office")
    job_title: str = Field(..., pattern=r'^(Receptionist|Front Desk Agent|Concierge|Guest Service Agent|Night Auditor|Front Office Manager|Reservation Agent|Bell Staff|Valet Parker|Doorperson)$')
    
    # Front Office-specific attributes
    skills: FrontOfficeSkills = Field(default_factory=lambda: FrontOfficeSkills(
        roles=[],
        languages_spoken=[],
        computer_systems=[],
        customer_service_techniques=[],
        upselling_techniques=[],
        conflict_resolution_skills=[],
        local_knowledge_level=3.0,
        financial_authority_level=0.0,
        certifications=[],
        years_experience=0,
        average_checkins_per_shift=0.0,
        customer_satisfaction_score=3.0
    ))
    current_assignment: FrontOfficeAssignment = Field(default_factory=lambda: FrontOfficeAssignment())
    performance: FrontOfficePerformance = Field(default_factory=lambda: FrontOfficePerformance(
        checkins_processed_today=0,
        checkouts_processed_today=0,
        reservations_created_today=0,
        guest_requests_handled_today=0,
        average_checkin_time=10.0,
        average_checkout_time=5.0,
        customer_satisfaction_score=3.0,
        upselling_revenue_today=0.0,
        complaint_resolution_rate=1.0,
        no_show_rate=0.0,
        loyalty_program_signups=0,
        positive_reviews_received=0,
        team_collaboration_score=3.0,
        accuracy_score=3.0
    ))
    
    # Additional Front Office fields
    uniform_size: Optional[str] = Field(None, pattern=r'^(XS|S|M|L|XL|XXL|3XL)$')
    name_tag: Optional[str] = None
    cpr_certified: bool = False
    first_aid_certified: bool = False
    can_handle_cash: bool = True
    can_process_payments: bool = True
    physical_presentation_level: str = Field(default="professional", pattern=r'^(casual|professional|formal)$')
    stress_handling_level: str = Field(default="medium", pattern=r'^(low|medium|high)$')
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }
    
    @validator('job_title')
    def validate_job_title_skills(cls, v, values):
        """Ensure required skills match job title"""
        skills = values.get('skills')
        if not skills:
            return v
            
        if 'Manager' in v:
            if 'Front Office Manager' not in skills.roles:
                raise ValueError(f'{v} requires Front Office Manager role')
                
        if 'Concierge' in v and skills.local_knowledge_level < 4.0:
            raise ValueError('Concierge requires high local knowledge (4.0+)')
            
        if 'Night Auditor' in v and 'night_auditor' not in skills.roles:
            raise ValueError('Night Auditor requires night_auditor role')
            
        return v
    
    @property
    def efficiency_score(self) -> float:
        """Calculate overall Front Office efficiency score (1-10)"""
        base_score = 5.0
        
        # Performance factors
        if self.performance.average_checkin_time < 5:
            base_score += 1.5
        elif self.performance.average_checkin_time < 8:
            base_score += 1.0
            
        if self.performance.customer_satisfaction_score >= 4.5:
            base_score += 2.0
        elif self.performance.customer_satisfaction_score >= 4.0:
            base_score += 1.5
            
        if self.performance.complaint_resolution_rate >= 0.95:
            base_score += 1.5
        elif self.performance.complaint_resolution_rate >= 0.90:
            base_score += 1.0
            
        if self.performance.accuracy_score >= 4.5:
            base_score += 1.0
            
        # Skills factors
        if self.skills.years_experience >= 5:
            base_score += 0.5
        if len(self.skills.languages_spoken) >= 2:
            base_score += 0.5
        if self.skills.local_knowledge_level >= 4.0:
            base_score += 0.5
            
        return min(10.0, max(1.0, base_score))
    
    @property
    def recommended_workload(self) -> int:
        """Calculate recommended guest interactions per shift"""
        base = 20  # guest interactions per shift
        
        # Adjust based on experience
        if self.skills.years_experience >= 10:
            base += 10
        elif self.skills.years_experience >= 5:
            base += 5
        elif self.skills.years_experience < 2:
            base -= 5
            
        # Adjust based on role
        if 'Concierge' in self.job_title:
            base += 5  # Concierge handles more complex requests
        elif 'Night Auditor' in self.job_title:
            base -= 5  # Night shifts are slower
            
        # Adjust based on efficiency
        if self.performance.average_checkin_time < 5:
            base += 8
        elif self.performance.average_checkin_time > 15:
            base -= 8
            
        # Adjust based on language skills
        if len(self.skills.languages_spoken) >= 3:
            base += 5  # Can handle international guests
            
        return max(5, min(50, base))
    
    def check_in_guest(self, reservation: Reservation) -> bool:
        """Process guest check-in"""
        reservation.status = "checked_in"
        reservation.agent_id = self.employee_id
        self.performance.checkins_processed_today += 1
        
        # Add to current guests
        guest_info = f"{reservation.guest_name} ({reservation.room_number})"
        self.current_assignment.current_guests_served.append(guest_info)
        
        return True
    
    def handle_guest_request(self, request: GuestRequest) -> bool:
        """Assign and handle a guest request"""
        request.assigned_agent_id = self.employee_id
        request.status = "in_progress"
        self.current_assignment.requests_in_progress.append(request)
        return True
    
    def complete_request(self, request: GuestRequest, satisfaction: Optional[int] = None) -> bool:
        """Complete a guest request"""
        request.status = "completed"
        request.completed_time = datetime.utcnow()
        if satisfaction:
            request.guest_satisfaction = satisfaction
            
        # Move from in_progress to completed
        if request in self.current_assignment.requests_in_progress:
            self.current_assignment.requests_in_progress.remove(request)
        self.current_assignment.completed_requests_today.append(request)
        self.performance.guest_requests_handled_today += 1
        
        return True
    
    def process_checkout(self, reservation: Reservation) -> bool:
        """Process guest check-out"""
        reservation.status = "checked_out"
        self.performance.checkouts_processed_today += 1
        
        # Remove from current guests
        guest_info = f"{reservation.guest_name} ({reservation.room_number})"
        if guest_info in self.current_assignment.current_guests_served:
            self.current_assignment.current_guests_served.remove(guest_info)
            
        return True

# Export list for easy importing
__all__ = [
    'FrontOfficeStaff',
    'FrontOfficeSkills',
    'FrontOfficeAssignment',
    'FrontOfficePerformance',
    'Reservation',
    'GuestRequest',
    'FrontOfficeRoleType',
    'GuestRequestType',
    'RoomType'
]