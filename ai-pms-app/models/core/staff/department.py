"""
Department model for organizational hierarchy
Consolidated from multiple locations:
- models/staff/department.py
- domain/models/staff/department.py
- app/domain/models/staff/department.py
"""
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator

class DepartmentType(str, Enum):
    """Department types in the hotel"""
    HOUSEKEEPING = "housekeeping"
    FOOD_BEVERAGE = "food_beverage"
    FRONT_OFFICE = "front_office"
    MAINTENANCE = "maintenance"
    SECURITY = "security"
    MANAGEMENT = "management"
    HR = "hr"
    FINANCE = "finance"
    MARKETING = "marketing"
    IT = "it"

class DepartmentStatus(str, Enum):
    """Department operational status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SEASONAL = "seasonal"
    UNDER_STAFFING = "under_staffing"
    OVER_STAFFED = "over_staffed"
    RESTRUCTURING = "restructuring"

class DepartmentHead(BaseModel):
    """Department head information"""
    employee_id: str
    name: str
    title: str
    email: str
    phone: str
    start_date: date
    acting_until: Optional[date] = None  # For temporary heads
    
    @property
    def is_acting(self) -> bool:
        """Check if this is an acting department head"""
        return self.acting_until is not None

class Department(BaseModel):
    """Department model with hierarchical structure"""
    department_id: str = Field(..., description="Unique department identifier")
    name: str = Field(..., min_length=1, max_length=100)
    department_type: DepartmentType
    parent_department_id: Optional[str] = None
    status: DepartmentStatus = DepartmentStatus.ACTIVE
    
    # Leadership
    department_head: Optional[DepartmentHead] = None
    assistant_heads: List[DepartmentHead] = Field(default_factory=list)
    
    # Organizational details
    description: Optional[str] = None
    location: Optional[str] = None  # Physical location in hotel
    extension: Optional[str] = None  # Phone extension
    email_alias: Optional[str] = None
    
    # Staffing
    budgeted_positions: int = Field(ge=0)
    filled_positions: int = Field(ge=0)
    vacant_positions: int = Field(ge=0)
    
    # Operating details
    operating_hours: Dict[str, str] = Field(default_factory=dict)  # {"monday": "06:00-22:00", ...}
    peak_hours: List[str] = Field(default_factory=list)  # ["14:00-16:00", "18:00-20:00"]
    
    # Metrics
    efficiency_score: float = Field(ge=1.0, le=10.0, default=5.0)
    employee_satisfaction_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    customer_satisfaction_score: Optional[float] = Field(None, ge=1.0, le=5.0)
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    last_updated_by: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }
        use_enum_values = True
    
    @validator('filled_positions')
    def validate_filled_positions(cls, v, values):
        """Ensure filled positions don't exceed budgeted"""
        budgeted = values.get('budgeted_positions', 0)
        if v > budgeted:
            raise ValueError(f'Filled positions ({v}) cannot exceed budgeted positions ({budgeted})')
        return v
    
    @validator('vacant_positions')
    def calculate_vacant_positions(cls, v, values):
        """Calculate vacant positions based on filled and budgeted"""
        filled = values.get('filled_positions', 0)
        budgeted = values.get('budgeted_positions', 0)
        calculated_vacant = budgeted - filled
        if v != calculated_vacant:
            raise ValueError(f'Vacant positions must be {calculated_vacant} (budgeted {budgeted} - filled {filled})')
        return v
    
    @property
    def staffing_level(self) -> float:
        """Calculate staffing level as percentage"""
        if self.budgeted_positions == 0:
            return 0.0
        return (self.filled_positions / self.budgeted_positions) * 100
    
    @property
    def is_understaffed(self) -> bool:
        """Check if department is understaffed"""
        return self.staffing_level < 80
    
    @property
    def is_overstaffed(self) -> bool:
        """Check if department is overstaffed"""
        return self.staffing_level > 110
    
    @property
    def display_name(self) -> str:
        """Get display name with status"""
        status_emoji = {
            DepartmentStatus.ACTIVE: "🟢",
            DepartmentStatus.INACTIVE: "🔴",
            DepartmentStatus.SEASONAL: "🟡",
            DepartmentStatus.UNDER_STAFFING: "🟠",
            DepartmentStatus.OVER_STAFFED: "🔵",
            DepartmentStatus.RESTRUCTURING: "🟣"
        }
        return f"{status_emoji.get(self.status, '⚪')} {self.name}"
    
    def add_assistant_head(self, head: DepartmentHead):
        """Add an assistant department head"""
        self.assistant_heads.append(head)
        self.updated_at = datetime.utcnow()
    
    def remove_assistant_head(self, employee_id: str):
        """Remove an assistant department head"""
        self.assistant_heads = [h for h in self.assistant_heads if h.employee_id != employee_id]
        self.updated_at = datetime.utcnow()
    
    def set_department_head(self, head: DepartmentHead):
        """Set the department head"""
        self.department_head = head
        self.updated_at = datetime.utcnow()
    
    def update_staffing(self, filled: int, budgeted: Optional[int] = None):
        """Update staffing numbers"""
        if budgeted is not None:
            self.budgeted_positions = budgeted
        self.filled_positions = filled
        self.vacant_positions = self.budgeted_positions - filled
        self.updated_at = datetime.utcnow()
        
        # Update status based on staffing level
        if self.is_understaffed:
            self.status = DepartmentStatus.UNDER_STAFFING
        elif self.is_overstaffed:
            self.status = DepartmentStatus.OVER_STAFFED
        elif self.status in [DepartmentStatus.UNDER_STAFFING, DepartmentStatus.OVER_STAFFED]:
            self.status = DepartmentStatus.ACTIVE
    
    def update_metrics(self, efficiency: Optional[float] = None, 
                      employee_satisfaction: Optional[float] = None,
                      customer_satisfaction: Optional[float] = None):
        """Update department metrics"""
        if efficiency is not None:
            self.efficiency_score = efficiency
        if employee_satisfaction is not None:
            self.employee_satisfaction_score = employee_satisfaction
        if customer_satisfaction is not None:
            self.customer_satisfaction_score = customer_satisfaction
        self.updated_at = datetime.utcnow()

# Factory function
def create_department(**kwargs) -> Department:
    """Factory function to create a department with default values"""
    defaults = {
        "status": DepartmentStatus.ACTIVE,
        "efficiency_score": 5.0,
        "budgeted_positions": 10,
        "filled_positions": 0
    }
    defaults.update(kwargs)
    
    # Calculate vacant positions
    if "vacant_positions" not in kwargs:
        defaults["vacant_positions"] = defaults["budgeted_positions"] - defaults["filled_positions"]
    
    return Department(**defaults)

# Export list for easy importing
__all__ = [
    'Department',
    'DepartmentType',
    'DepartmentStatus',
    'DepartmentHead',
    'create_department'
]