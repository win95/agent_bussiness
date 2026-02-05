# app/repositories/skill_repository.py
"""
Skill repository implementation for managing agent skills and competencies.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from .base import BaseRepository, with_error_handling, with_cache
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Skill(BaseModel):
    """Skill entity model"""
    id: str = Field(..., description="Unique skill identifier")
    name: str = Field(..., min_length=1, max_length=50, description="Skill name")
    category: str = Field(..., description="Skill category")
    description: Optional[str] = Field(None, description="Skill description")
    levels: List[str] = Field(default=["beginner", "intermediate", "advanced", "expert"], description="Skill levels")
    is_active: bool = Field(True, description="Whether skill is active")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SkillRepository(BaseRepository[Skill, str]):
    """
    Repository for Skill entities with agent skill tracking.
    """
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def find_by_name(self, name: str) -> Optional[Skill]:
        """Find skill by name"""
        query = """
            MATCH (s:Skill {name: $name})
            RETURN s
        """
        
        async with self._get_session() as session:
            result = await session.run(query, name=name)
            record = await result.single()
            
            if record:
                skill_data = dict(record["s"])
                return self._validate_entity(skill_data)
            
            return None
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def find_by_category(self, category: str) -> List[Skill]:
        """Find skills by category"""
        query = """
            MATCH (s:Skill {category: $category})
            RETURN s
            ORDER BY s.name
        """
        
        async with self._get_session() as session:
            result = await session.run(query, category=category)
            skills = []
            
            async for record in result:
                skill_data = dict(record["s"])
                skill = self._validate_entity(skill_data)
                skills.append(skill)
            
            return skills
    
    @with_error_handling()
    @with_cache(ttl=180)
    async def get_agents_with_skill(self, skill_name: str, level: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get agents with specific skill"""
        if level:
            query = """
                MATCH (a:Agent)
                WHERE $skill_name IN a.permissions
                RETURN a.id as id, a.name as name, a.status as status
                ORDER BY a.name
            """
            params = {"skill_name": skill_name}
        else:
            query = """
                MATCH (a:Agent)
                WHERE $skill_name IN a.permissions
                RETURN a.id as id, a.name as name, a.status as status
                ORDER BY a.name
            """
            params = {"skill_name": skill_name}
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            agents = []
            
            async for record in result:
                agents.append({
                    "id": record["id"],
                    "name": record["name"],
                    "status": record["status"]
                })
            
            return agents