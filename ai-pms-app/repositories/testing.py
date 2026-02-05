# app/repositories/testing.py
"""
Testing interface for repositories with mock support and test utilities.
"""

from typing import Dict, Any, List, Optional, Generic, TypeVar
from abc import ABC, abstractmethod
from datetime import datetime
import asyncio
from contextlib import asynccontextmanager

from .base import BaseRepository, RepositoryError

T = TypeVar('T')


class MockRepository(BaseRepository[T, str], ABC):
    """
    Mock repository for unit testing without database dependencies.
    """
    
    def __init__(self, model_class: type[T]):
        super().__init__(model_class, cache=None, enable_caching=False)
        self._storage: Dict[str, T] = {}
        self._relationships: Dict[str, List[Dict[str, Any]]] = {}
        self._query_count = 0
    
    @asynccontextmanager
    async def _get_session(self):
        """Mock session context"""
        yield self
    
    async def _execute_cypher_fallback(self, query: str, *args, **kwargs) -> Any:
        """Mock Cypher fallback"""
        self._query_count += 1
        return []
    
    async def find_by_id(self, entity_id: str) -> Optional[T]:
        """Mock find by ID"""
        self._query_count += 1
        return self._storage.get(entity_id)
    
    async def create(self, entity: T) -> T:
        """Mock create"""
        self._query_count += 1
        
        # Generate ID if not present
        if not hasattr(entity, 'id') or not entity.id:
            entity.id = f"mock_{datetime.utcnow().timestamp()}"
        
        self._storage[entity.id] = entity
        return entity
    
    async def update(self, entity_id: str, updates: Dict[str, Any]) -> Optional[T]:
        """Mock update"""
        self._query_count += 1
        
        if entity_id not in self._storage:
            return None
        
        entity = self._storage[entity_id]
        
        # Update entity fields
        for key, value in updates.items():
            if hasattr(entity, key):
                setattr(entity, key, value)
        
        self._storage[entity_id] = entity
        return entity
    
    async def delete(self, entity_id: str) -> bool:
        """Mock delete"""
        self._query_count += 1
        
        if entity_id in self._storage:
            del self._storage[entity_id]
            if entity_id in self._relationships:
                del self._relationships[entity_id]
            return True
        
        return False
    
    async def find_all(self, limit: Optional[int] = None, offset: Optional[int] = None, order_by: Optional[str] = None) -> List[T]:
        """Mock find all"""
        self._query_count += 1
        
        entities = list(self._storage.values())
        
        # Apply ordering
        if order_by and hasattr(self.model_class, order_by):
            entities.sort(key=lambda x: getattr(x, order_by, ''))
        
        # Apply pagination
        if offset:
            entities = entities[offset:]
        if limit:
            entities = entities[:limit]
        
        return entities
    
    async def find_by_criteria(self, criteria: Dict[str, Any], limit: Optional[int] = None) -> List[T]:
        """Mock find by criteria"""
        self._query_count += 1
        
        entities = []
        for entity in self._storage.values():
            match = True
            for key, value in criteria.items():
                if hasattr(entity, key) and getattr(entity, key) != value:
                    match = False
                    break
            if match:
                entities.append(entity)
        
        if limit:
            entities = entities[:limit]
        
        return entities
    
    async def create_relationship(
        self,
        from_entity_id: str,
        to_entity_id: str,
        relationship_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Mock create relationship"""
        self._query_count += 1
        
        if from_entity_id not in self._storage:
            return False
        
        if from_entity_id not in self._relationships:
            self._relationships[from_entity_id] = []
        
        self._relationships[from_entity_id].append({
            "to_entity_id": to_entity_id,
            "type": relationship_type,
            "properties": properties or {}
        })
        
        return True
    
    async def clear_all(self) -> None:
        """Clear all mock data"""
        self._storage.clear()
        self._relationships.clear()
        self._query_count = 0
    
    def get_mock_data(self) -> Dict[str, Any]:
        """Get all mock data for inspection"""
        return {
            "entities": {k: v.model_dump() if hasattr(v, 'model_dump') else v for k, v in self._storage.items()},
            "relationships": self._relationships,
            "query_count": self._query_count
        }


class RepositoryTestUtils:
    """
    Utilities for testing repositories with testcontainers and performance testing.
    """
    
    @staticmethod
    async def create_test_data(repository: BaseRepository, count: int = 10) -> List[str]:
        """
        Create test data for repository testing.
        
        Args:
            repository: Repository instance
            count: Number of test entities to create
            
        Returns:
            List of created entity IDs
        """
        entity_ids = []
        
        for i in range(count):
            # Create test entity based on repository type
            if hasattr(repository.model_class, '__name__'):
                model_name = repository.model_class.__name__.lower()
                
                if 'agent' in model_name:
                    from models.domain.agent import AgentCreate, AgentStatus
                    create_data = AgentCreate(
                        name=f"Test Agent {i}",
                        group_names=["test_group"],
                        permissions=["read", "write"]
                    )
                    agent = repository.model_class(
                        id=f"test_agent_{i}",
                        name=create_data.name,
                        group_names=create_data.group_names,
                        permissions=[p.value for p in create_data.permissions],
                        status=AgentStatus.OFFLINE
                    )
                    created = await repository.create(agent)
                    entity_ids.append(created.id)
                
                elif 'staff' in model_name:
                    from models.domain.staff_agent import StaffAgentCreate, Department, StaffRole
                    create_data = StaffAgentCreate(
                        employee_id=f"EMP{i:03d}",
                        first_name=f"Test",
                        last_name=f"Agent{i}",
                        email=f"test.agent{i}@example.com",
                        department=Department.FRONT_OFFICE,
                        role=StaffRole.AGENT
                    )
                    agent = repository.model_class(
                        id=f"test_staff_{i}",
                        employee_id=create_data.employee_id,
                        first_name=create_data.first_name,
                        last_name=create_data.last_name,
                        email=create_data.email,
                        department=create_data.department,
                        role=create_data.role
                    )
                    created = await repository.create(agent)
                    entity_ids.append(created.id)
        
        return entity_ids
    
    @staticmethod
    async def benchmark_repository(
        repository: BaseRepository,
        operation: str,
        iterations: int = 100
    ) -> Dict[str, Any]:
        """
        Benchmark repository operations for performance testing.
        
        Args:
            repository: Repository instance
            operation: Operation to benchmark
            iterations: Number of iterations
            
        Returns:
            Performance metrics
        """
        start_time = datetime.utcnow()
        
        if operation == "find_by_id":
            # Create test data first
            test_ids = await RepositoryTestUtils.create_test_data(repository, 10)
            
            # Benchmark find_by_id
            for i in range(iterations):
                test_id = test_ids[i % len(test_ids)]
                await repository.find_by_id(test_id)
        
        elif operation == "find_all":
            for _ in range(iterations):
                await repository.find_all(limit=10)
        
        elif operation == "create":
            from models.domain.agent import Agent, AgentStatus
            for i in range(iterations):
                agent = Agent(
                    id=f"benchmark_{i}",
                    name=f"Benchmark Agent {i}",
                    group_names=["test"],
                    permissions=["read"],
                    status=AgentStatus.OFFLINE
                )
                await repository.create(agent)
        
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()
        
        metrics = repository.get_performance_metrics()
        metrics.update({
            "benchmark_operation": operation,
            "iterations": iterations,
            "duration_seconds": duration,
            "operations_per_second": iterations / duration if duration > 0 else 0
        })
        
        return metrics
    
    @staticmethod
    async def validate_repository_integrity(repository: BaseRepository) -> Dict[str, Any]:
        """
        Validate repository data integrity.
        
        Args:
            repository: Repository instance
            
        Returns:
            Integrity validation results
        """
        results = {
            "valid": True,
            "issues": [],
            "entity_count": 0,
            "relationship_count": 0
        }
        
        try:
            # Count entities
            entities = await repository.find_all()
            results["entity_count"] = len(entities)
            
            # Validate each entity
            for entity in entities:
                try:
                    # Validate with Pydantic model
                    if hasattr(entity, 'model_validate'):
                        entity.model_validate(entity.model_dump())
                except Exception as e:
                    results["valid"] = False
                    results["issues"].append(f"Entity {entity.id} validation failed: {e}")
            
            # Check for required fields
            if hasattr(repository.model_class, '__annotations__'):
                required_fields = [
                    field for field, annotation in repository.model_class.__annotations__.items()
                    if not hasattr(annotation, '__origin__') or 
                       (hasattr(annotation, '__origin__') and annotation.__origin__ is not type(None))
                ]
                
                for entity in entities:
                    for field in required_fields:
                        if not hasattr(entity, field) or getattr(entity, field) is None:
                            results["valid"] = False
                            results["issues"].append(f"Entity {entity.id} missing required field: {field}")
        
        except Exception as e:
            results["valid"] = False
            results["issues"].append(f"Integrity validation failed: {e}")
        
        return results


class TestContainerManager:
    """
    Manager for testcontainers in integration testing.
    """
    
    def __init__(self):
        self._neo4j_container = None
        self._redis_container = None
    
    async def start_neo4j_container(self) -> Dict[str, str]:
        """
        Start Neo4j testcontainer for integration testing.
        
        Returns:
            Connection configuration
        """
        try:
            # This would use testcontainers library
            # For now, return mock configuration
            return {
                "uri": "bolt://localhost:7687",
                "username": "neo4j",
                "password": "test-password"
            }
        except Exception as e:
            raise RepositoryError(f"Failed to start Neo4j container: {e}")
    
    async def start_redis_container(self) -> Dict[str, str]:
        """
        Start Redis testcontainer for cache testing.
        
        Returns:
            Connection configuration
        """
        try:
            # This would use testcontainers library
            # For now, return mock configuration
            return {
                "host": "localhost",
                "port": 6379,
                "db": 0
            }
        except Exception as e:
            raise RepositoryError(f"Failed to start Redis container: {e}")
    
    async def cleanup(self):
        """Clean up test containers"""
        if self._neo4j_container:
            # Stop Neo4j container
            pass
        if self._redis_container:
            # Stop Redis container
            pass