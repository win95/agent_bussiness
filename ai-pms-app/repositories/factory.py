# app/repositories/factory.py
"""
Repository factory for creating and managing repository instances
with dependency injection and configuration management.
"""

from typing import Dict, Any, Optional, Type, Union
import logging
from functools import lru_cache

from .base import BaseRepository
from .agent_repository import AgentRepository
from .staff_agent_repository import StaffAgentRepository
from .group_repository import GroupRepository
from .department_repository import DepartmentRepository
from .skill_repository import SkillRepository
from .testing import MockRepository, TestContainerManager

logger = logging.getLogger(__name__)


class RepositoryConfig:
    """Configuration for repository initialization"""
    
    def __init__(
        self,
        use_cache: bool = True,
        cache_ttl: int = 300,
        connection_pool_size: int = 10,
        enable_fallback: bool = True,
        enable_metrics: bool = True,
        testing_mode: bool = False
    ):
        self.use_cache = use_cache
        self.cache_ttl = cache_ttl
        self.connection_pool_size = connection_pool_size
        self.enable_fallback = enable_fallback
        self.enable_metrics = enable_metrics
        self.testing_mode = testing_mode


class RepositoryFactory:
    """
    Factory for creating repository instances with dependency injection
    and configuration management.
    """
    
    def __init__(self, config: Optional[RepositoryConfig] = None):
        self.config = config or RepositoryConfig()
        self._cache_instance: Optional[Any] = None
        self._repositories: Dict[str, BaseRepository] = {}
        self._test_container_manager = TestContainerManager()
        
        # Initialize cache if enabled
        if self.config.use_cache and not self.config.testing_mode:
            self._initialize_cache()
    
    def _initialize_cache(self):
        """Initialize cache instance (Redis, etc.)"""
        try:
            # This would initialize Redis or other cache
            # For now, set to None (will use in-memory caching in base repo)
            self._cache_instance = None
            logger.info("Cache initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize cache: {e}")
            self._cache_instance = None
    
    @lru_cache(maxsize=128)
    def get_repository(self, repository_type: str) -> BaseRepository:
        """
        Get repository instance by type with caching.
        
        Args:
            repository_type: Type of repository to get
            
        Returns:
            Repository instance
        """
        if repository_type in self._repositories:
            return self._repositories[repository_type]
        
        # Create new repository instance
        repository = self._create_repository(repository_type)
        self._repositories[repository_type] = repository
        
        return repository
    
    def _create_repository(self, repository_type: str) -> BaseRepository:
        """Create repository instance based on type"""
        
        if self.config.testing_mode:
            # Return mock repository for testing
            return self._create_mock_repository(repository_type)
        
        # Repository type mappings
        repository_mappings = {
            "agent": (AgentRepository, "models.domain.agent.Agent"),
            "staff_agent": (StaffAgentRepository, "models.domain.staff_agent.StaffAgent"),
            "group": (GroupRepository, "repositories.group_repository.Group"),
            "department": (DepartmentRepository, "repositories.department_repository.Department"),
            "skill": (SkillRepository, "repositories.skill_repository.Skill"),
        }
        
        if repository_type not in repository_mappings:
            raise ValueError(f"Unknown repository type: {repository_type}")
        
        repository_class, model_path = repository_mappings[repository_type]
        
        # Import model class
        try:
            module_path, class_name = model_path.rsplit('.', 1)
            module = __import__(module_path, fromlist=[class_name])
            model_class = getattr(module, class_name)
        except ImportError as e:
            logger.error(f"Failed to import model {model_path}: {e}")
            raise
        
        # Create repository instance
        return repository_class(
            cache=self._cache_instance,
            enable_caching=self.config.use_cache
        )
    
    def _create_mock_repository(self, repository_type: str) -> MockRepository:
        """Create mock repository for testing"""
        
        # Mock model classes for testing
        class MockModel:
            def __init__(self, **kwargs):
                for key, value in kwargs.items():
                    setattr(self, key, value)
                self.id = kwargs.get('id', 'mock_id')
            
            def model_dump(self):
                return {k: v for k, v in self.__dict__.items()}
        
        # Create mock repository
        mock_repo = MockRepository(MockModel)
        mock_repo._storage = {}  # Initialize empty storage
        
        return mock_repo
    
    async def create_test_repositories(self) -> Dict[str, MockRepository]:
        """
        Create mock repositories for testing.
        
        Returns:
            Dictionary of mock repositories
        """
        test_repositories = {}
        
        repository_types = ["agent", "staff_agent", "group", "department", "skill"]
        
        for repo_type in repository_types:
            test_repositories[repo_type] = self._create_mock_repository(repo_type)
        
        return test_repositories
    
    async def setup_test_environment(self) -> Dict[str, Any]:
        """
        Set up test environment with testcontainers.
        
        Returns:
            Test environment configuration
        """
        if not self.config.testing_mode:
            raise RuntimeError("Test environment setup requires testing_mode=True")
        
        try:
            # Start test containers
            neo4j_config = await self._test_container_manager.start_neo4j_container()
            redis_config = await self._test_container_manager.start_redis_container()
            
            return {
                "neo4j": neo4j_config,
                "redis": redis_config,
                "repositories": await self.create_test_repositories()
            }
        
        except Exception as e:
            logger.error(f"Failed to set up test environment: {e}")
            raise
    
    async def cleanup_test_environment(self):
        """Clean up test environment"""
        try:
            await self._test_container_manager.cleanup()
            self._repositories.clear()
            logger.info("Test environment cleaned up")
        except Exception as e:
            logger.error(f"Failed to clean up test environment: {e}")
    
    def get_repository_metrics(self) -> Dict[str, Any]:
        """
        Get metrics for all repositories.
        
        Returns:
            Dictionary of repository metrics
        """
        metrics = {}
        
        for repo_type, repository in self._repositories.items():
            if hasattr(repository, 'get_performance_metrics'):
                metrics[repo_type] = repository.get_performance_metrics()
        
        return metrics
    
    def reset_repository_metrics(self):
        """Reset metrics for all repositories"""
        for repository in self._repositories.values():
            if hasattr(repository, 'reset_metrics'):
                repository.reset_metrics()
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on repository factory.
        
        Returns:
            Health check results
        """
        health = {
            "status": "healthy",
            "issues": [],
            "repository_count": len(self._repositories),
            "cache_enabled": self.config.use_cache,
            "testing_mode": self.config.testing_mode
        }
        
        # Check cache health
        if self.config.use_cache and self._cache_instance is None:
            health["status"] = "degraded"
            health["issues"].append("Cache not initialized")
        
        # Check repository health
        for repo_type, repository in self._repositories.items():
            try:
                # Basic health check - try to get metrics
                if hasattr(repository, 'get_performance_metrics'):
                    repository.get_performance_metrics()
            except Exception as e:
                health["status"] = "unhealthy"
                health["issues"].append(f"Repository {repo_type} error: {e}")
        
        return health


# Global repository factory instance
repository_factory = RepositoryFactory()


# Convenience functions for getting repositories
def get_agent_repository() -> AgentRepository:
    """Get agent repository instance"""
    return repository_factory.get_repository("agent")


def get_staff_agent_repository() -> StaffAgentRepository:
    """Get staff agent repository instance"""
    return repository_factory.get_repository("staff_agent")


def get_group_repository() -> GroupRepository:
    """Get group repository instance"""
    return repository_factory.get_repository("group")


def get_department_repository() -> DepartmentRepository:
    """Get department repository instance"""
    return repository_factory.get_repository("department")


def get_skill_repository() -> SkillRepository:
    """Get skill repository instance"""
    return repository_factory.get_repository("skill")


# Testing utilities
async def create_test_factory() -> RepositoryFactory:
    """Create repository factory for testing"""
    test_config = RepositoryConfig(
        use_cache=False,
        testing_mode=True
    )
    return RepositoryFactory(test_config)


async def setup_integration_test() -> Dict[str, Any]:
    """Set up integration test environment"""
    test_config = RepositoryConfig(
        use_cache=True,
        testing_mode=False
    )
    factory = RepositoryFactory(test_config)
    return await factory.setup_test_environment()