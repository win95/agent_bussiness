# app/core/neo4j_schemas_staff.py
"""
Neo4j schema extensions for staff task management system.
Extends existing agent management with staff and task nodes.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import uuid

class StaffTaskStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"

class StaffTaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class StaffAvailabilityStatus(str, Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    OFF_DUTY = "off_duty"
    ON_BREAK = "on_break"
    UNAVAILABLE = "unavailable"

class StaffDepartment(str, Enum):
    HOUSEKEEPING = "housekeeping"
    FRONT_OFFICE = "front_office"
    FOOD_BEVERAGE = "food_beverage"
    MAINTENANCE = "maintenance"
    MANAGEMENT = "management"
    SECURITY = "security"
    SPA_WELLNESS = "spa_wellness"
    # Apartment-specific departments
    PROPERTY_MANAGEMENT = "property_management"
    RESIDENTIAL_SERVICES = "residential_services"
    LEASING = "leasing"

@dataclass
class StaffEmployeeNode:
    """Neo4j node representation for staff employee"""
    employee_id: str
    name: str
    email: str
    phone: str
    department: StaffDepartment
    role: str
    availability_status: StaffAvailabilityStatus
    current_workload: int
    efficiency_score: float
    performance_rating: str
    skills: List[str]
    certifications: List[str]
    languages: List[str]
    hire_date: datetime
    created_at: datetime
    updated_at: datetime

@dataclass
class StaffTaskNode:
    """Neo4j node representation for staff task"""
    task_id: str
    task_type: str
    title: str
    description: str
    priority: StaffTaskPriority
    status: StaffTaskStatus
    estimated_duration: int  # minutes
    required_skills: List[str]
    location: str
    department: StaffDepartment
    assigned_to: Optional[str]  # employee_id
    created_by: str  # agent_id or user_id
    created_at: datetime
    due_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    completion_notes: Optional[str]
    quality_score: Optional[float]

@dataclass
class WorkShiftNode:
    """Neo4j node representation for work shift"""
    shift_id: str
    employee_id: str
    department: StaffDepartment
    date: datetime
    start_time: str
    end_time: str
    required_staff: int
    assigned_staff: List[str]
    shift_supervisor: str
    status: str  # scheduled, in_progress, completed
    created_at: datetime

@dataclass
class StaffScheduleNode:
    """Neo4j node for staff schedules"""
    schedule_id: str
    employee_id: str
    date: datetime
    shift_start: datetime
    shift_end: datetime
    break_times: List[str]  # List of break time ranges
    total_break_duration: float  # Total break time in hours
    work_hours: float  # Actual work hours (excluding breaks)
    weekly_hours_worked: float
    compliance_status: str

class StaffNodeFactory:
    """Factory for creating staff-related Neo4j nodes"""
    
    @staticmethod
    def create_staff_employee(employee_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create staff employee node properties"""
        now = datetime.utcnow()
        return {
            "labels": ["StaffEmployee"],
            "properties": {
                "employee_id": employee_data["employee_id"],
                "name": employee_data["name"],
                "email": employee_data["email"],
                "phone": employee_data["phone"],
                "department": employee_data["department"],
                "role": employee_data["role"],
                "availability_status": employee_data.get("availability_status", "available"),
                "current_workload": employee_data.get("current_workload", 0),
                "efficiency_score": employee_data.get("efficiency_score", 80.0),
                "performance_rating": employee_data.get("performance_rating", "good"),
                "skills": employee_data.get("skills", []),
                "certifications": employee_data.get("certifications", []),
                "languages": employee_data.get("languages", []),
                "hire_date": employee_data.get("hire_date", now.isoformat()),
                "created_at": now.isoformat(),
                "updated_at": now.isoformat()
            }
        }
    
    @staticmethod
    def create_staff_task(task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create staff task node properties"""
        now = datetime.utcnow()
        task_id = task_data.get("task_id", str(uuid.uuid4()))
        
        return {
            "labels": ["StaffTask"],
            "properties": {
                "task_id": task_id,
                "task_type": task_data["task_type"],
                "title": task_data["title"],
                "description": task_data["description"],
                "priority": task_data["priority"],
                "status": StaffTaskStatus.PENDING.value,
                "estimated_duration": task_data.get("estimated_duration", 30),
                "required_skills": task_data.get("required_skills", []),
                "location": task_data.get("location", ""),
                "department": task_data["department"],
                "assigned_to": None,
                "created_by": task_data["created_by"],
                "created_at": now.isoformat(),
                "due_at": task_data.get("due_at"),
                "started_at": None,
                "completed_at": None,
                "completion_notes": None,
                "quality_score": None
            }
        }
    
    @staticmethod
    def create_work_shift(shift_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create work shift node properties"""
        now = datetime.utcnow()
        shift_id = shift_data.get("shift_id", str(uuid.uuid4()))
        
        return {
            "labels": ["WorkShift"],
            "properties": {
                "shift_id": shift_id,
                "employee_id": shift_data["employee_id"],
                "department": shift_data["department"],
                "date": shift_data["date"],
                "start_time": shift_data["start_time"],
                "end_time": shift_data["end_time"],
                "required_staff": shift_data["required_staff"],
                "assigned_staff": shift_data.get("assigned_staff", []),
                "shift_supervisor": shift_data["shift_supervisor"],
                "status": shift_data.get("status", "scheduled"),
                "created_at": now.isoformat()
            }
        }
    
    @staticmethod
    def create_staff_schedule(schedule_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create staff schedule node properties"""
        now = datetime.utcnow()
        schedule_id = schedule_data.get("schedule_id", str(uuid.uuid4()))
        
        return {
            "labels": ["StaffSchedule"],
            "properties": {
                "schedule_id": schedule_id,
                "employee_id": schedule_data["employee_id"],
                "date": schedule_data["date"],
                "shift_start": schedule_data["shift_start"],
                "shift_end": schedule_data["shift_end"],
                "break_times": schedule_data.get("break_times", []),
                "total_break_duration": schedule_data.get("total_break_duration", 1.0),
                "work_hours": schedule_data.get("work_hours", 8.0),
                "weekly_hours_worked": schedule_data.get("weekly_hours_worked", 0.0),
                "compliance_status": schedule_data.get("compliance_status", "compliant"),
                "created_at": now.isoformat()
            }
        }

class StaffRelationshipFactory:
    """Factory for creating staff-related Neo4j relationships"""
    
    @staticmethod
    def assign_task_to_staff(task_id: str, employee_id: str) -> Dict[str, Any]:
        """Create relationship between task and staff"""
        return {
            "type": "ASSIGNED_TO",
            "start_node": {"label": "StaffTask", "property": "task_id", "value": task_id},
            "end_node": {"label": "StaffEmployee", "property": "employee_id", "value": employee_id},
            "properties": {
                "assigned_at": datetime.utcnow().isoformat(),
                "assignment_type": "automatic"  # automatic, manual, escalation
            }
        }
    
    @staticmethod
    def member_of_department(employee_id: str, department: str) -> Dict[str, Any]:
        """Create relationship between staff and department"""
        return {
            "type": "MEMBER_OF_DEPARTMENT",
            "start_node": {"label": "StaffEmployee", "property": "employee_id", "value": employee_id},
            "end_node": {"label": "Department", "property": "name", "value": department},
            "properties": {
                "joined_at": datetime.utcnow().isoformat(),
                "role_in_department": "staff"
            }
        }
    
    @staticmethod
    def requires_skill(task_id: str, skill: str) -> Dict[str, Any]:
        """Create relationship between task and skill"""
        return {
            "type": "REQUIRES_SKILL",
            "start_node": {"label": "StaffTask", "property": "task_id", "value": task_id},
            "end_node": {"label": "Skill", "property": "name", "value": skill},
            "properties": {
                "proficiency_level": "required"
            }
        }
    
    @staticmethod
    def has_skill(employee_id: str, skill: str, proficiency_level: str = "intermediate") -> Dict[str, Any]:
        """Create relationship between staff and skill"""
        return {
            "type": "HAS_SKILL",
            "start_node": {"label": "StaffEmployee", "property": "employee_id", "value": employee_id},
            "end_node": {"label": "Skill", "property": "name", "value": skill},
            "properties": {
                "proficiency_level": proficiency_level,
                "certified": False,
                "years_experience": 0
            }
        }
    
    @staticmethod
    def assigned_to_shift(employee_id: str, shift_id: str) -> Dict[str, Any]:
        """Create relationship between staff and shift"""
        return {
            "type": "ASSIGNED_TO_SHIFT",
            "start_node": {"label": "StaffEmployee", "property": "employee_id", "value": employee_id},
            "end_node": {"label": "WorkShift", "property": "shift_id", "value": shift_id},
            "properties": {
                "assigned_at": datetime.utcnow().isoformat(),
                "assigned_by": "scheduler"
            }
        }

# Schema initialization queries
STAFF_SCHEMA_QUERIES = [
    # Staff Employee constraints and indexes
    """
    CREATE CONSTRAINT staff_employee_id_unique IF NOT EXISTS FOR (s:StaffEmployee) 
    REQUIRE s.employee_id IS UNIQUE
    """,
    """
    CREATE INDEX staff_employee_availability IF NOT EXISTS FOR (s:StaffEmployee) 
    ON (s.availability_status)
    """,
    """
    CREATE INDEX staff_employee_department IF NOT EXISTS FOR (s:StaffEmployee) 
    ON (s.department)
    """,
    """
    CREATE INDEX staff_employee_efficiency IF NOT EXISTS FOR (s:StaffEmployee) 
    ON (s.efficiency_score)
    """,
    """
    CREATE INDEX staff_employee_workload IF NOT EXISTS FOR (s:StaffEmployee) 
    ON (s.current_workload)
    """,
    
    # Staff Task constraints and indexes
    """
    CREATE CONSTRAINT staff_task_id_unique IF NOT EXISTS FOR (t:StaffTask) 
    REQUIRE t.task_id IS UNIQUE
    """,
    """
    CREATE INDEX staff_task_status IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.status)
    """,
    """
    CREATE INDEX staff_task_priority IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.priority)
    """,
    """
    CREATE INDEX staff_task_created IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.created_at)
    """,
    """
    CREATE INDEX staff_task_department IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.department)
    """,
    """
    CREATE INDEX staff_task_employee IF NOT EXISTS FOR (t:StaffTask) 
    ON (t.assigned_to)
    """,
    
    # Work Shift constraints and indexes
    """
    CREATE CONSTRAINT work_shift_id_unique IF NOT EXISTS FOR (w:WorkShift) 
    REQUIRE w.shift_id IS UNIQUE
    """,
    """
    CREATE INDEX work_shift_date IF NOT EXISTS FOR (w:WorkShift) 
    ON (w.date)
    """,
    """
    CREATE INDEX work_shift_department IF NOT EXISTS FOR (w:WorkShift) 
    ON (w.department)
    """,
    """
    CREATE INDEX work_shift_employee IF NOT EXISTS FOR (w:WorkShift) 
    ON (w.employee_id)
    """,
    
    # Staff Schedule constraints and indexes
    """
    CREATE CONSTRAINT staff_schedule_id_unique IF NOT EXISTS FOR (s:StaffSchedule) 
    REQUIRE s.schedule_id IS UNIQUE
    """,
    """
    CREATE INDEX staff_schedule_employee IF NOT EXISTS FOR (s:StaffSchedule) 
    ON (s.employee_id)
    """,
    """
    CREATE INDEX staff_schedule_date IF NOT EXISTS FOR (s:StaffSchedule) 
    ON (s.date)
    """,
    
    # Skill nodes
    """
    CREATE CONSTRAINT skill_name_unique IF NOT EXISTS FOR (s:Skill) 
    REQUIRE s.name IS UNIQUE
    """,
    
    # Department nodes
    """
    CREATE CONSTRAINT department_name_unique IF NOT EXISTS FOR (d:Department) 
    REQUIRE d.name IS UNIQUE
    """
]

async def initialize_staff_schema(neo4j_session):
    """Initialize staff schema in Neo4j"""
    for query in STAFF_SCHEMA_QUERIES:
        try:
            await neo4j_session.run(query)
            print(f"✅ Schema query executed: {query[:50]}...")
        except Exception as e:
            print(f"❌ Schema query failed: {e}")

if __name__ == "__main__":
    print("Neo4j Staff Schema Extension Module")
    print("Provides node factories for staff task management system")