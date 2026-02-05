"""
Repository Pattern for pyneo4j-ogm
Base repository and specific implementations with error handling and performance optimization
"""

import asyncio
import logging
from datetime import datetime
from typing import TypeVar, Generic, List, Optional, Dict, Any, Union, Callable
from functools import wraps
from contextlib import asynccontextmanager

from pyneo4j_ogm import OGM
from pydantic import BaseModel
from core.neo4j_db import neo4j_manager
from core.config import settings

# Import our models
from .nodes import (
    Agent, StaffAgent, User, Group, Department, 
    Skill, Team, Thread, Checkpoint, Property, Unit
)
from .relationships import (
    MemberOf, HasSkill, BelongsTo, MemberOfTeam,
    HasCheckpoint, NextVersion, AssignedTo
)

# Type variables for generic repository
T = TypeVar('T', bound=BaseModel)
ID = TypeVar('ID')

logger = logging.getLogger(__name__)


# Custom Exceptions
class RepositoryError(Exception):
    """Base repository exception"""
    pass


class ValidationError(RepositoryError):
    """Data validation error"""
    pass


class OGMError(RepositoryError):
    """OGM-specific error with Cypher fallback"""
    def __init__(self, message: str, fallback_query: Optional[str] = None):
        super().__init__(message)
        self.fallback_query = fallback_query


class CacheError(RepositoryError):
    """Cache-related error"""
    pass


# Performance monitoring
class PerformanceMetrics:
    """Track repository performance metrics"""
    def __init__(self):
        self.query_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.ogm_failures = 0
        self.fallback_successes = 0
        self._query_times = []

    def record_query(self, duration: float):
        self.query_count += 1
        self._query_times.append(duration)

    def record_cache_hit(self):
        self.cache_hits += 1

    def record_cache_miss(self):
        self.cache_misses += 1

    def record_ogm_failure(self):
        self.ogm_failures += 1

    def record_fallback_success(self):
        self.fallback_successes += 1

    def get_metrics(self) -> Dict[str, Any]:
        total_requests = self.cache_hits + self.cache_misses
        cache_hit_ratio = self.cache_hits / total_requests if total_requests > 0 else 0
        avg_query_time = sum(self._query_times) / len(self._query_times) if self._query_times else 0
        
        return {
            'query_count': self.query_count,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'cache_hit_ratio': cache_hit_ratio,
            'ogm_failures': self.ogm_failures,
            'fallback_successes': self.fallback_successes,
            'avg_query_time': avg_query_time,
            'total_query_time': sum(self._query_times)
        }


# Decorators for error handling and caching
def with_error_handling(fallback_query: Optional[str] = None):
    """Decorator for automatic OGM fallback to raw Cypher"""
    def decorator(func):
        @wraps(func)
        async def wrapper(self, *args, **kwargs):
            start_time = asyncio.get_event_loop().time()
            try:
                result = await func(self, *args, **kwargs)
                duration = asyncio.get_event_loop().time() - start_time
                self.metrics.record_query(duration)
                return result
            except Exception as e:
                self.metrics.record_ogm_failure()
                logger.warning(f"OGM operation failed, falling back to raw Cypher: {e}")
                
                if fallback_query:
                    try:
                        async with neo4j_manager.get_session() as session:
                            result = await session.run(fallback_query, kwargs.get('parameters', {}))
                            records = []
                            async for record in result:
                                records.append(dict(record))
                            
                            self.metrics.record_fallback_success()
                            duration = asyncio.get_event_loop().time() - start_time
                            self.metrics.record_query(duration)
                            return records
                    except Exception as fallback_error:
                        logger.error(f"Fallback query also failed: {fallback_error}")
                        raise OGMError(f"Both OGM and fallback failed: {e}")
                
                raise OGMError(f"OGM operation failed: {e}")
        return wrapper
    return decorator


def with_cache(ttl: int = 300):
    """Decorator for caching query results"""
    def decorator(func):
        @wraps(func)
        async def wrapper(self, *args, **kwargs):
            cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            if hasattr(self, '_cache') and self._cache:
                cached = await self._cache.get(cache_key)
                if cached:
                    self.metrics.record_cache_hit()
                    return cached
            
            self.metrics.record_cache_miss()
            
            # Execute function
            result = await func(self, *args, **kwargs)
            
            # Store in cache
            if hasattr(self, '_cache') and self._cache:
                await self._cache.set(cache_key, result, ttl=ttl)
            
            return result
        return wrapper
    return decorator


# Base Repository
class BaseRepository(Generic[T, ID]):
    """Generic base repository with CRUD operations and performance monitoring"""
    
    def __init__(self, model_class: type[T], ogm: OGM = None, cache=None, enable_caching: bool = True):
        self.model_class = model_class
        self.ogm = ogm
        self._cache = cache if enable_caching else None
        self.enable_caching = enable_caching
        self.metrics = PerformanceMetrics()
        
        # Initialize OGM if not provided
        if not self.ogm:
            try:
                driver = neo4j_manager._driver
                self.ogm = OGM(driver)
            except Exception as e:
                logger.error(f"Failed to initialize OGM: {e}")
                self.ogm = None

    @with_error_handling("MATCH (n) WHERE n.id = $entity_id RETURN n")
    async def find_by_id(self, entity_id: ID) -> Optional[T]:
        """Find entity by ID"""
        if not self.ogm:
            raise OGMError("OGM not initialized")
            
        return await self.ogm.find_one(self.model_class, {"id": entity_id})

    @with_error_handling()
    async def find_all(
        self, 
        filters: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        order_by: Optional[str] = None
    ) -> List[T]:
        """Find all entities with optional filtering"""
        if not self.ogm:
            raise OGMError("OGM not initialized")
            
        query_params = {}
        if filters:
            query_params.update(filters)
        if limit:
            query_params["limit"] = limit
        if offset:
            query_params["offset"] = offset
        if order_by:
            query_params["order_by"] = order_by
            
        return await self.ogm.find_all(self.model_class, filters=query_params)

    @with_error_handling()
    async def create(self, entity: T) -> T:
        """Create new entity"""
        if not self.ogm:
            raise OGMError("OGM not initialized")
            
        # Invalidate cache on create
        if self._cache:
            await self._clear_cache_pattern(f"{self.__class__.__name__}:*")
            
        return await self.ogm.create(entity)

    @with_error_handling()
    async def create_batch(self, entities: List[T]) -> List[T]:
        """Create multiple entities efficiently"""
        if not self.ogm:
            raise OGMError("OGM not initialized")
            
        # Clear cache on batch create
        if self._cache:
            await self._clear_cache_pattern(f"{self.__class__.__name__}:*")
            
        created = []
        for entity in entities:
            created.append(await self.ogm.create(entity))
        return created

    @with_error_handling()
    async def update(self, entity_id: ID, updates: Dict[str, Any]) -> Optional[T]:
        """Update entity by ID"""
        if not self.ogm:
            raise OGMError("OGM not initialized")
            
        entity = await self.find_by_id(entity_id)
        if not entity:
            return None
            
        # Update entity properties
        for key, value in updates.items():
            if hasattr(entity, key):
                setattr(entity, key, value)
                
        # Update timestamp
        if hasattr(entity, 'updated_at'):
            entity.updated_at = datetime.utcnow()
            
        # Clear cache on update
        if self._cache:
            await self._clear_cache_pattern(f"{self.__class__.__name__}:*")
            
        await self.ogm.update(entity)
        return entity

    @with_error_handling()
    async def delete(self, entity_id: ID) -> bool:
        """Delete entity by ID"""
        if not self.ogm:
            raise OGMError("OGM not initialized")
            
        entity = await self.find_by_id(entity_id)
        if not entity:
            return False
            
        # Clear cache on delete
        if self._cache:
            await self._clear_cache_pattern(f"{self.__class__.__name__}:*")
            
        await self.ogm.delete(entity)
        return True

    @with_error_handling()
    async def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count entities with optional filtering"""
        if not self.ogm:
            raise OGMError("OGM not initialized")
            
        entities = await self.ogm.find_all(self.model_class, filters=filters)
        return len(entities)

    async def _clear_cache_pattern(self, pattern: str):
        """Clear cache entries matching pattern"""
        if not self._cache:
            return
            
        try:
            # This would need to be implemented based on your cache backend
            # For Redis: await self._cache.delete_pattern(pattern)
            pass
        except Exception as e:
            logger.warning(f"Failed to clear cache pattern {pattern}: {e}")

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for this repository"""
        return self.metrics.get_metrics()


# Specific Repository Implementations

class AgentRepository(BaseRepository[Agent, str]):
    """Repository for Agent entities"""
    
    def __init__(self, ogm: OGM = None, cache=None, enable_caching: bool = True):
        super().__init__(Agent, ogm, cache, enable_caching)

    @with_cache(ttl=300)
    @with_error_handling()
    async def find_ready_agents(self, group: Optional[str] = None, limit: int = 5) -> List[Agent]:
        """Find agents ready for work"""
        filters = {"status": "ready"}
        if group:
            filters["group_names"] = {"$contains": group}
            
        return await self.ogm.find_all(Agent, filters=filters, limit=limit)

    @with_error_handling()
    async def find_by_erp_id(self, erp_agent_id: str, erp_type: Optional[str] = None) -> Optional[Agent]:
        """Find agent by ERP ID"""
        filters = {"erp_agent_id": erp_agent_id}
        if erp_type:
            filters["erp_type"] = erp_type
            
        return await self.ogm.find_one(Agent, filters=filters)

    @with_error_handling()
    async def assign_agent_to_task(self, agent_id: str, task_id: str) -> bool:
        """Assign agent to task"""
        agent = await self.find_by_id(agent_id)
        if not agent or agent.status != "ready":
            return False
            
        agent.current_task_id = task_id
        agent.status = "busy"
        agent.last_active_at = datetime.utcnow()
        
        await self.ogm.update(agent)
        return True

    @with_error_handling()
    async def complete_agent_task(self, agent_id: str) -> bool:
        """Mark agent task as completed"""
        agent = await self.find_by_id(agent_id)
        if not agent or agent.status != "busy":
            return False
            
        agent.current_task_id = None
        agent.status = "ready"
        agent.last_active_at = datetime.utcnow()
        
        await self.ogm.update(agent)
        return True

    @with_error_handling()
    async def add_agent_to_group(self, agent_id: str, group_name: str) -> bool:
        """Add agent to group"""
        agent = await self.find_by_id(agent_id)
        if not agent:
            return False
            
        if group_name not in agent.group_names:
            agent.group_names.append(group_name)
            agent.updated_at = datetime.utcnow()
            await self.ogm.update(agent)
            
        return True

    @with_error_handling()
    async def remove_agent_from_group(self, agent_id: str, group_name: str) -> bool:
        """Remove agent from group"""
        agent = await self.find_by_id(agent_id)
        if not agent:
            return False
            
        if group_name in agent.group_names:
            agent.group_names.remove(group_name)
            agent.updated_at = datetime.utcnow()
            await self.ogm.update(agent)
            
        return True

    @with_cache(ttl=600)
    async def get_agent_status_distribution(self) -> Dict[str, int]:
        """Get distribution of agent statuses"""
        status_counts = {}
        statuses = ["ready", "busy", "offline"]
        
        for status in statuses:
            count = await self.count({"status": status})
            status_counts[status] = count
            
        return status_counts

    @with_cache(ttl=300)
    async def get_ready_agent_count(self, group: Optional[str] = None) -> int:
        """Get count of ready agents"""
        return await self.count({"status": "ready", "group_names": {"$contains": group}} if group else {"status": "ready"})


class StaffAgentRepository(BaseRepository[StaffAgent, str]):
    """Repository for StaffAgent entities"""
    
    def __init__(self, ogm: OGM = None, cache=None, enable_caching: bool = True):
        super().__init__(StaffAgent, ogm, cache, enable_caching)

    @with_error_handling()
    async def find_staff_by_department(self, department_code: str, status: Optional[str] = None) -> List[StaffAgent]:
        """Find staff by department"""
        # This would require relationship traversal - keep as raw Cypher for now
        query = """
        MATCH (s:StaffAgent)-[:BELONGS_TO]->(d:Department {code: $department_code})
        WHERE $status IS NULL OR s.status = $status
        RETURN s
        ORDER BY s.last_active_at DESC
        LIMIT $limit
        """
        
        async with neo4j_manager.get_session() as session:
            result = await session.run(query, {
                "department_code": department_code,
                "status": status,
                "limit": 50
            })
            records = []
            async for record in result:
                staff_data = dict(record["s"])
                records.append(StaffAgent(**staff_data))
            return records

    @with_cache(ttl=300)
    @with_error_handling()
    async def find_staff_on_shift(self, department: Optional[str] = None) -> List[StaffAgent]:
        """Find staff currently on shift"""
        filters = {"status": "ready"}
        # Add department filtering if provided
        # This would need relationship enhancement in OGM
        return await self.ogm.find_all(StaffAgent, filters=filters)

    @with_error_handling()
    async def add_skill(self, staff_id: str, skill_name: str, proficiency_level: str = "intermediate") -> bool:
        """Add skill to staff agent"""
        staff = await self.find_by_id(staff_id)
        if not staff:
            return False
            
        # This would need relationship management - raw Cypher fallback
        query = """
        MATCH (s:StaffAgent {ontology_id: $staff_id})
        MERGE (sk:Skill {name: $skill_name})
        MERGE (s)-[r:HAS_SKILL]->(sk)
        SET r.proficiency_level = $proficiency_level, r.certified_at = datetime()
        RETURN s, sk
        """
        
        async with neo4j_manager.get_session() as session:
            await session.run(query, {
                "staff_id": staff_id,
                "skill_name": skill_name,
                "proficiency_level": proficiency_level
            })
            return True

    @with_error_handling()
    async def complete_staff_task(self, staff_id: str, performance_data: Dict[str, Any]) -> bool:
        """Complete staff task with performance tracking"""
        staff = await self.find_by_id(staff_id)
        if not staff:
            return False
            
        staff.last_active_at = datetime.utcnow()
        staff.status = "ready"
        staff.performance_metrics.update(performance_data)
        staff.updated_at = datetime.utcnow()
        
        await self.ogm.update(staff)
        return True

    @with_cache(ttl=600)
    async def get_department_performance(self, department_code: str) -> Dict[str, Any]:
        """Get department performance metrics"""
        # Complex aggregation - keep as raw Cypher
        query = """
        MATCH (s:StaffAgent)-[:BELONGS_TO]->(d:Department {code: $department_code})
        RETURN 
            COUNT(s) as total_staff,
            COUNT(CASE WHEN s.status = 'ready' THEN 1 END) as available_staff,
            AVG(s.performance_metrics.efficiency_score) as avg_efficiency,
            d.code as department_code
        """
        
        async with neo4j_manager.get_session() as session:
            result = await session.run(query, {"department_code": department_code})
            record = await result.single()
            return dict(record) if record else {}


class GroupRepository(BaseRepository[Group, str]):
    """Repository for Group entities"""
    
    def __init__(self, ogm: OGM = None, cache=None, enable_caching: bool = True):
        super().__init__(Group, ogm, cache, enable_caching)


class DepartmentRepository(BaseRepository[Department, str]):
    """Repository for Department entities"""
    
    def __init__(self, ogm: OGM = None, cache=None, enable_caching: bool = True):
        super().__init__(Department, ogm, cache, enable_caching)


class SkillRepository(BaseRepository[Skill, str]):
    """Repository for Skill entities"""
    
    def __init__(self, ogm: OGM = None, cache=None, enable_caching: bool = True):
        super().__init__(Skill, ogm, cache, enable_caching)


# Repository Factory for Dependency Injection
class RepositoryFactory:
    """Factory for creating repository instances with dependency injection"""
    
    def __init__(self):
        self._ogm = None
        self._cache = None
        self._repositories = {}

    async def initialize(self):
        """Initialize OGM and cache connections"""
        try:
            driver = neo4j_manager._driver
            self._ogm = OGM(driver)
            
            # Initialize Redis cache if available
            # self._cache = await Redis.from_url(settings.REDIS_URL)
            
        except Exception as e:
            logger.error(f"Failed to initialize RepositoryFactory: {e}")
            raise

    def get_repository(self, repository_type: str) -> BaseRepository:
        """Get repository instance"""
        if repository_type not in self._repositories:
            if repository_type == "agent":
                self._repositories[repository_type] = AgentRepository(self._ogm, self._cache)
            elif repository_type == "staff_agent":
                self._repositories[repository_type] = StaffAgentRepository(self._ogm, self._cache)
            elif repository_type == "group":
                self._repositories[repository_type] = GroupRepository(self._ogm, self._cache)
            elif repository_type == "department":
                self._repositories[repository_type] = DepartmentRepository(self._ogm, self._cache)
            elif repository_type == "skill":
                self._repositories[repository_type] = SkillRepository(self._ogm, self._cache)
            else:
                raise ValueError(f"Unknown repository type: {repository_type}")
                
        return self._repositories[repository_type]

    def get_repository_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for all repositories"""
        metrics = {}
        for name, repo in self._repositories.items():
            metrics[name] = repo.get_performance_metrics()
        return metrics

    async def health_check(self) -> Dict[str, Any]:
        """Health check for repository system"""
        health = {
            "ogm_initialized": self._ogm is not None,
            "cache_initialized": self._cache is not None,
            "repositories_loaded": len(self._repositories),
            "database_connected": False
        }
        
        try:
            # Test database connection
            async with neo4j_manager.get_session() as session:
                await session.run("RETURN 1")
                health["database_connected"] = True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            
        return health


# Global repository factory instance
repository_factory = RepositoryFactory()

# Convenience functions
def get_agent_repository() -> AgentRepository:
    return repository_factory.get_repository("agent")

def get_staff_agent_repository() -> StaffAgentRepository:
    return repository_factory.get_repository("staff_agent")

def get_group_repository() -> GroupRepository:
    return repository_factory.get_repository("group")

def get_department_repository() -> DepartmentRepository:
    return repository_factory.get_repository("department")

def get_skill_repository() -> SkillRepository:
    return repository_factory.get_repository("skill")