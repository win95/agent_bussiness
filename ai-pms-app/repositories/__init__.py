# app/repositories/__init__.py
"""
Repository pattern implementation for Neo4j OGM.
Provides base repository classes and specific implementations for different entity types.
"""

from .base import BaseRepository, RepositoryError, ValidationError, OGMError
from .agent_repository import AgentRepository
from .staff_agent_repository import StaffAgentRepository
from .group_repository import GroupRepository
from .department_repository import DepartmentRepository
from .skill_repository import SkillRepository

__all__ = [
    "BaseRepository",
    "RepositoryError",
    "ValidationError",
    "OGMError",
    "AgentRepository",
    "StaffAgentRepository",
    "GroupRepository",
    "DepartmentRepository",
    "SkillRepository",
]
