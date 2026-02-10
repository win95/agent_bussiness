"""
Food & Beverage department-specific staff models
Consolidated from multiple locations
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field
from .common import TaskPriority


class ServiceRoleType(str, Enum):
    """F&B Service role types"""

    WAITER = "waiter"
    BARTENDER = "bartender"
    HOST = "host"
    SERVER = "server"


class KitchenRoleType(str, Enum):
    """Kitchen role types"""

    EXECUTIVE_CHEF = "executive_chef"
    SOUS_CHEF = "sous_chef"
    CHEF_DE_PARTIE = "chef_de_partie"


class OrderType(str, Enum):
    """Order types"""

    DINE_IN = "dine_in"
    TAKEAWAY = "takeaway"
    ROOM_SERVICE = "room_service"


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
    items: List[Dict[str, Any]]
    total_amount: float = Field(ge=0)
    priority: TaskPriority = TaskPriority.MEDIUM
    status: str = "pending"
    order_time: datetime
    server_id: Optional[str] = None
    kitchen_staff_id: Optional[str] = None
    special_requests: Optional[str] = None


class ServiceSkills(BaseModel):
    """F&B Service-specific skills"""

    service_roles: List[ServiceRoleType] = []
    wine_knowledge_level: float = Field(ge=1.0, le=5.0, default=3.0)
    menu_knowledge_level: float = Field(ge=1.0, le=5.0, default=3.0)
    upselling_techniques: List[str] = Field(default_factory=list)
    languages_spoken: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    years_experience: int = Field(ge=0, le=50)
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0, default=3.0)


class KitchenSkills(BaseModel):
    """Kitchen-specific skills"""

    kitchen_roles: List[KitchenRoleType] = []
    cuisine_specialties: List[str] = Field(default_factory=list)
    cooking_techniques: List[str] = Field(default_factory=list)
    knife_skills_level: float = Field(ge=1.0, le=5.0, default=3.0)
    plating_skills: List[str] = Field(default_factory=list)
    menu_development_experience: bool = False


class FBAvailability(BaseModel):
    """F&B staff availability"""

    preferred_shifts: List[str] = Field(default_factory=list)
    can_work_weekends: bool = True
    can_work_holidays: bool = False
    max_hours_per_week: int = Field(ge=0, le=60)
    special_dietary_knowledge: List[str] = Field(default_factory=list)


class FBAssignment(BaseModel):
    """Current F&B assignment"""

    current_orders: List[Order] = Field(default_factory=list)
    table_assignment: Optional[str] = None
    service_area: Optional[str] = None
    current_workload: float = Field(default=0, ge=0)
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)
    tips_received_today: float = Field(default=0, ge=0)
    customer_satisfaction_average: Optional[float] = Field(None, ge=1.0, le=5.0)


class FBPerformance(BaseModel):
    """F&B performance metrics"""

    orders_served_per_shift: float = Field(ge=0)
    order_accuracy_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    customer_satisfaction_score: float = Field(ge=1.0, le=5.0, default=3.0)
    upselling_success_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    team_collaboration_score: Optional[float] = Field(None, ge=1.0, le=5.0)


class FBStaff(BaseModel):
    """Complete F&B staff profile"""

    employee_id: str
    service_skills: Optional[ServiceSkills] = None
    kitchen_skills: Optional[KitchenSkills] = None
    availability: Optional[FBAvailability] = None
    current_assignment: Optional[FBAssignment] = None
    performance: Optional[Dict[str, Any]] = None
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)


# Import for TaskPriority
from .common import TaskPriority

# Export list for easy importing
__all__ = [
    "ServiceRoleType",
    "KitchenRoleType",
    "OrderType",
    "MenuItem",
    "Order",
    "ServiceSkills",
    "KitchenSkills",
    "FBAvailability",
    "FBAssignment",
    "FBPerformance",
    "FBStaff",
]
