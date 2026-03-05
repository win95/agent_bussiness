"""
Node Models for FalkorDB
Pydantic-based node definitions compatible with FalkorDB/OpenCypher
"""

from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field


class Agent(BaseModel):
    """Base Agent node model"""

    id: str = Field(description="Unique agent identifier")
    name: str | None = Field(default=None, description="Agent display name")
    status: str = Field(default="ready", description="Agent status: ready, busy, offline")
    group_names: list[str] = Field(default_factory=list, description="List of group memberships")
    permissions: list[str] = Field(default_factory=list, description="Agent permissions list")
    current_task_id: str | None = Field(default=None, description="Currently assigned task ID")
    last_active_at: datetime | None = Field(default=None, description="Last activity timestamp")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Creation timestamp")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Last update timestamp")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        from_attributes = True


class StaffAgent(BaseModel):
    """Staff Agent node model with hotel-specific attributes"""

    ontology_id: str = Field(description="Ontology identifier")
    staff_reference: dict[str, Any] = Field(default_factory=dict, description="Staff reference data")
    personal_info: dict[str, Any] = Field(default_factory=dict, description="Personal information")
    status: str = Field(default="offline", description="Staff status")
    authority_level: str = Field(description="Staff authority level")
    last_active_at: datetime | None = Field(default=None, description="Last activity")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    performance_metrics: dict[str, Any] = Field(default_factory=dict, description="Performance data")

    class Config:
        from_attributes = True


class User(BaseModel):
    """User node model"""

    user_id: str = Field(description="Unique user identifier")
    username: str = Field(description="Username for login")
    email: str | None = Field(default=None, description="User email")
    full_name: str | None = Field(default=None, description="User full name")
    status: str = Field(default="active", description="User status")
    last_login_at: datetime | None = Field(default=None, description="Last login")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Group(BaseModel):
    """Group node model for agent organization"""

    name: str = Field(description="Group name")
    description: str | None = Field(default=None, description="Group description")
    permissions: list[str] = Field(default_factory=list, description="Group permissions")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Department(BaseModel):
    """Department node model for hotel organization"""

    code: str = Field(description="Department code")
    name: str = Field(description="Department name")
    description: str | None = Field(default=None, description="Department description")
    department_type: str = Field(description="Department type")
    status: str = Field(default="active", description="Department status")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Skill(BaseModel):
    """Skill node model for staff capabilities"""

    name: str = Field(description="Skill name")
    category: str | None = Field(default=None, description="Skill category")
    description: str | None = Field(default=None, description="Skill description")
    proficiency_levels: list[str] = Field(default_factory=list, description="Available proficiency levels")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Team(BaseModel):
    """Team node model for collaborative work groups"""

    name: str = Field(description="Team name")
    description: str | None = Field(default=None, description="Team description")
    team_type: str = Field(description="Team type")
    status: str = Field(default="active", description="Team status")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Thread(BaseModel):
    """Thread node for LangGraph workflow persistence"""

    thread_id: str = Field(description="Thread identifier")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Checkpoint(BaseModel):
    """Checkpoint node for workflow state management"""

    id: str = Field(description="Checkpoint ID")
    thread_id: str = Field(description="Associated thread ID")
    checkpoint_ns: str = Field(description="Checkpoint namespace")
    step: int = Field(description="Workflow step number")
    checkpoint_data: dict[str, Any] = Field(default_factory=dict, description="Checkpoint data")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Checkpoint metadata")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Property(BaseModel):
    """Property node for multi-property hotel management"""

    id: str = Field(description="Property ID")
    name: str = Field(description="Property name")
    property_type: str = Field(description="Property type: hotel, apartment, extended_stay")
    status: str = Field(default="active", description="Property status")
    address: dict[str, Any] = Field(default_factory=dict, description="Property address")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class Unit(BaseModel):
    """Unit node for apartment/hotel room management"""

    id: str = Field(description="Unit ID")
    property_id: str = Field(description="Parent property ID")
    unit_number: str = Field(description="Unit number")
    unit_type: str = Field(description="Unit type")
    status: str = Field(default="available", description="Unit status")
    capacity: int = Field(description="Unit capacity")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True
