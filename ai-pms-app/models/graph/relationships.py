"""
Relationship Models for FalkorDB
Defines relationships between node models with properties (OpenCypher compatible)
"""

from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field


class Relationship(BaseModel):
    """Base relationship model"""

    relation_type: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True


class MemberOf(Relationship):
    """Agent to Group relationship"""

    relation_type: str = "MEMBER_OF"
    role: str | None = Field(default=None, description="Agent role in group")
    permissions: list[str] = Field(default_factory=list, description="Additional permissions")


class HasSkill(Relationship):
    """Agent/Staff to Skill relationship"""

    relation_type: str = "HAS_SKILL"
    proficiency_level: str | None = Field(default=None, description="Skill proficiency level")
    certified_at: datetime | None = Field(default=None, description="Certification date")
    certification_valid_until: datetime | None = Field(default=None, description="Certification expiry")
    years_experience: int | None = Field(default=None, description="Years of experience")
    last_used: datetime | None = Field(default=None, description="Last time skill was used")


class BelongsTo(Relationship):
    """StaffAgent to Department relationship"""

    relation_type: str = "BELONGS_TO"
    joined_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Join date")
    position: str | None = Field(default=None, description="Position in department")
    reports_to: str | None = Field(default=None, description="Manager ID")
    is_primary: bool = Field(default=True, description="Primary department assignment")


class MemberOfTeam(Relationship):
    """Agent/Staff to Team relationship"""

    relation_type: str = "MEMBER_OF"
    joined_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Team join date")
    role: str | None = Field(default=None, description="Team role")
    is_lead: bool = Field(default=False, description="Team lead status")


class HasCheckpoint(Relationship):
    """Thread to Checkpoint relationship"""

    relation_type: str = "HAS_CHECKPOINT"


class NextVersion(Relationship):
    """Checkpoint versioning relationship"""

    relation_type: str = "NEXT_VERSION"


class HasWrite(Relationship):
    """Checkpoint to CheckpointWrite relationship"""

    relation_type: str = "HAS_WRITE"


class HasUnit(Relationship):
    """Property to Unit relationship"""

    relation_type: str = "HAS_UNIT"


class CurrentLease(Relationship):
    """Unit to Lease relationship"""

    relation_type: str = "CURRENT_LEASE"


class LeasedTo(Relationship):
    """Lease to Tenant relationship"""

    relation_type: str = "LEASED_TO"


class Submitted(Relationship):
    """Tenant to MaintenanceRequest relationship"""

    relation_type: str = "SUBMITTED"


class HasReview(Relationship):
    """Tenant to Review relationship"""

    relation_type: str = "HAS_REVIEW"


class HasMaintenance(Relationship):
    """Unit to MaintenanceRequest relationship"""

    relation_type: str = "HAS_MAINTENANCE"


class AssignedTo(Relationship):
    """Task/Maintenance to Agent relationship"""

    relation_type: str = "ASSIGNED_TO"


class ReportsTo(Relationship):
    """Staff reporting relationship"""

    relation_type: str = "REPORTS_TO"


class CollaboratesWith(Relationship):
    """Staff collaboration relationship"""

    relation_type: str = "COLLABORATES_WITH"
    collaboration_type: str = Field(description="Type of collaboration")
    project: str | None = Field(default=None, description="Project name")
    since: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Collaboration start")
