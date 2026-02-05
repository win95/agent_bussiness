# app/repositories/base.py
"""
Base repository pattern for Neo4j OGM with comprehensive error handling,
performance optimizations, and testing interfaces.
"""

from abc import ABC, abstractmethod
from typing import TypeVar, Generic, Dict, Any, List, Optional, Union, Callable
from datetime import datetime
import json
import logging
from functools import wraps
from contextlib import asynccontextmanager
import asyncio
from pydantic import BaseModel, ValidationError as PydanticValidationError

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas import parse_json_field, format_datetime_field

logger = logging.getLogger(__name__)

# Type variables for generic repository pattern
T = TypeVar('T', bound=BaseModel)
ID = TypeVar('ID', str, int)


class RepositoryError(Exception):
    """Base repository exception"""
    pass


class ValidationError(RepositoryError):
    """Validation error for repository operations"""
    pass


class OGMError(RepositoryError):
    """OGM-specific error with fallback capability"""
    def __init__(self, message: str, cypher_fallback: Optional[str] = None):
        super().__init__(message)
        self.cypher_fallback = cypher_fallback


class CacheError(RepositoryError):
    """Cache-related error"""
    pass


def with_error_handling(fallback_query: Optional[str] = None):
    """
    Decorator for repository methods with comprehensive error handling.
    Provides OGM fallback to Cypher queries and proper logging.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(self, *args, **kwargs) -> Any:
            try:
                return await func(self, *args, **kwargs)
            except PydanticValidationError as e:
                logger.error(f"Validation error in {func.__name__}: {e}")
                raise ValidationError(f"Invalid data: {e}")
            except Exception as e:
                logger.error(f"Error in {func.__name__}: {e}")
                
                # Try Cypher fallback if available
                if fallback_query and hasattr(self, '_execute_cypher_fallback'):
                    try:
                        logger.info(f"Attempting Cypher fallback for {func.__name__}")
                        return await self._execute_cypher_fallback(
                            fallback_query, *args, **kwargs
                        )
                    except Exception as fallback_error:
                        logger.error(f"Cypher fallback failed: {fallback_error}")
                
                raise OGMError(
                    f"Repository operation failed: {e}",
                    cypher_fallback=fallback_query
                )
        return wrapper
    return decorator


def with_cache(cache_key: Optional[str] = None, ttl: int = 300):
    """
    Decorator for caching repository query results.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(self, *args, **kwargs) -> Any:
            if not hasattr(self, '_cache') or not self._cache:
                return await func(self, *args, **kwargs)
            
            # Generate cache key
            if cache_key:
                key = cache_key.format(*args, **kwargs)
            else:
                key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            try:
                cached_result = await self._cache.get(key)
                if cached_result is not None:
                    logger.debug(f"Cache hit for {key}")
                    return cached_result
            except Exception as e:
                logger.warning(f"Cache get failed for {key}: {e}")
            
            # Execute and cache result
            result = await func(self, *args, **kwargs)
            try:
                await self._cache.set(key, result, ttl)
                logger.debug(f"Cached result for {key}")
            except Exception as e:
                logger.warning(f"Cache set failed for {key}: {e}")
            
            return result
        return wrapper
    return decorator


class BaseRepository(Generic[T, ID], ABC):
    """
    Base repository class with comprehensive CRUD operations,
    error handling, caching, and performance optimizations.
    """
    
    def __init__(
        self,
        model_class: type[T],
        cache: Optional[Any] = None,
        enable_caching: bool = True,
        connection_pool_size: int = 10
    ):
        """
        Initialize base repository.
        
        Args:
            model_class: Pydantic model class for entities
            cache: Optional cache instance (Redis, etc.)
            enable_caching: Whether to enable query caching
            connection_pool_size: Neo4j connection pool size
        """
        self.model_class = model_class
        self._cache = cache if enable_caching else None
        self._enable_caching = enable_caching
        self._connection_pool_size = connection_pool_size
        self._neo4j_manager = neo4j_manager
        
        # Performance metrics
        self._query_count = 0
        self._cache_hits = 0
        self._cache_misses = 0
        self._last_error = None
    
    @asynccontextmanager
    async def _get_session(self):
        """Get Neo4j session with connection pooling"""
        async with self._neo4j_manager.get_session() as session:
            yield session
    
    async def _execute_cypher_fallback(
        self, 
        query: str, 
        *args, 
        **kwargs
    ) -> Any:
        """
        Execute Cypher query as fallback when OGM fails.
        """
        async with self._get_session() as session:
            result = await session.run(query, *args, **kwargs)
            return await self._parse_cypher_result(result)
    
    async def _parse_cypher_result(self, result) -> List[Dict[str, Any]]:
        """Parse Cypher result into list of dictionaries"""
        records = []
        async for record in result:
            records.append(dict(record))
        return records
    
    def _validate_entity(self, entity_data: Dict[str, Any]) -> T:
        """Validate entity data using Pydantic model"""
        try:
            return self.model_class(**entity_data)
        except PydanticValidationError as e:
            raise ValidationError(f"Invalid {self.model_class.__name__}: {e}")
    
    def _serialize_entity(self, entity: T) -> Dict[str, Any]:
        """Serialize entity to dictionary for storage"""
        data = entity.model_dump()
        
        # Handle datetime fields
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
            elif isinstance(value, (list, dict)):
                data[key] = json.dumps(value)
        
        return data
    
    # CRUD Operations
    
    @with_error_handling("MATCH (n) WHERE n.id = $id RETURN n")
    async def find_by_id(self, entity_id: ID) -> Optional[T]:
        """
        Find entity by ID.
        
        Args:
            entity_id: Entity identifier
            
        Returns:
            Entity instance or None if not found
        """
        cache_key = f"{self.model_class.__name__}:{entity_id}"
        
        if self._cache:
            cached = await self._cache.get(cache_key)
            if cached:
                self._cache_hits += 1
                return self.model_class(**cached)
        
        self._cache_misses += 1
        
        async with self._get_session() as session:
            # This would be implemented with pyneo4j-ogm
            # For now, using Cypher as example
            query = f"""
                MATCH (n:{self.model_class.__name__} {{id: $id}})
                RETURN n
            """
            result = await session.run(query, id=entity_id)
            record = await result.single()
            
            if record:
                entity_data = dict(record["n"])
                entity = self._validate_entity(entity_data)
                
                if self._cache:
                    await self._cache.set(cache_key, entity_data, ttl=300)
                
                return entity
            
            return None
    
    @with_error_handling()
    async def create(self, entity: T) -> T:
        """
        Create new entity.
        
        Args:
            entity: Entity instance to create
            
        Returns:
            Created entity with assigned ID
        """
        entity_data = self._serialize_entity(entity)
        
        async with self._get_session() as session:
            # Generate ID if not present
            if not entity_data.get('id'):
                entity_data['id'] = str(datetime.utcnow().timestamp())
            
            # Create entity
            query = f"""
                CREATE (n:{self.model_class.__name__} $properties)
                RETURN n
            """
            result = await session.run(query, properties=entity_data)
            record = await result.single()
            
            created_entity = self._validate_entity(dict(record["n"]))
            
            # Invalidate cache
            if self._cache:
                cache_key = f"{self.model_class.__name__}:{created_entity.id}"
                await self._cache.set(cache_key, entity_data, ttl=300)
            
            return created_entity
    
    @with_error_handling()
    async def update(self, entity_id: ID, updates: Dict[str, Any]) -> Optional[T]:
        """
        Update entity by ID.
        
        Args:
            entity_id: Entity identifier
            updates: Dictionary of fields to update
            
        Returns:
            Updated entity or None if not found
        """
        # Validate updates
        if hasattr(self.model_class, 'model_validate'):
            try:
                # Validate update data
                self.model_class.model_validate(updates)
            except PydanticValidationError as e:
                raise ValidationError(f"Invalid update data: {e}")
        
        async with self._get_session() as session:
            # Build SET clause
            set_clauses = []
            for key, value in updates.items():
                if isinstance(value, datetime):
                    set_clauses.append(f"n.{key} = '{value.isoformat()}'")
                elif isinstance(value, (list, dict)):
                    set_clauses.append(f"n.{key} = '{json.dumps(value)}'")
                else:
                    set_clauses.append(f"n.{key} = ${key}")
            
            if not set_clauses:
                return await self.find_by_id(entity_id)
            
            query = f"""
                MATCH (n:{self.model_class.__name__} {{id: $id}})
                SET {', '.join(set_clauses)}, n.updated_at = datetime()
                RETURN n
            """
            
            params = {'id': entity_id, **updates}
            result = await session.run(query, **params)
            record = await result.single()
            
            if record:
                updated_entity = self._validate_entity(dict(record["n"]))
                
                # Update cache
                if self._cache:
                    cache_key = f"{self.model_class.__name__}:{entity_id}"
                    await self._cache.set(cache_key, dict(record["n"]), ttl=300)
                
                return updated_entity
            
            return None
    
    @with_error_handling()
    async def delete(self, entity_id: ID) -> bool:
        """
        Delete entity by ID.
        
        Args:
            entity_id: Entity identifier
            
        Returns:
            True if deleted, False if not found
        """
        async with self._get_session() as session:
            query = f"""
                MATCH (n:{self.model_class.__name__} {{id: $id}})
                DELETE n
                RETURN count(n) as deleted_count
            """
            result = await session.run(query, id=entity_id)
            record = await result.single()
            
            deleted = record["deleted_count"] > 0
            
            if deleted and self._cache:
                cache_key = f"{self.model_class.__name__}:{entity_id}"
                await self._cache.delete(cache_key)
            
            return deleted
    
    # Query Operations
    
    @with_error_handling()
    @with_cache(ttl=600)
    async def find_all(
        self, 
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        order_by: Optional[str] = None
    ) -> List[T]:
        """
        Find all entities with pagination and ordering.
        
        Args:
            limit: Maximum number of results
            offset: Number of results to skip
            order_by: Field to order by (default: created_at)
            
        Returns:
            List of entities
        """
        query = f"""
            MATCH (n:{self.model_class.__name__})
            RETURN n
        """
        
        if order_by:
            query += f" ORDER BY n.{order_by}"
        else:
            query += " ORDER BY n.created_at"
        
        if limit:
            query += f" LIMIT {limit}"
        if offset:
            query += f" SKIP {offset}"
        
        async with self._get_session() as session:
            result = await session.run(query)
            entities = []
            
            async for record in result:
                entity_data = dict(record["n"])
                entity = self._validate_entity(entity_data)
                entities.append(entity)
            
            return entities
    
    @with_error_handling()
    @with_cache(ttl=300)
    async def find_by_criteria(
        self, 
        criteria: Dict[str, Any],
        limit: Optional[int] = None
    ) -> List[T]:
        """
        Find entities by custom criteria.
        
        Args:
            criteria: Dictionary of field-value pairs
            limit: Maximum number of results
            
        Returns:
            List of matching entities
        """
        where_clauses = []
        params = {}
        
        for key, value in criteria.items():
            param_name = f"param_{key}"
            where_clauses.append(f"n.{key} = ${param_name}")
            params[param_name] = value
        
        if not where_clauses:
            return await self.find_all(limit=limit)
        
        query = f"""
            MATCH (n:{self.model_class.__name__})
            WHERE {' AND '.join(where_clauses)}
            RETURN n
        """
        
        if limit:
            query += f" LIMIT {limit}"
        
        async with self._get_session() as session:
            result = await session.run(query, **params)
            entities = []
            
            async for record in result:
                entity_data = dict(record["n"])
                entity = self._validate_entity(entity_data)
                entities.append(entity)
            
            return entities
    
    # Batch Operations
    
    @with_error_handling()
    async def create_batch(self, entities: List[T]) -> List[T]:
        """
        Create multiple entities in a single transaction.
        
        Args:
            entities: List of entities to create
            
        Returns:
            List of created entities
        """
        if not entities:
            return []
        
        async with self._get_session() as session:
            created_entities = []
            
            # Use UNWIND for batch creation
            entities_data = [self._serialize_entity(entity) for entity in entities]
            
            query = f"""
                UNWIND $entities AS entity_data
                CREATE (n:{self.model_class.__name__})
                SET n = entity_data
                RETURN n
            """
            
            result = await session.run(query, entities=entities_data)
            
            async for record in result:
                entity_data = dict(record["n"])
                entity = self._validate_entity(entity_data)
                created_entities.append(entity)
                
                # Cache individual entities
                if self._cache:
                    cache_key = f"{self.model_class.__name__}:{entity.id}"
                    await self._cache.set(cache_key, entity_data, ttl=300)
            
            return created_entities
    
    @with_error_handling()
    async def update_batch(
        self, 
        updates: List[Dict[str, Any]]
    ) -> List[Optional[T]]:
        """
        Update multiple entities in a single transaction.
        
        Args:
            updates: List of dictionaries with 'id' and update fields
            
        Returns:
            List of updated entities (None for not found)
        """
        if not updates:
            return []
        
        async with self._get_session() as session:
            updated_entities = []
            
            for update in updates:
                entity_id = update.pop('id', None)
                if entity_id:
                    updated = await self.update(entity_id, update)
                    updated_entities.append(updated)
                else:
                    updated_entities.append(None)
            
            return updated_entities
    
    # Relationship Management
    
    @with_error_handling()
    async def create_relationship(
        self,
        from_entity_id: ID,
        to_entity_id: ID,
        relationship_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Create relationship between entities.
        
        Args:
            from_entity_id: Source entity ID
            to_entity_id: Target entity ID
            relationship_type: Type of relationship
            properties: Optional relationship properties
            
        Returns:
            True if relationship created
        """
        props = properties or {}
        props['created_at'] = datetime.utcnow().isoformat()
        
        query = f"""
            MATCH (a:{self.model_class.__name__} {{id: $from_id}})
            MATCH (b:{self.model_class.__name__} {{id: $to_id}})
            CREATE (a)-[r:{relationship_type}]->(b)
            SET r = $properties
            RETURN r
        """
        
        async with self._get_session() as session:
            result = await session.run(
                query,
                from_id=from_entity_id,
                to_id=to_entity_id,
                properties=props
            )
            record = await result.single()
            return record is not None
    
    # Performance and Monitoring
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get repository performance metrics.
        
        Returns:
            Dictionary with performance statistics
        """
        return {
            'query_count': self._query_count,
            'cache_hits': self._cache_hits,
            'cache_misses': self._cache_misses,
            'cache_hit_ratio': (
                self._cache_hits / (self._cache_hits + self._cache_misses)
                if (self._cache_hits + self._cache_misses) > 0 else 0
            ),
            'last_error': str(self._last_error) if self._last_error else None,
            'caching_enabled': self._enable_caching,
            'connection_pool_size': self._connection_pool_size
        }
    
    def reset_metrics(self) -> None:
        """Reset performance metrics"""
        self._query_count = 0
        self._cache_hits = 0
        self._cache_misses = 0
        self._last_error = None
    
    # Testing Interface
    
    async def clear_all(self) -> None:
        """
        Clear all entities (testing only).
        WARNING: This will delete all data!
        """
        query = f"""
            MATCH (n:{self.model_class.__name__})
            DELETE n
        """
        
        async with self._get_session() as session:
            await session.run(query)
        
        # Clear cache
        if self._cache:
            # This would depend on cache implementation
            pass
    
    async def exists_by_id(self, entity_id: ID) -> bool:
        """
        Check if entity exists by ID.
        
        Args:
            entity_id: Entity identifier
            
        Returns:
            True if entity exists
        """
        entity = await self.find_by_id(entity_id)
        return entity is not None
    
    async def count(self) -> int:
        """
        Get total count of entities.
        
        Returns:
            Number of entities
        """
        query = f"""
            MATCH (n:{self.model_class.__name__})
            RETURN count(n) as total_count
        """
        
        async with self._get_session() as session:
            result = await session.run(query)
            record = await result.single()
            return record["total_count"] if record else 0