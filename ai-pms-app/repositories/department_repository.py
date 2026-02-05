# app/repositories/department_repository.py
"""
Department repository implementation for managing hotel departments.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from .base import BaseRepository, with_error_handling, with_cache
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Department(BaseModel):
    """Department entity model"""
    id: str = Field(..., description="Unique department identifier")
    name: str = Field(..., min_length=1, max_length=50, description="Department name")
    code: str = Field(..., min_length=2, max_length=10, description="Department code")
    description: Optional[str] = Field(None, description="Department description")
    manager_id: Optional[str] = Field(None, description="Department manager ID")
    budget: Optional[float] = Field(None, description="Department budget")
    employee_count: int = Field(0, description="Number of employees")
    is_active: bool = Field(True, description="Whether department is active")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DepartmentRepository(BaseRepository[Department, str]):
    """
    Repository for Department entities with staff management.
    """
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def find_by_code(self, code: str) -> Optional[Department]:
        """Find department by code"""
        query = """
            MATCH (d:Department {code: $code})
            RETURN d
        """
        
        async with self._get_session() as session:
            result = await session.run(query, code=code)
            record = await result.single()
            
            if record:
                dept_data = dict(record["d"])
                return self._validate_entity(dept_data)
            
            return None
    
    @with_error_handling()
    @with_cache(ttl=180)
    async def get_department_staff(self, department_code: str) -> List[Dict[str, Any]]:
        """Get all staff in a department"""
        query = """
            MATCH (s:StaffAgent {department: $department_code})
            RETURN s.id as id, s.first_name as first_name, s.last_name as last_name,
                   s.role as role, s.status as status
            ORDER BY s.last_name, s.first_name
        """
        
        async with self._get_session() as session:
            result = await session.run(query, department_code=department_code)
            staff = []
            
            async for record in result:
                staff.append({
                    "id": record["id"],
                    "first_name": record["first_name"],
                    "last_name": record["last_name"],
                    "role": record["role"],
                    "status": record["status"]
                })
            
            return staff