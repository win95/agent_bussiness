"""
Food & Beverage department-specific staff models
"""
from datetime import datetime, time
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator

from .employee_base import EmployeeBase
from .common import ShiftSchedule, AvailabilityStatus, TaskPriority

class ServiceRoleType(str, Enum):
    WAITER = "waiter"
    BARTENDER = "bartender"
    HOST = "host"
    BUSSER = "busser"
    SERVER = "server"
    SOMMELIER = "sommelier"
    CAPTAIN = "captain"
    CARVER = "carver"

class KitchenRoleType(str, Enum):
    EXECUTIVE_CHEF = "executive_chef"
    SOUS_CHEF = "sous_chef"
    CHEF_DE_PARTIE = "chef_de_partie"
    COMMIS_CHEF = "commis_chef"
    PASTRY_CHEF = "pastry_chef"
    SAUCE_CHEF = "sauce_chef"
    GRILL_CHEF = "grill_chef"
    PANTRY_CHEF = "pantry_chef"
    KITCHEN_HELPER = "kitchen_helper"

class ServiceAreaType(str, Enum):
    MAIN_RESTAURANT = "main_restaurant"
    COFFEE_SHOP = "coffee_shop"
    LOUNGE_BAR = "lounge_bar"
    POOL_BAR = "pool_bar"
    ROOM_SERVICE = "room_service"
    BANQUET_HALL = "banquet_hall"
    TERRACE = "terrace"
    PRIVATE_DINING = "private_dining"

class OrderType(str, Enum):
    DINE_IN = "dine_in"
    TAKEAWAY = "takeaway"
    ROOM_SERVICE = "room_service"
    CATERING = "catering"
    DELIVERY = "delivery"

class MenuItem(BaseModel):
    """Menu item for order tracking"""
    item_id: str
    name: str
    category: str
    price: float = Field(ge=0)
    preparation_time_minutes: int = Field(ge=1, le=180)
    ingredients: List[str] = Field(default_factory=list)
    allergens: List[str] = Field(default_factory=list)
    special_requirements: Optional[str] = None

class Order(BaseModel):
    """Food & Beverage order"""
    order_id: str
    table_number: Optional[str] = None
    room_number: Optional[str] = None
    order_type: OrderType
    items: List[Dict[str, Any]]  # [{"item": MenuItem, "quantity": int, "special_requests": str}]
    total_amount: float = Field(ge=0)
    priority: TaskPriority = TaskPriority.MEDIUM
    status: str = "pending"  # pending, confirmed, preparing, ready, served, cancelled
    order_time: datetime
    estimated_ready_time: Optional[datetime] = None
    actual_ready_time: Optional[datetime] = None
    served_time: Optional[datetime] = None
    server_id: Optional[str] = None
    kitchen_staff_id: Optional[str] = None
    special_requests: Optional[str] = None
    dietary_restrictions: List[str] = Field(default_factory=list)

class ServiceSkills(BaseModel):
    """F&B Service-specific skills"""
    service_roles: List[ServiceRoleType] = []
    wine_knowledge_level: float = Field(ge=1.0, le=5.0, default=3.0)
    menu_knowledge_level: float = Field(ge=1.0, le=5.0, default=3.0)
    upselling_techniques: List[str] = Field(default_factory=list)
    languages_spoken: List[str] = Field(default_factory=list)
    specialty_areas: List[ServiceAreaType] = []
    certifications: List[str] = Field(default_factory=list)  # food_safety, alcohol_serving, wine_certification
    years_experience: int = Field(ge=0, le=50)
    average_cover_count: float = Field(ge=1.0, le=50.0)  # customers served per shift
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0, default=3.0)

class KitchenSkills(BaseModel):
    """Kitchen-specific skills"""
    kitchen_roles: List[KitchenRoleType] = []
    cuisine_specialties: List[str] = Field(default_factory=list)
    cooking_techniques: List[str] = Field(default_factory=list)
    knife_skills_level: float = Field(ge=1.0, le=5.0, default=3.0)
    plating_skills: List[str] = Field(default_factory=list)
    menu_development_experience: bool = False
    cost_control_knowledge: bool = False
    food_safety_certified: bool = True
    kitchen_equipment_expertise: List[str] = Field(default_factory=list)
    years_experience: int = Field(ge=0, le=50)
    dishes_per_hour: float = Field(ge=1.0, le=100.0)
    quality_consistency_score: float = Field(ge=1.0, le=5.0, default=3.0)

class FBAvailability(BaseModel):
    """F&B-specific availability"""
    preferred_shifts: List[str] = Field(default_factory=list)  # breakfast, lunch, dinner, late_night
    preferred_service_areas: List[ServiceAreaType] = []
    max_tables_per_shift: int = Field(default=10, ge=1, le=30)
    can_work_banquets: bool = False
    can_work_room_service: bool = True
    flexible_schedule: bool = False
    holiday_availability: bool = True
    weekend_availability: bool = True

class FBAssignment(BaseModel):
    """Current F&B assignment"""
    current_tables: List[str] = Field(default_factory=list)
    pending_orders: List[Order] = Field(default_factory=list)
    orders_in_progress: List[Order] = Field(default_factory=list)
    completed_orders_today: List[Order] = Field(default_factory=list)
    service_area: Optional[ServiceAreaType] = None
    station_number: Optional[str] = None
    team_members: List[str] = Field(default_factory=list)
    supervisor_id: Optional[str] = None
    
    @property
    def current_workload(self) -> int:
        """Calculate current service workload"""
        active_orders = len(self.pending_orders) + len(self.orders_in_progress)
        table_pressure = len(self.current_tables) * 2
        return active_orders + table_pressure

class FBPerformance(BaseModel):
    """F&B performance metrics"""
    orders_served_today: int = 0
    orders_served_week: int = 0
    orders_served_month: int = 0
    average_service_time: float = Field(ge=5.0, le=60.0)  # minutes per order
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0)
    upselling_success_rate: float = Field(ge=0.0, le=1.0)
    error_rate: float = Field(ge=0.0, le=1.0)  # order mistakes
    revenue_generated_today: float = Field(ge=0)
    tips_received_today: float = Field(ge=0)
    complaint_resolution_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    team_collaboration_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    punctuality_score: float = Field(ge=1.0, le=5.0)

class FBStaff(EmployeeBase):
    """Complete Food & Beverage staff profile"""
    department: str = Field(default="food_beverage")
    job_title: str = Field(..., pattern=r'^(Waiter|Bartender|Host|Server|Sous Chef|Executive Chef|Chef de Partie|Commis Chef|Pastry Chef|Sommelier|F&B Manager|F&B Supervisor)$')
    
    # F&B-specific attributes
    is_service_staff: bool = Field(..., description="True for service staff, False for kitchen staff")
    service_skills: Optional[ServiceSkills] = None
    kitchen_skills: Optional[KitchenSkills] = None
    availability: FBAvailability = Field(default_factory=FBAvailability)
    current_assignment: FBAssignment = Field(default_factory=FBAssignment)
    performance: FBPerformance = Field(default_factory=lambda: FBPerformance(
        orders_served_today=0,
        orders_served_week=0,
        orders_served_month=0,
        average_service_time=20.0,
        customer_satisfaction_score=3.0,
        upselling_success_rate=0.1,
        error_rate=0.05,
        revenue_generated_today=0.0,
        tips_received_today=0.0,
        complaint_resolution_rate=0.9,
        team_collaboration_score=3.0,
        punctuality_score=4.0
    ))
    
    # Additional F&B fields
    food_handler_permit: Optional[str] = None  # permit number
    alcohol_serving_permit: Optional[str] = None
    uniform_size: Optional[str] = Field(None, pattern=r'^(XS|S|M|L|XL|XXL|3XL)$')
    physical_stamina_required: bool = True
    can_stand_long_hours: bool = True
    stress_handling_level: str = Field(default="medium", pattern=r'^(low|medium|high)$')
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    

    

    
    @property
    def efficiency_score(self) -> float:
        """Calculate overall F&B efficiency score (1-10)"""
        base_score = 5.0
        
        # Performance factors
        if self.performance.average_service_time < 15:
            base_score += 1.5
        elif self.performance.average_service_time < 25:
            base_score += 1.0
            
        if self.performance.customer_satisfaction_score >= 4.5:
            base_score += 2.0
        elif self.performance.customer_satisfaction_score >= 4.0:
            base_score += 1.5
            
        if self.performance.error_rate <= 0.02:
            base_score += 1.5
        elif self.performance.error_rate <= 0.05:
            base_score += 1.0
            
        # Skills factors
        if self.is_service_staff and self.service_skills:
            if self.service_skills.years_experience >= 5:
                base_score += 0.5
            if self.service_skills.wine_knowledge_level >= 4.0:
                base_score += 0.5
        elif not self.is_service_staff and self.kitchen_skills:
            if self.kitchen_skills.years_experience >= 5:
                base_score += 0.5
            if self.kitchen_skills.knife_skills_level >= 4.0:
                base_score += 0.5
                
        return min(10.0, max(1.0, base_score))
    
    @property
    def recommended_workload(self) -> int:
        """Calculate recommended orders/tables per shift"""
        if self.is_service_staff:
            base = 15  # tables per shift for service staff
            if self.service_skills:
                if self.service_skills.years_experience >= 10:
                    base += 5
                elif self.service_skills.years_experience >= 5:
                    base += 3
                elif self.service_skills.years_experience < 2:
                    base -= 3
                    
                if self.service_skills.average_cover_count > 20:
                    base += 3
        else:
            base = 50  # dishes per shift for kitchen staff
            if self.kitchen_skills:
                if self.kitchen_skills.years_experience >= 10:
                    base += 20
                elif self.kitchen_skills.years_experience >= 5:
                    base += 10
                elif self.kitchen_skills.years_experience < 2:
                    base -= 15
                    
                if self.kitchen_skills.dishes_per_hour > 15:
                    base += 15
                    
        return max(5, base)
    
    def take_order(self, order: Order) -> bool:
        """Assign a new order to this staff member"""
        if not self.is_service_staff:
            return False
            
        order.server_id = self.employee_id
        order.status = "confirmed"
        self.current_assignment.pending_orders.append(order)
        return True
    
    def start_preparing_order(self, order: Order) -> bool:
        """Start preparing an order (kitchen staff)"""
        if self.is_service_staff:
            return False
            
        order.kitchen_staff_id = self.employee_id
        order.status = "preparing"
        order.actual_ready_time = datetime.utcnow()
        self.current_assignment.orders_in_progress.append(order)
        return True

# Export list for easy importing
__all__ = [
    'FBStaff',
    'ServiceSkills',
    'KitchenSkills',
    'FBAvailability',
    'FBAssignment',
    'FBPerformance',
    'Order',
    'MenuItem',
    'ServiceRoleType',
    'KitchenRoleType',
    'ServiceAreaType',
    'OrderType'
]