"""
Node Models for pyneo4j-ogm
Pydantic-based node definitions with indexes and constraints
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pyneo4j_ogm import NodeModel
from pydantic import Field


class Agent(NodeModel):
    """Base Agent node model"""
    id: str = Field(index=True, unique=True, description="Unique agent identifier")
    name: Optional[str] = Field(None, description="Agent display name")
    status: str = Field(index=True, description="Agent status: ready, busy, offline")
    group_names: List[str] = Field(default_factory=list, index=True, description="List of group memberships")
    erp_agent_id: Optional[str] = Field(None, index=True, description="ERP system agent ID")
    erp_type: Optional[str] = Field(None, index=True, description="ERP system type: tryton, erpnext")
    permissions: List[str] = Field(default_factory=list, description="Agent permissions list")
    current_task_id: Optional[str] = Field(None, index=True, description="Currently assigned task ID")
    last_active_at: Optional[datetime] = Field(None, index=True, description="Last activity timestamp")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    class Meta:
        label = "Agent"
        indexes = [
            ("status", "group_names"),  # Composite index for common queries
            ("last_active_at", "status"),  # For finding recently active agents
        ]


class StaffAgent(NodeModel):
    """Staff Agent node model with hotel-specific attributes"""
    ontology_id: str = Field(index=True, unique=True, description="Ontology identifier")
    staff_reference: Dict[str, Any] = Field(default_factory=dict, description="Staff reference data")
    personal_info: Dict[str, Any] = Field(default_factory=dict, description="Personal information")
    status: str = Field(index=True, default="offline", description="Staff status")
    authority_level: str = Field(index=True, description="Staff authority level")
    last_active_at: Optional[datetime] = Field(None, index=True, description="Last activity")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    performance_metrics: Dict[str, Any] = Field(default_factory=dict, description="Performance data")
    
    class Meta:
        label = "StaffAgent"
        indexes = [
            ("status", "authority_level"),
            ("last_active_at",),
        ]


class User(NodeModel):
    """User node model"""
    user_id: str = Field(index=True, unique=True, description="Unique user identifier")
    username: str = Field(index=True, description="Username for login")
    email: Optional[str] = Field(None, index=True, description="User email")
    full_name: Optional[str] = Field(None, description="User full name")
    status: str = Field(default="active", index=True, description="User status")
    last_login_at: Optional[datetime] = Field(None, index=True, description="Last login")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "User"


class Group(NodeModel):
    """Group node model for agent organization"""
    name: str = Field(index=True, unique=True, description="Group name")
    description: Optional[str] = Field(None, description="Group description")
    permissions: List[str] = Field(default_factory=list, description="Group permissions")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Group"


class Department(NodeModel):
    """Department node model for hotel organization"""
    code: str = Field(index=True, unique=True, description="Department code")
    name: str = Field(index=True, description="Department name")
    description: Optional[str] = Field(None, description="Department description")
    department_type: str = Field(index=True, description="Department type")
    status: str = Field(default="active", index=True, description="Department status")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Department"


class Skill(NodeModel):
    """Skill node model for staff capabilities"""
    name: str = Field(index=True, unique=True, description="Skill name")
    category: Optional[str] = Field(index=True, description="Skill category")
    description: Optional[str] = Field(None, description="Skill description")
    proficiency_levels: List[str] = Field(default_factory=list, description="Available proficiency levels")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Skill"


class Team(NodeModel):
    """Team node model for collaborative work groups"""
    name: str = Field(index=True, unique=True, description="Team name")
    description: Optional[str] = Field(None, description="Team description")
    team_type: str = Field(index=True, description="Team type")
    status: str = Field(default="active", index=True, description="Team status")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Team"


# Additional node models for complex workflows
class Thread(NodeModel):
    """Thread node for LangGraph workflow persistence"""
    thread_id: str = Field(index=True, unique=True, description="Thread identifier")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Thread"


class Checkpoint(NodeModel):
    """Checkpoint node for workflow state management"""
    id: str = Field(index=True, unique=True, description="Checkpoint ID")
    thread_id: str = Field(index=True, description="Associated thread ID")
    checkpoint_ns: str = Field(index=True, description="Checkpoint namespace")
    step: int = Field(index=True, description="Workflow step number")
    checkpoint_data: Dict[str, Any] = Field(default_factory=dict, description="Checkpoint data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Checkpoint metadata")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Checkpoint"
        indexes = [
            ("thread_id", "checkpoint_ns"),
            ("thread_id", "created_at"),
        ]


class Property(NodeModel):
    """Property node for multi-property hotel management"""
    id: str = Field(index=True, unique=True, description="Property ID")
    name: str = Field(index=True, description="Property name")
    property_type: str = Field(index=True, description="Property type: hotel, apartment, extended_stay")
    status: str = Field(default="active", index=True, description="Property status")
    address: Dict[str, Any] = Field(default_factory=dict, description="Property address")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Property"


class Unit(NodeModel):
    """Unit node for apartment/hotel room management"""
    id: str = Field(index=True, unique=True, description="Unit ID")
    property_id: str = Field(index=True, description="Parent property ID")
    unit_number: str = Field(index=True, description="Unit number")
    unit_type: str = Field(index=True, description="Unit type")
    status: str = Field(default="available", index=True, description="Unit status")
    capacity: int = Field(description="Unit capacity")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Meta:
        label = "Unit"
        indexes = [
            ("property_id", "status"),
            ("property_id", "unit_type"),
        ]