# app/repositories/group_repository.py
"""
Group repository implementation for managing agent groups and permissions.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from .base import BaseRepository, with_error_handling, with_cache
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Group(BaseModel):
    """Group entity model"""
    id: str = Field(..., description="Unique group identifier")
    name: str = Field(..., min_length=1, max_length=50, description="Group name")
    description: Optional[str] = Field(None, description="Group description")
    permissions: List[str] = Field(default_factory=list, description="Group permissions")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class GroupRepository(BaseRepository[Group, str]):
    """
    Repository for Group entities with agent membership management.
    """
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def find_by_name(self, name: str) -> Optional[Group]:
        """Find group by name"""
        query = """
            MATCH (g:Group {name: $name})
            RETURN g
        """
        
        async with self._get_session() as session:
            result = await session.run(query, name=name)
            record = await result.single()
            
            if record:
                group_data = dict(record["g"])
                return self._validate_entity(group_data)
            
            return None
    
    @with_error_handling()
    @with_cache(ttl=180)
    async def get_group_members(self, group_name: str) -> List[Dict[str, Any]]:
        """Get all agents in a group"""
        query = """
            MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {name: $group_name})
            RETURN a.id as id, a.name as name, a.status as status
            ORDER BY a.name
        """
        
        async with self._get_session() as session:
            result = await session.run(query, group_name=group_name)
            members = []
            
            async for record in result:
                members.append({
                    "id": record["id"],
                    "name": record["name"],
                    "status": record["status"]
                })
            
            return members
    
    @with_error_handling()
    async def get_group_permissions(self, group_name: str) -> List[str]:
        """Get permissions for a group"""
        group = await self.find_by_name(group_name)
        return group.permissions if group else []