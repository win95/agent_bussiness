# app/core/unified_schemas.py
"""
Unified Neo4j schemas for Personnel System.
Combines Agent and Staff capabilities into single ontology.
"""

from datetime import datetime
from enum import Enum
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import json

# Import existing enums for compatibility
from .neo4j_schemas import AgentStatus
from .neo4j_schemas_staff import StaffDepartment, StaffAvailabilityStatus


class HierarchyLevel(str, Enum):
    """Organizational hierarchy levels"""
    OPERATIONAL = "operational"
    SUPERVISORY = "supervisory" 
    EXECUTIVE = "executive"


class SkillLevel(str, Enum):
    """Personnel skill levels"""
    JUNIOR = "junior"
    SENIOR = "senior"
    EXPERT = "expert"
    MASTER = "master"


@dataclass
class NameHistoryEntry:
    """Track name changes over time"""
    name: str
    system_name: str
    changed_at: datetime
    reason: str
    previous_department: Optional[str] = None
    new_department: Optional[str] = None


@dataclass
class UnifiedPersonnelNode:
    """
    Unified personnel node combining Agent and Staff capabilities.
    Single source of truth for hotel personnel management.
    """
    # Core Identity
    id: str                              # Primary UUID
    external_ids: Dict[str, str]            # {"employee_id": "HK001", "erp_agent_id": "AGENT001"}
    
    # Basic Information
    display_name: str                        # Human-readable display name
    system_name: str                         # System-generated unique name
    email: str
    phone: str
    hire_date: datetime
    
    # Organization (Department → Division Structure)
    department: StaffDepartment               # Canonical department
    division: Optional[str]                  # Sub-department division
    role_specialization: str                # Specific job role
    hierarchy_level: HierarchyLevel           # Organizational level
    
    # Status (Unified)
    availability_status: StaffAvailabilityStatus  # Canonical status
    agent_status: AgentStatus                 # Computed from availability
    current_workload: int                    # Number of active tasks
    current_task_ids: List[str]               # All active task IDs
    
    # Performance & Skills
    skill_level: SkillLevel                   # Skill classification
    efficiency_score: float                   # Performance metric 0-100
    performance_rating: str                    # "excellent", "good", "average", "poor"
    skills: List[str]                        # Certified capabilities
    certifications: List[str]                 # Professional certifications
    languages: List[str]                      # Language capabilities
    
    # Legacy Compatibility
    group_names: List[str]                    # Agent groups for workflow compatibility
    permissions: List[str]                     # Agent permissions
    
    # Metadata & History
    name_history: List[Dict[str, Any]]      # Name change history
    sequence_number: Optional[int]             # Auto-increment sequence
    name_pattern: Optional[str]                # Naming template used
    created_at: datetime
    updated_at: datetime


class UnifiedPersonnelFactory:
    """Factory for creating unified personnel nodes"""
    
    @staticmethod
    def create_unified_personnel(
        id: str,
        external_ids: Dict[str, str],
        display_name: str,
        system_name: str,
        email: str,
        phone: str,
        hire_date: datetime,
        department: StaffDepartment,
        division: Optional[str],
        role_specialization: str,
        hierarchy_level: HierarchyLevel,
        availability_status: StaffAvailabilityStatus,
        agent_status: AgentStatus,
        current_workload: int = 0,
        current_task_ids: Optional[List[str]] = None,
        skill_level: SkillLevel = SkillLevel.JUNIOR,
        efficiency_score: float = 75.0,
        performance_rating: str = "good",
        skills: Optional[List[str]] = None,
        certifications: Optional[List[str]] = None,
        languages: Optional[List[str]] = None,
        group_names: Optional[List[str]] = None,
        permissions: Optional[List[str]] = None,
        name_history: Optional[List[Dict[str, Any]]] = None,
        sequence_number: Optional[int] = None,
        name_pattern: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create unified personnel node dictionary"""
        
        now = datetime.utcnow()
        
        # Compute agent status from availability
        computed_agent_status = UnifiedPersonnelFactory.compute_agent_status(availability_status)
        
        # Generate default group names for compatibility
        if not group_names:
            group_names = [department.value, division or "personnel", "staff"]
        
        return {
            "labels": ["Personnel", "Agent", "StaffEmployee"],
            "properties": {
                "id": id,
                "external_ids": json.dumps(external_ids),
                "display_name": display_name,
                "system_name": system_name,
                "email": email,
                "phone": phone,
                "hire_date": hire_date.isoformat(),
                "department": department.value,
                "division": division,
                "role_specialization": role_specialization,
                "hierarchy_level": hierarchy_level.value,
                "availability_status": availability_status.value,
                "agent_status": computed_agent_status.value,
                "current_workload": current_workload,
                "current_task_ids": json.dumps(current_task_ids or []),
                "skill_level": skill_level.value,
                "efficiency_score": efficiency_score,
                "performance_rating": performance_rating,
                "skills": json.dumps(skills or []),
                "certifications": json.dumps(certifications or []),
                "languages": json.dumps(languages or ["English"]),
                "group_names": json.dumps(group_names),
                "permissions": json.dumps(permissions or []),
                "name_history": json.dumps(name_history or []),
                "sequence_number": sequence_number,
                "name_pattern": name_pattern,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat()
            }
        }
    
    @staticmethod
    def compute_agent_status(availability_status: StaffAvailabilityStatus) -> AgentStatus:
        """Map staff availability to agent status"""
        
        mapping = {
            StaffAvailabilityStatus.AVAILABLE: AgentStatus.READY,
            StaffAvailabilityStatus.BUSY: AgentStatus.BUSY,
            StaffAvailabilityStatus.OFF_DUTY: AgentStatus.OFFLINE,
            StaffAvailabilityStatus.ON_BREAK: AgentStatus.BUSY,
            StaffAvailabilityStatus.UNAVAILABLE: AgentStatus.OFFLINE
        }
        
        return mapping.get(availability_status, AgentStatus.OFFLINE)
    
    @staticmethod
    def compute_availability_status(agent_status: AgentStatus) -> StaffAvailabilityStatus:
        """Map agent status to staff availability"""
        
        mapping = {
            AgentStatus.READY: StaffAvailabilityStatus.AVAILABLE,
            AgentStatus.BUSY: StaffAvailabilityStatus.BUSY,
            AgentStatus.OFFLINE: StaffAvailabilityStatus.OFF_DUTY
        }
        
        return mapping.get(agent_status, StaffAvailabilityStatus.OFF_DUTY)


# Department/Division Node Factories
class OrganizationNodeFactory:
    """Factory for creating department/division nodes"""
    
    @staticmethod
    def create_department_node(
        name: str,
        department_type: str,
        manager_id: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create Department node"""
        return {
            "labels": ["Department"],
            "properties": {
                "name": name,
                "type": department_type,  # operational, service, executive
                "manager_id": manager_id,
                "description": description,
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_division_node(
        name: str,
        department: str,
        supervisor_id: Optional[str] = None,
        naming_pattern: str,
        display_pattern: str,
        agent_count: int = 0
    ) -> Dict[str, Any]:
        """Create Division node"""
        return {
            "labels": ["Division"],
            "properties": {
                "name": name,
                "department": department,
                "supervisor_id": supervisor_id,
                "naming_pattern": naming_pattern,
                "display_pattern": display_pattern,
                "agent_count": agent_count,
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_name_history_entry(
        personnel_id: str,
        name: str,
        system_name: str,
        reason: str,
        previous_department: Optional[str] = None,
        new_department: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create name history entry node"""
        return {
            "labels": ["NameHistory"],
            "properties": {
                "personnel_id": personnel_id,
                "name": name,
                "system_name": system_name,
                "reason": reason,
                "previous_department": previous_department,
                "new_department": new_department,
                "changed_at": datetime.utcnow().isoformat()
            }
        }