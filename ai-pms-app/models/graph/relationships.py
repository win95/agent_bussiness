"""
Relationship Models for pyneo4j-ogm
Defines relationships between node models with properties
"""

from datetime import datetime
from typing import Optional
from pyneo4j_ogm import RelationshipModel
from pydantic import Field


class MemberOf(RelationshipModel):
    """Agent to Group relationship"""

    direction: str = "OUT"
    relation_type: str = "MEMBER_OF"
    created_at: Optional[datetime] = Field(None, description="When relationship was created")
    role: Optional[str] = Field(None, description="Agent role in group")
    permissions: Optional[list] = Field(default_factory=list, description="Additional permissions")


class HasSkill(RelationshipModel):
    """Agent/Staff to Skill relationship"""

    direction: str = "OUT"
    relation_type: str = "HAS_SKILL"
    proficiency_level: Optional[str] = Field(None, description="Skill proficiency level")
    certified_at: Optional[datetime] = Field(None, description="Certification date")
    certification_valid_until: Optional[datetime] = Field(None, description="Certification expiry")
    years_experience: Optional[int] = Field(None, description="Years of experience")
    last_used: Optional[datetime] = Field(None, description="Last time skill was used")


class BelongsTo(RelationshipModel):
    """StaffAgent to Department relationship"""

    direction: str = "OUT"
    relation_type: str = "BELONGS_TO"
    joined_at: datetime = Field(default_factory=datetime.utcnow, description="Join date")
    position: Optional[str] = Field(None, description="Position in department")
    reports_to: Optional[str] = Field(None, description="Manager ID")
    is_primary: bool = Field(default=True, description="Primary department assignment")


class MemberOfTeam(RelationshipModel):
    """Agent/Staff to Team relationship"""

    direction: str = "OUT"
    relation_type: str = "MEMBER_OF"
    joined_at: datetime = Field(default_factory=datetime.utcnow, description="Team join date")
    role: Optional[str] = Field(None, description="Team role")
    is_lead: bool = Field(default=False, description="Team lead status")


class HasCheckpoint(RelationshipModel):
    """Thread to Checkpoint relationship"""

    direction: str = "OUT"
    relation_type: str = "HAS_CHECKPOINT"


class NextVersion(RelationshipModel):
    """Checkpoint versioning relationship"""

    direction: str = "OUT"
    relation_type: str = "NEXT_VERSION"


class HasWrite(RelationshipModel):
    """Checkpoint to CheckpointWrite relationship"""

    direction: str = "OUT"
    relation_type: str = "HAS_WRITE"


class HasUnit(RelationshipModel):
    """Property to Unit relationship"""

    direction: str = "OUT"
    relation_type: str = "HAS_UNIT"


class CurrentLease(RelationshipModel):
    """Unit to Lease relationship"""

    direction: str = "OUT"
    relation_type: str = "CURRENT_LEASE"


class LeasedTo(RelationshipModel):
    """Lease to Tenant relationship"""

    direction: str = "OUT"
    relation_type: str = "LEASED_TO"


class Submitted(RelationshipModel):
    """Tenant to MaintenanceRequest relationship"""

    direction: str = "OUT"
    relation_type: str = "SUBMITTED"


class HasReview(RelationshipModel):
    """Tenant to Review relationship"""

    direction: str = "OUT"
    relation_type: str = "HAS_REVIEW"


class HasMaintenance(RelationshipModel):
    """Unit to MaintenanceRequest relationship"""

    direction: str = "OUT"
    relation_type: str = "HAS_MAINTENANCE"


class AssignedTo(RelationshipModel):
    """Task/Maintenance to Agent relationship"""

    direction: str = "OUT"
    relation_type: str = "ASSIGNED_TO"


class ReportsTo(RelationshipModel):
    """Staff reporting relationship"""

    direction: str = "OUT"
    relation_type: str = "REPORTS_TO"


class CollaboratesWith(RelationshipModel):
    """Staff collaboration relationship"""

    direction: str = "OUT"
    relation_type: str = "COLLABORATES_WITH"
    collaboration_type: str = Field(description="Type of collaboration")
    project: Optional[str] = Field(None, description="Project name")
    since: datetime = Field(default_factory=datetime.utcnow, description="Collaboration start")
