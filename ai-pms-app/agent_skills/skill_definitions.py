# app/agent_skills/skill_definitions.py
"""
Agent Skill Definitions and Data Models
Consolidated skill system for hotel and apartment operations
"""

from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel
import uuid


class SkillCategory(str, Enum):
    """Skill categories for agent capabilities"""
    HOTEL_OPERATIONS = "hotel"
    APARTMENT_OPERATIONS = "apartment"
    CUSTOMER_SERVICE = "customer_service"
    RESERVATION_MANAGEMENT = "reservations"
    MAINTENANCE = "maintenance"
    COMMUNICATION = "communication"
    FINANCIAL = "financial"
    ADMINISTRATIVE = "administrative"


class SkillLevel(str, Enum):
    """Skill proficiency levels"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class SkillStatus(str, Enum):
    """Skill status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    EXPIRED = "expired"
    IN_TRAINING = "in_training"


class SkillDefinition(BaseModel):
    """Single skill definition"""
    skill_id: str
    name: str
    category: SkillCategory
    level: SkillLevel
    description: str
    prerequisites: List[str] = []
    required_groups: List[str] = []
    certification_required: bool = False
    valid_period_days: int = 365
    created_at: datetime
    updated_at: Optional[datetime] = None


class AgentSkillProfile(BaseModel):
    """Agent's complete skill profile"""
    agent_id: str
    skills: Dict[str, Dict[str, Any]] = {}  # skill_id -> skill_data
    certifications: List[Dict[str, Any]] = []
    training_records: List[Dict[str, Any]] = []
    skill_gaps: List[str] = []
    skill_endorsements: Dict[str, List[str]] = {}  # skill_id -> endorsed_by
    last_assessment: Optional[datetime] = None
    next_review_date: Optional[datetime] = None


class SkillEndorsement(BaseModel):
    """Skill endorsement from another agent"""
    endorsement_id: str
    skill_id: str
    endorser_agent_id: str
    recipient_agent_id: str
    competency_level: SkillLevel
    comments: Optional[str] = None
    created_at: datetime


class SkillAssessment(BaseModel):
    """Skill assessment record"""
    assessment_id: str
    agent_id: str
    skill_id: str
    assessor_agent_id: str
    score: float  # 0-100
    level_achieved: SkillLevel
    assessment_date: datetime
    next_reassessment_date: datetime
    notes: Optional[str] = None
    recommendations: List[str] = []


class ComprehensiveSkillLibrary:
    """Central skill library with all available skills"""
    
    def __init__(self):
        self.skills = self._initialize_skill_library()
    
    def _initialize_skill_library(self) -> Dict[str, SkillDefinition]:
        """Initialize comprehensive skill library"""
        now = datetime.utcnow()
        
        skills = {
            # Hotel Operations Skills
            "hotel_checkin": SkillDefinition(
                skill_id="hotel_checkin",
                name="Hotel Check-in Processing",
                category=SkillCategory.HOTEL_OPERATIONS,
                level=SkillLevel.INTERMEDIATE,
                description="Process guest check-ins, ID verification, room assignment",
                prerequisites=["customer_service_basics", "property_access"],
                required_groups=["front_desk_agents", "guest_services"],
                certification_required=True,
                created_at=now
            ),
            
            "hotel_checkout": SkillDefinition(
                skill_id="hotel_checkout",
                name="Hotel Check-out Processing", 
                category=SkillCategory.HOTEL_OPERATIONS,
                level=SkillLevel.INTERMEDIATE,
                description="Process check-outs, payment collection, folio review",
                prerequisites=["hotel_checkin", "payment_processing"],
                required_groups=["front_desk_agents", "guest_services"],
                certification_required=True,
                created_at=now
            ),
            
            "room_management": SkillDefinition(
                skill_id="room_management",
                name="Room Status Management",
                category=SkillCategory.HOTEL_OPERATIONS,
                level=SkillLevel.ADVANCED,
                description="Manage room availability, status updates, housekeeping coordination",
                prerequisites=["hotel_checkin", "hotel_checkout"],
                required_groups=["front_desk_agents", "housekeeping"],
                certification_required=False,
                created_at=now
            ),
            
            # Reservation Management Skills
            "reservation_management": SkillDefinition(
                skill_id="reservation_management",
                name="Reservation Management",
                category=SkillCategory.RESERVATION_MANAGEMENT,
                level=SkillLevel.ADVANCED,
                description="Handle reservations, modifications, cancellations, guest communications",
                prerequisites=["customer_service_basics", "hotel_operations"],
                required_groups=["reservation_agents", "front_desk_agents"],
                certification_required=True,
                created_at=now
            ),
            
            "reservation_modifications": SkillDefinition(
                skill_id="reservation_modifications",
                name="Reservation Modifications",
                category=SkillCategory.RESERVATION_MANAGEMENT,
                level=SkillLevel.INTERMEDIATE,
                description="Process reservation changes, date modifications, room changes",
                prerequisites=["reservation_management"],
                required_groups=["reservation_agents"],
                certification_required=False,
                created_at=now
            ),
            
            # Apartment Operations Skills
            "apartment_leasing": SkillDefinition(
                skill_id="apartment_leasing",
                name="Apartment Leasing Operations",
                category=SkillCategory.APARTMENT_OPERATIONS,
                level=SkillLevel.ADVANCED,
                description="Handle apartment applications, lease agreements, tenant screening",
                prerequisites=["customer_service_basics", "legal_compliance"],
                required_groups=["leasing_agents", "property_managers"],
                certification_required=True,
                created_at=now
            ),
            
            "apartment_maintenance": SkillDefinition(
                skill_id="apartment_maintenance",
                name="Apartment Maintenance Coordination",
                category=SkillCategory.MAINTENANCE,
                level=SkillLevel.INTERMEDIATE,
                description="Coordinate maintenance requests, vendor management, issue resolution",
                prerequisites=["customer_service_basics", "property_access"],
                required_groups=["maintenance_coord", "property_managers"],
                certification_required=False,
                created_at=now
            ),
            
            "apartment_inspections": SkillDefinition(
                skill_id="apartment_inspections",
                name="Apartment Inspections",
                category=SkillCategory.APARTMENT_OPERATIONS,
                level=SkillLevel.ADVANCED,
                description="Conduct move-in/move-out inspections, condition assessments",
                prerequisites=["apartment_leasing", "apartment_maintenance"],
                required_groups=["property_managers", "leasing_agents"],
                certification_required=True,
                created_at=now
            ),
            
            # Customer Service Skills
            "customer_service_basics": SkillDefinition(
                skill_id="customer_service_basics",
                name="Basic Customer Service",
                category=SkillCategory.CUSTOMER_SERVICE,
                level=SkillLevel.BEGINNER,
                description="Fundamental customer service skills, communication, problem solving",
                prerequisites=[],
                required_groups=["all_agents"],
                certification_required=False,
                created_at=now
            ),
            
            "guest_communications": SkillDefinition(
                skill_id="guest_communications",
                name="Guest Communications",
                category=SkillCategory.COMMUNICATION,
                level=SkillLevel.INTERMEDIATE,
                description="Professional guest interactions, multilingual support, conflict resolution",
                prerequisites=["customer_service_basics"],
                required_groups=["front_desk_agents", "guest_services", "concierge"],
                certification_required=False,
                created_at=now
            ),
            
            # Financial Skills
            "payment_processing": SkillDefinition(
                skill_id="payment_processing",
                name="Payment Processing",
                category=SkillCategory.FINANCIAL,
                level=SkillLevel.INTERMEDIATE,
                description="Process payments, refunds, financial transactions, POS operations",
                prerequisites=["customer_service_basics"],
                required_groups=["front_desk_agents", "reservation_agents"],
                certification_required=True,
                created_at=now
            ),
            
            "billing_operations": SkillDefinition(
                skill_id="billing_operations",
                name="Billing Operations",
                category=SkillCategory.FINANCIAL,
                level=SkillLevel.ADVANCED,
                description="Manage billing, folio management, accounting integration",
                prerequisites=["payment_processing", "hotel_operations"],
                required_groups=["accounting", "front_desk_supervisors"],
                certification_required=True,
                created_at=now
            ),
            
            # Administrative Skills
            "reporting": SkillDefinition(
                skill_id="reporting",
                name="Operations Reporting",
                category=SkillCategory.ADMINISTRATIVE,
                level=SkillLevel.INTERMEDIATE,
                description="Generate operational reports, analytics, performance metrics",
                prerequisites=["hotel_operations"],
                required_groups=["supervisors", "managers", "administrative"],
                certification_required=False,
                created_at=now
            ),
            
            "compliance_management": SkillDefinition(
                skill_id="compliance_management",
                name="Compliance Management",
                category=SkillCategory.ADMINISTRATIVE,
                level=SkillLevel.EXPERT,
                description="Ensure regulatory compliance, safety standards, legal requirements",
                prerequisites=["hotel_operations", "apartment_operations"],
                required_groups=["managers", "compliance_officers"],
                certification_required=True,
                created_at=now
            )
        }
        
        return skills
    
    def get_skill(self, skill_id: str) -> Optional[SkillDefinition]:
        """Get skill definition by ID"""
        return self.skills.get(skill_id)
    
    def get_skills_by_category(self, category: SkillCategory) -> List[SkillDefinition]:
        """Get all skills in a category"""
        return [skill for skill in self.skills.values() if skill.category == category]
    
    def get_skills_by_level(self, level: SkillLevel) -> List[SkillDefinition]:
        """Get all skills at a specific level"""
        return [skill for skill in self.skills.values() if skill.level == level]
    
    def get_prerequisites_for_skill(self, skill_id: str) -> List[str]:
        """Get prerequisite skills for a given skill"""
        skill = self.get_skill(skill_id)
        return skill.prerequisites if skill else []
    
    def validate_skill_progression(self, agent_skills: List[str], target_skill: str) -> Dict[str, Any]:
        """Validate if agent has prerequisites for target skill"""
        target = self.get_skill(target_skill)
        if not target:
            return {"valid": False, "error": "Target skill not found"}
        
        missing_prereqs = []
        for prereq in target.prerequisites:
            if prereq not in agent_skills:
                missing_prereqs.append(prereq)
        
        return {
            "valid": len(missing_prereqs) == 0,
            "missing_prerequisites": missing_prereqs,
            "target_skill": target_skill,
            "agent_has_required_count": len(target.prerequisites) - len(missing_prereqs),
            "total_required_count": len(target.prerequisites)
        }


# Global skill library instance
skill_library = ComprehensiveSkillLibrary()