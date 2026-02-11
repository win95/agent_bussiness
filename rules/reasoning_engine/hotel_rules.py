"""
Hotel-Specific Reasoning Rules for Hospitality Operations
Domain-specific rules optimized for hotel virtualization and management
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import time
from datetime import datetime, timedelta
import uuid

from .reasoner_interface import ReasoningInterface, ReasoningStrategy, Fact, Rule, Goal, InferenceResult

logger = logging.getLogger(__name__)

class HotelDomain(Enum):
    """Hotel operation domains"""
    GUEST_MANAGEMENT = "guest_management"
    ROOM_MANAGEMENT = "room_management"
    STAFF_COORDINATION = "staff_coordination"
    SERVICE_DELIVERY = "service_delivery"
    EMERGENCY_RESPONSE = "emergency_response"
    REVENUE_OPTIMIZATION = "revenue_optimization"
    MAINTENANCE = "maintenance"
    SECURITY = "security"

class ServicePriority(Enum):
    """Service priority levels"""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4

class GuestLoyaltyTier(Enum):
    """Guest loyalty tiers"""
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"

class RoomStatus(Enum):
    """Room status"""
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    MAINTENANCE = "maintenance"
    CLEANING = "cleaning"
    OUT_OF_SERVICE = "out_of_service"

class StaffRole(Enum):
    """Staff roles in hotel"""
    FRONT_DESK = "front_desk"
    CONCIERGE = "concierge"
    HOUSEKEEPING = "housekeeping"
    MAINTENANCE = "maintenance"
    SECURITY = "security"
    MANAGEMENT = "management"

@dataclass
class HotelGuestService:
    """Hotel guest service request"""
    id: str
    guest_id: str
    service_type: str
    priority: ServicePriority
    requested_time: datetime
    deadline: Optional[datetime] = None
    assigned_staff: Optional[str] = None
    status: str = "pending"
    complexity_score: float = 1.0
    resource_requirements: List[str] = field(default_factory=list)

@dataclass
class StaffCapability:
    """Staff capability definition"""
    skill_type: str
    proficiency_level: float
    certifications: List[str] = field(default_factory=list)
    experience_years: int = 0
    last_used: Optional[datetime] = None

@dataclass
class ServiceLevelAgreement:
    """Service level agreement metrics"""
    response_time_target: timedelta
    resolution_rate_target: float
    satisfaction_target: float
    resource_allocation_optimization: bool = True

class HotelReasoningRules:
    """Hotel-specific reasoning rules for hospitality operations"""
    
    def __init__(self, reasoning_engine: ReasoningInterface):
        self.reasoning_engine = reasoning_engine
        self.sla_templates = self._initialize_sla_templates()
        self.staff_capabilities = {}
        self.service_patterns = {}
        
    def _initialize_sla_templates(self) -> Dict[str, ServiceLevelAgreement]:
        """Initialize SLA templates for different service types"""
        return {
            "urgent_guest_request": ServiceLevelAgreement(
                response_time_target=timedelta(minutes=5),
                resolution_rate_target=0.95,
                satisfaction_target=0.9
            ),
            "standard_guest_request": ServiceLevelAgreement(
                response_time_target=timedelta(minutes=15),
                resolution_rate_target=0.85,
                satisfaction_target=0.8
            ),
            "room_maintenance": ServiceLevelAgreement(
                response_time_target=timedelta(hours=1),
                resolution_rate_target=0.9,
                satisfaction_target=0.85
            ),
            "emergency_response": ServiceLevelAgreement(
                response_time_target=timedelta(minutes=2),
                resolution_rate_target=0.98,
                satisfaction_target=0.95
            )
        }
    
    async def register_staff_capability(self, staff_id: str, capability: StaffCapability):
        """Register staff capability for reasoning"""
        self.staff_capabilities[staff_id] = capability
        logger.debug(f"Registered capability for staff {staff_id}: {capability.skill_type} (level: {capability.proficiency_level})")
    
    async def optimize_guest_service_allocation(self, service_request: HotelGuestService) -> Optional[str]:
        """Reason about optimal staff allocation for guest service"""
        # Create reasoning goal
        goal = Goal(
            id=str(uuid.uuid4()),
            description="Optimize staff allocation for guest service",
            target_predicate="optimal_staff_assigned",
            target_conditions={
                "service_type": service_request.service_type,
                "priority_level": service_request.priority.value,
                "guest_satisfaction_maximized": True,
                "response_time_minimized": True
            }
        )
        
        # Create relevant facts about service request
        facts = [
            Fact(
                id=f"service_request_{service_request.id}",
                predicate="has_service_type",
                subject=f"guest_service_{service_request.id}",
                object=service_request.service_type
            ),
            Fact(
                id=f"service_priority_{service_request.id}",
                predicate="has_priority",
                subject=f"guest_service_{service_request.id}",
                object=service_request.priority.value
            ),
            Fact(
                id=f"service_complexity_{service_request.id}",
                predicate="has_complexity_score",
                subject=f"guest_service_{service_request.id}",
                object=service_request.complexity_score
            ),
            Fact(
                id="current_time",
                predicate="is_timestamp",
                subject="system",
                object=datetime.now().isoformat()
            )
        ]
        
        # Add staff capability facts
        for staff_id, capability in self.staff_capabilities.items():
            facts.append(Fact(
                id=f"staff_skill_{staff_id}",
                predicate="has_capability",
                subject=f"staff_{staff_id}",
                object={
                    "skill_type": capability.skill_type,
                    "proficiency": capability.proficiency_level,
                    "experience": capability.experience_years
                }
            ))
        
        # Add SLA facts
        sla = self.sla_templates.get("standard_guest_request", self.sla_templates["urgent_guest_request"])
        facts.append(Fact(
                id="service_sla",
                predicate="has_response_time_target",
                subject=f"guest_service_{service_request.id}",
                object=sla.response_time_target.total_seconds()
            ))
        
        # Perform inference
        result = await self.reasoning_engine.infer(goal=goal, facts=facts)
        
        if result.success and result.conclusions:
            # Find staff assignment with highest confidence
            staff_assignments = [c for c in result.conclusions if c.predicate == "optimal_staff_assigned"]
            if staff_assignments:
                # Choose assignment with highest confidence
                best_assignment = max(staff_assignments, key=lambda f: f.confidence)
                return best_assignment.object
        
        return None
    
    async def optimize_room_allocation(self, guest_profile: Dict[str, Any], 
                                  available_rooms: List[Dict[str, Any]]) -> Optional[str]:
        """Reason about optimal room allocation for guest"""
        goal = Goal(
            id=str(uuid.uuid4()),
            description="Optimize room allocation for guest",
            target_predicate="optimal_room_assigned",
            target_conditions={
                "guest_satisfaction_maximized": True,
                "revenue_optimized": True,
                "operational_efficiency": True
            }
        )
        
        facts = [
            Fact(
                id="guest_preferences",
                predicate="has_preferences",
                subject="guest",
                object=guest_profile
            ),
            Fact(
                id="available_rooms",
                predicate="has_room_count",
                subject="hotel",
                object=len(available_rooms)
            )
        ]
        
        # Add room facts
        for room in available_rooms:
            facts.append(Fact(
                id=f"room_{room['id']}",
                predicate="has_room_features",
                subject=f"room_{room['id']}",
                object=room
            ))
        
        result = await self.reasoning_engine.infer(goal=goal, facts=facts)
        
        if result.success and result.conclusions:
            room_assignments = [c for c in result.conclusions if c.predicate == "optimal_room_assigned"]
            if room_assignments:
                best_assignment = max(room_assignments, key=lambda f: f.confidence)
                return best_assignment.object
        
        return None
    
    async def predict_demand_patterns(self, historical_data: List[Dict[str, Any]], 
                                  time_period: int) -> Dict[str, Any]:
        """Reason about demand patterns for resource planning"""
        goal = Goal(
            id=str(uuid.uuid4()),
            description=f"Predict demand patterns for next {time_period} days",
            target_predicate="demand_pattern_identified",
            target_conditions={
                "forecast_period_days": time_period,
                "accuracy_maximized": True,
                "seasonal_considerations_included": True
            }
        )
        
        facts = []
        
        # Add historical pattern facts
        for i, data_point in enumerate(historical_data[-30:]):  # Last 30 days
            facts.append(Fact(
                id=f"historical_day_{i}",
                predicate="had_occupancy_rate",
                subject=f"day_{i}",
                object=data_point.get("occupancy_rate", 0.0)
            ))
            facts.append(Fact(
                id=f"historical_revenue_{i}",
                predicate="had_revenue",
                subject=f"day_{i}",
                object=data_point.get("revenue", 0.0)
            ))
        
        # Add seasonal pattern facts
        current_date = datetime.now()
        season = self._get_season(current_date)
        facts.append(Fact(
                id="current_season",
                predicate="is_season",
                subject="hotel",
                object=season
            ))
        
        result = await self.reasoning_engine.infer(goal=goal, facts=facts)
        
        if result.success:
            # Extract demand predictions
            predictions = {}
            for conclusion in result.conclusions:
                if conclusion.predicate in ["predicted_occupancy", "predicted_revenue", "predicted_staffing_needs"]:
                    predictions[conclusion.predicate] = conclusion.object
            
            return predictions
        
        return {"error": "Unable to predict demand patterns"}
    
    async def resolve_staff_conflicts(self, conflicts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Reason about staff scheduling conflicts"""
        goal = Goal(
            id=str(uuid.uuid4()),
            description="Resolve staff scheduling conflicts",
            target_predicate="conflicts_resolved",
            target_conditions={
                "all_constraints_satisfied": True,
                "staff_fairness_maintained": True,
                "operational_continuity_ensured": True
            }
        )
        
        facts = []
        
        # Add conflict facts
        for i, conflict in enumerate(conflicts):
            facts.append(Fact(
                id=f"conflict_{i}",
                predicate="has_scheduling_conflict",
                subject=f"staff_{conflict['staff_id']}",
                object={
                    "conflict_type": conflict.get("type"),
                    "conflicting_shift": conflict.get("conflicting_shift"),
                    "priority": conflict.get("priority", 1)
                }
            ))
        
        # Add staff availability facts
        for staff_id, capability in self.staff_capabilities.items():
            facts.append(Fact(
                id=f"staff_availability_{staff_id}",
                predicate="has_availability",
                subject=f"staff_{staff_id}",
                object={
                    "available_shifts": self._get_available_shifts(capability),
                    "max_hours_per_week": capability.experience_years * 0.5  # Simplified calculation
                }
            ))
        
        result = await self.reasoning_engine.infer(goal=goal, facts=facts)
        
        if result.success:
            resolutions = []
            for conclusion in result.conclusions:
                if conclusion.predicate == "conflict_resolution":
                    resolutions.append(conclusion.object)
            
            return resolutions
        
        return conflicts  # Return original conflicts if resolution fails
    
    async def optimize_maintenance_scheduling(self, maintenance_requests: List[Dict[str, Any]],
                                        operational_constraints: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Reason about optimal maintenance scheduling"""
        goal = Goal(
            id=str(uuid.uuid4()),
            description="Optimize maintenance scheduling",
            target_predicate="maintenance_optimized",
            target_conditions={
                "minimize_guest_disruption": True,
                "resource_utilization_optimized": True,
                "compliance_maintained": True
            }
        )
        
        facts = []
        
        # Add maintenance request facts
        for i, request in enumerate(maintenance_requests):
            facts.append(Fact(
                id=f"maintenance_{i}",
                predicate="requires_maintenance",
                subject=f"area_{request.get('area', 'unknown')}",
                object={
                    "priority": request.get("priority", 3),
                    "estimated_duration": request.get("estimated_duration", 2),
                    "required_skills": request.get("required_skills", []),
                    "impact_level": request.get("impact_level", 1)
                }
            ))
        
        # Add operational constraint facts
        for constraint, value in operational_constraints.items():
            facts.append(Fact(
                id=f"constraint_{constraint}",
                predicate="has_constraint",
                subject="hotel",
                object={constraint: value}
            ))
        
        result = await self.reasoning_engine.infer(goal=goal, facts=facts)
        
        if result.success:
            optimized_schedule = []
            for conclusion in result.conclusions:
                if conclusion.predicate in ["maintenance_scheduled", "staff_allocated", "time_window_allocated"]:
                    optimized_schedule.append(conclusion.object)
            
            return optimized_schedule
        
        return maintenance_requests  # Return original requests if optimization fails
    
    def _get_season(self, date: datetime) -> str:
        """Determine season based on date"""
        month = date.month
        if month in [12, 1, 2]:
            return "winter"
        elif month in [3, 4, 5]:
            return "spring"
        elif month in [6, 7, 8]:
            return "summer"
        else:
            return "fall"
    
    def _get_available_shifts(self, capability: StaffCapability) -> List[str]:
        """Get available shifts based on staff capability"""
        base_shifts = ["morning", "afternoon", "evening", "night"]
        
        # Filter based on experience level
        if capability.proficiency_level >= 0.8:
            return base_shifts
        elif capability.proficiency_level >= 0.6:
            return base_shifts[:-1]  # No night shifts
        else:
            return base_shifts[:-2]  # Only day shifts
    
    async def create_service_rules(self) -> List[Rule]:
        """Create hotel-specific service rules"""
        rules = []
        
        # Rule 1: VIP guest priority
        rules.append(Rule(
            id="vip_guest_priority",
            name="VIP Guest Priority Service",
            conditions=[
                {
                    "predicate": "is_vip_guest",
                    "subject": "guest",
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": "has_service_request",
                    "subject": "guest", 
                    "object": {"operator": "pattern", "value": "*"}
                }
            ],
            conclusions=[
                {
                    "predicate": "assign_high_priority",
                    "subject": "service_request",
                    "object": {"operator": "equals", "value": True},
                    "confidence": 0.95
                }
            ],
            priority=1,
            confidence=0.9
        ))
        
        # Rule 2: Staff skill matching
        rules.append(Rule(
            id="staff_skill_matching",
            name="Staff Skill Matching",
            conditions=[
                {
                    "predicate": "requires_skill",
                    "subject": "service_request",
                    "object": {"operator": "exists", "value": ""}
                },
                {
                    "predicate": "has_capability",
                    "subject": "staff",
                    "object": {"operator": "equals", "value": "{skill_type}"}
                },
                {
                    "predicate": "has_proficiency",
                    "subject": "staff",
                    "object": {"operator": "greater_than", "value": 0.7}
                }
            ],
            conclusions=[
                {
                    "predicate": "capable_staff_assigned",
                    "subject": "service_request",
                    "object": {"operator": "equals", "value": True},
                    "confidence": 0.85
                }
            ],
            priority=2,
            confidence=0.8
        ))
        
        # Rule 3: Room upgrade opportunities
        rules.append(Rule(
            id="room_upgrade_opportunity",
            name="Room Upgrade Opportunity",
            conditions=[
                {
                    "predicate": "is_loyalty_tier",
                    "subject": "guest",
                    "object": {"operator": "in_range", "min": "gold", "max": "platinum"}
                },
                {
                    "predicate": "has_standard_room",
                    "subject": "guest_booking",
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": "has_upgrade_rooms_available",
                    "subject": "hotel",
                    "object": {"operator": "greater_than", "value": 0}
                }
            ],
            conclusions=[
                {
                    "predicate": "offer_room_upgrade",
                    "subject": "guest",
                    "object": {"operator": "equals", "value": True},
                    "confidence": 0.75
                }
            ],
            priority=3,
            confidence=0.7
        ))
        
        # Rule 4: Emergency response prioritization
        rules.append(Rule(
            id="emergency_response_priority",
            name="Emergency Response Prioritization",
            conditions=[
                {
                    "predicate": "is_emergency_type",
                    "subject": "service_request",
                    "object": {"operator": "in_list", "value": ["fire", "medical", "security"]}
                },
                {
                    "predicate": "has_emergency_training",
                    "subject": "staff",
                    "object": {"operator": "equals", "value": True}
                }
            ],
            conclusions=[
                {
                    "predicate": "emergency_priority_assignment",
                    "subject": "service_request",
                    "object": {"operator": "equals", "value": True},
                    "confidence": 0.9
                }
            ],
            priority=1,
            confidence=0.95
        ))
        
        # Rule 5: Load balancing for staff
        rules.append(Rule(
            id="staff_load_balancing",
            name="Staff Load Balancing",
            conditions=[
                {
                    "predicate": "has_current_assignments",
                    "subject": "staff",
                    "object": {"operator": "greater_than", "value": 3}
                },
                {
                    "predicate": "has_available_capacity",
                    "subject": "staff",
                    "object": {"operator": "equals", "value": True}
                },
                {
                    "predicate": "is_underutilized",
                    "subject": "staff",
                    "object": {"operator": "equals", "value": True}
                }
            ],
            conclusions=[
                {
                    "predicate": "assign_additional_tasks",
                    "subject": "underutilized_staff",
                    "object": {"operator": "equals", "value": True},
                    "confidence": 0.7
                }
            ],
            priority=4,
            confidence=0.6
        ))
        
        logger.info(f"Created {len(rules)} hotel-specific reasoning rules")
        return rules
    
    async def initialize_rules(self) -> bool:
        """Initialize all hotel-specific rules in the reasoning engine"""
        try:
            rules = await self.create_service_rules()
            
            for rule in rules:
                success = await self.reasoning_engine.add_rule(rule)
                if not success:
                    logger.error(f"Failed to add rule {rule.id}")
                    return False
            
            logger.info("Hotel reasoning rules initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize hotel reasoning rules: {e}")
            return False