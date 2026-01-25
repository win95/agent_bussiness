# app/core/neo4j_schemas_complex.py
"""
Enhanced Neo4j schema extensions for complex task management with hierarchical structure,
multi-staff assignments, and detailed cost tracking.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import uuid

class TaskLevel(str, Enum):
    MAIN = "main"
    SUBTASK = "subtask"
    SUB_SUBTASK = "sub_subtask"

class TaskStatus(str, Enum):
    PENDING = "pending"
    DECOMPOSED = "decomposed"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"
    BLOCKED = "blocked"

class StaffRole(str, Enum):
    SUPERVISOR = "supervisor"
    PRIMARY_WORKER = "primary_worker"
    ASSISTANT = "assistant"
    SPECIALIST = "specialist"
    COORDINATOR = "coordinator"

class DependencyType(str, Enum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    CONDITIONAL = "conditional"
    FINAL_VERIFICATION = "final_verification"

@dataclass
class ComplexStaffTaskNode:
    """Enhanced staff task node with hierarchical support"""
    task_id: str
    task_type: str
    title: str
    description: str
    priority: str
    status: TaskStatus
    parent_task_id: Optional[str]
    is_main_task: bool
    task_level: TaskLevel
    estimated_duration: int  # minutes
    complexity_score: float
    decomposition_status: str
    auto_decomposed: bool
    required_skills: List[str]
    location: str
    department: str
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    completion_notes: Optional[str]
    quality_score: Optional[float]

@dataclass
class StaffRoleAssignment:
    """Multi-staff role assignment with cost tracking"""
    assignment_id: str
    task_id: str
    employee_id: str
    role: StaffRole
    allocation_percentage: float  # % of total task time
    hourly_rate: float
    estimated_cost: float
    billing_rate: float
    assigned_at: datetime
    assignment_method: str

@dataclass
class StaffServicePricing:
    """Staff service pricing model"""
    pricing_id: str
    service_type: str
    base_hourly_rate: float
    department: str
    skill_multipliers: Dict[str, float]
    role_multipliers: Dict[str, float]
    overhead_rate: float
    profit_margin: float
    minimum_charge: float
    billing_increment: int  # minutes
    created_at: datetime
    updated_at: datetime

@dataclass
class TaskCostBreakdown:
    """Detailed cost breakdown for task"""
    cost_id: str
    task_id: str
    staff_costs: List[Dict[str, Any]]
    material_costs: float
    overhead_costs: float
    total_cost: float
    total_billing: float
    profit_margin: float
    breakdown_date: datetime

@dataclass
class TaskDependency:
    """Task dependency relationship"""
    dependency_id: str
    from_task_id: str
    to_task_id: str
    dependency_type: DependencyType
    wait_condition: str
    estimated_delay: int  # minutes
    created_at: datetime

class ComplexNodeFactory:
    """Factory for creating complex task management nodes"""
    
    @staticmethod
    def create_complex_staff_task(task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create enhanced staff task node with hierarchical support"""
        now = datetime.utcnow()
        task_id = task_data.get("task_id", str(uuid.uuid4()))
        
        return {
            "labels": ["StaffTask"],
            "properties": {
                "task_id": task_id,
                "task_type": task_data["task_type"],
                "title": task_data["title"],
                "description": task_data["description"],
                "priority": task_data.get("priority", "medium"),
                "status": TaskStatus.PENDING.value,
                "parent_task_id": task_data.get("parent_task_id"),
                "is_main_task": task_data.get("is_main_task", False),
                "task_level": task_data.get("task_level", TaskLevel.MAIN.value),
                "estimated_duration": task_data.get("estimated_duration", 30),
                "complexity_score": task_data.get("complexity_score", 0.5),
                "decomposition_status": task_data.get("decomposition_status", "pending"),
                "auto_decomposed": task_data.get("auto_decomposed", False),
                "required_skills": task_data.get("required_skills", []),
                "location": task_data.get("location", ""),
                "department": task_data["department"],
                "created_at": now.isoformat(),
                "updated_at": now.isoformat(),
                "started_at": None,
                "completed_at": None,
                "completion_notes": None,
                "quality_score": None
            }
        }
    
    @staticmethod
    def create_staff_role_assignment(assignment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create staff role assignment with cost tracking"""
        now = datetime.utcnow()
        assignment_id = assignment_data.get("assignment_id", str(uuid.uuid4()))
        
        return {
            "labels": ["StaffRoleAssignment"],
            "properties": {
                "assignment_id": assignment_id,
                "task_id": assignment_data["task_id"],
                "employee_id": assignment_data["employee_id"],
                "role": assignment_data["role"],
                "allocation_percentage": assignment_data["allocation_percentage"],
                "hourly_rate": assignment_data["hourly_rate"],
                "estimated_cost": assignment_data["estimated_cost"],
                "billing_rate": assignment_data["billing_rate"],
                "assigned_at": now.isoformat(),
                "assignment_method": assignment_data.get("assignment_method", "ai_optimal")
            }
        }
    
    @staticmethod
    def create_staff_service_pricing(pricing_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create staff service pricing model"""
        now = datetime.utcnow()
        pricing_id = pricing_data.get("pricing_id", str(uuid.uuid4()))
        
        return {
            "labels": ["StaffServicePricing"],
            "properties": {
                "pricing_id": pricing_id,
                "service_type": pricing_data["service_type"],
                "base_hourly_rate": pricing_data["base_hourly_rate"],
                "department": pricing_data["department"],
                "skill_multipliers": pricing_data.get("skill_multipliers", {}),
                "role_multipliers": pricing_data.get("role_multipliers", {}),
                "overhead_rate": pricing_data.get("overhead_rate", 0.25),
                "profit_margin": pricing_data.get("profit_margin", 0.30),
                "minimum_charge": pricing_data.get("minimum_charge", 50.0),
                "billing_increment": pricing_data.get("billing_increment", 15),
                "created_at": now.isoformat(),
                "updated_at": now.isoformat()
            }
        }
    
    @staticmethod
    def create_task_cost_breakdown(cost_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create detailed cost breakdown for task"""
        now = datetime.utcnow()
        cost_id = cost_data.get("cost_id", str(uuid.uuid4()))
        
        return {
            "labels": ["TaskCostBreakdown"],
            "properties": {
                "cost_id": cost_id,
                "task_id": cost_data["task_id"],
                "staff_costs": cost_data.get("staff_costs", []),
                "material_costs": cost_data.get("material_costs", 0.0),
                "overhead_costs": cost_data.get("overhead_costs", 0.0),
                "total_cost": cost_data.get("total_cost", 0.0),
                "total_billing": cost_data.get("total_billing", 0.0),
                "profit_margin": cost_data.get("profit_margin", 0.0),
                "breakdown_date": now.isoformat()
            }
        }
    
    @staticmethod
    def create_task_dependency(dependency_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create task dependency relationship"""
        now = datetime.utcnow()
        dependency_id = dependency_data.get("dependency_id", str(uuid.uuid4()))
        
        return {
            "labels": ["TaskDependency"],
            "properties": {
                "dependency_id": dependency_id,
                "from_task_id": dependency_data["from_task_id"],
                "to_task_id": dependency_data["to_task_id"],
                "dependency_type": dependency_data["dependency_type"],
                "wait_condition": dependency_data.get("wait_condition", "completion"),
                "estimated_delay": dependency_data.get("estimated_delay", 0),
                "created_at": now.isoformat()
            }
        }

class ComplexRelationshipFactory:
    """Factory for creating complex task management relationships"""
    
    @staticmethod
    def create_subtask_relationship(parent_task_id: str, subtask_id: str, method: str = "ai_auto") -> Dict[str, Any]:
        """Create subtask relationship with decomposition tracking"""
        return {
            "type": "SUBTASK_OF",
            "start_node": {"label": "StaffTask", "property": "task_id", "value": subtask_id},
            "end_node": {"label": "StaffTask", "property": "task_id", "value": parent_task_id},
            "properties": {
                "created_at": datetime.utcnow().isoformat(),
                "decomposition_method": method,
                "dependency_type": "sequential"
            }
        }
    
    @staticmethod
    def create_multi_staff_assignment(task_id: str, employee_id: str, assignment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create multi-staff assignment relationship with role and cost tracking"""
        return {
            "type": "ASSIGNED_TO",
            "start_node": {"label": "StaffTask", "property": "task_id", "value": task_id},
            "end_node": {"label": "StaffEmployee", "property": "employee_id", "value": employee_id},
            "properties": {
                "role": assignment_data["role"],
                "allocation_percentage": assignment_data["allocation_percentage"],
                "hourly_rate": assignment_data["hourly_rate"],
                "estimated_cost": assignment_data["estimated_cost"],
                "billing_rate": assignment_data["billing_rate"],
                "assigned_at": datetime.utcnow().isoformat(),
                "assignment_method": assignment_data.get("assignment_method", "ai_optimal")
            }
        }
    
    @staticmethod
    def create_task_dependency(from_task_id: str, to_task_id: str, dependency_type: str) -> Dict[str, Any]:
        """Create task dependency relationship"""
        return {
            "type": "DEPENDS_ON",
            "start_node": {"label": "StaffTask", "property": "task_id", "value": from_task_id},
            "end_node": {"label": "StaffTask", "property": "task_id", "value": to_task_id},
            "properties": {
                "dependency_type": dependency_type,
                "wait_condition": "completion",
                "estimated_delay": 0,
                "created_at": datetime.utcnow().isoformat()
            }
        }

# Schema initialization queries for complex tasks
COMPLEX_SCHEMA_QUERIES = [
    # Enhanced StaffTask constraints and indexes
    """
    CREATE CONSTRAINT complex_task_id_unique IF NOT EXISTS FOR (t:StaffTask) 
    REQUIRE t.task_id IS UNIQUE
    """,
    """
    CREATE INDEX complex_task_parent IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.parent_task_id)
    """,
    """
    CREATE INDEX complex_task_level IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.task_level)
    """,
    """
    CREATE INDEX complex_task_status IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.status)
    """,
    """
    CREATE INDEX complex_task_decomposition IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.decomposition_status)
    """,
    
    # StaffRoleAssignment constraints and indexes
    """
    CREATE CONSTRAINT role_assignment_id_unique IF NOT EXISTS FOR (r:StaffRoleAssignment) 
    REQUIRE r.assignment_id IS UNIQUE
    """,
    """
    CREATE INDEX role_assignment_task IF NOT EXISTS FOR (r:StaffRoleAssignment) 
    ON (r.task_id)
    """,
    """
    CREATE INDEX role_assignment_employee IF NOT EXISTS FOR (r:StaffRoleAssignment) 
    ON (r.employee_id)
    """,
    
    # StaffServicePricing constraints and indexes
    """
    CREATE CONSTRAINT service_pricing_id_unique IF NOT EXISTS FOR (p:StaffServicePricing) 
    REQUIRE p.pricing_id IS UNIQUE
    """,
    """
    CREATE INDEX service_pricing_type IF NOT EXISTS FOR (p:StaffServicePricing) 
    ON (p.service_type)
    """,
    
    # TaskCostBreakdown constraints and indexes
    """
    CREATE CONSTRAINT cost_breakdown_id_unique IF NOT EXISTS FOR (c:TaskCostBreakdown) 
    REQUIRE c.cost_id IS UNIQUE
    """,
    """
    CREATE INDEX cost_breakdown_task IF NOT EXISTS FOR (c:TaskCostBreakdown) 
    ON (c.task_id)
    """,
    
    # TaskDependency constraints and indexes
    """
    CREATE CONSTRAINT task_dependency_id_unique IF NOT EXISTS FOR (d:TaskDependency) 
    REQUIRE d.dependency_id IS UNIQUE
    """,
    """
    CREATE INDEX task_dependency_from IF NOT EXISTS FOR (d:TaskDependency) 
    ON (d.from_task_id)
    """,
    """
    CREATE INDEX task_dependency_to IF NOT EXISTS FOR (d:TaskDependency) 
    ON (d.to_task_id)
    """
]

async def initialize_complex_schema(neo4j_session):
    """Initialize complex task schema in Neo4j"""
    for query in COMPLEX_SCHEMA_QUERIES:
        try:
            await neo4j_session.run(query)
            print(f"✅ Complex schema query executed: {query[:50]}...")
        except Exception as e:
            print(f"❌ Complex schema query failed: {e}")

if __name__ == "__main__":
    print("Neo4j Complex Task Schema Extension Module")
    print("Provides enhanced node factories for hierarchical task management")