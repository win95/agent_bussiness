# core/dependency_injection.py
"""
Dependency Injection Container for Hotel AI System
Provides centralized dependency management and service lifecycle
"""

import logging
from typing import Dict, Type, TypeVar, Callable, Any, Optional
from abc import ABC, abstractmethod
from enum import Enum
import asyncio
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

T = TypeVar('T')

class ServiceLifetime(Enum):
    """Service lifetime options"""
    SINGLETON = "singleton"
    TRANSIENT = "transient"
    SCOPED = "scoped"

class ServiceDescriptor:
    """Describes a service registration"""
    def __init__(
        self,
        interface: Type,
        implementation: Type,
        lifetime: ServiceLifetime = ServiceLifetime.TRANSIENT,
        factory: Optional[Callable] = None,
        instance: Optional[Any] = None
    ):
        self.interface = interface
        self.implementation = implementation
        self.lifetime = lifetime
        self.factory = factory
        self.instance = instance
        self.dependencies = []

class DIContainer:
    """Dependency Injection Container"""
    
    def __init__(self):
        self._services: Dict[Type, ServiceDescriptor] = {}
        self._singletons: Dict[Type, Any] = {}
        self._scoped_instances: Dict[Type, Any] = {}
        self._is_resolving = set()
    
    def register_singleton(self, interface: Type, implementation: Type) -> 'DIContainer':
        """Register a singleton service"""
        return self.register(interface, implementation, ServiceLifetime.SINGLETON)
    
    def register_transient(self, interface: Type, implementation: Type) -> 'DIContainer':
        """Register a transient service"""
        return self.register(interface, implementation, ServiceLifetime.TRANSIENT)
    
    def register_scoped(self, interface: Type, implementation: Type) -> 'DIContainer':
        """Register a scoped service"""
        return self.register(interface, implementation, ServiceLifetime.SCOPED)
    
    def register_instance(self, interface: Type, instance: Any) -> 'DIContainer':
        """Register a pre-created instance"""
        descriptor = ServiceDescriptor(
            interface=interface,
            implementation=type(instance),
            lifetime=ServiceLifetime.SINGLETON,
            instance=instance
        )
        self._services[interface] = descriptor
        self._singletons[interface] = instance
        return self
    
    def register_factory(self, interface: Type, factory: Callable) -> 'DIContainer':
        """Register a service with a factory function"""
        descriptor = ServiceDescriptor(
            interface=interface,
            implementation=None,
            lifetime=ServiceLifetime.TRANSIENT,
            factory=factory
        )
        self._services[interface] = descriptor
        return self
    
    def register(
        self,
        interface: Type,
        implementation: Type,
        lifetime: ServiceLifetime = ServiceLifetime.TRANSIENT
    ) -> 'DIContainer':
        """Register a service with the container"""
        
        # Detect dependencies via constructor inspection
        dependencies = self._get_dependencies(implementation)
        
        descriptor = ServiceDescriptor(
            interface=interface,
            implementation=implementation,
            lifetime=lifetime,
            dependencies=dependencies
        )
        self._services[interface] = descriptor
        logger.debug(f"Registered service: {interface.__name__} -> {implementation.__name__} ({lifetime.value})")
        return self
    
    def get(self, interface: Type[T]) -> T:
        """Resolve a service instance"""
        if interface in self._is_resolving:
            raise ValueError(f"Circular dependency detected for {interface.__name__}")
        
        if interface not in self._services:
            raise ValueError(f"Service {interface.__name__} is not registered")
        
        descriptor = self._services[interface]
        
        # Return existing instance for singletons
        if descriptor.lifetime == ServiceLifetime.SINGLETON:
            if interface in self._singletons:
                return self._singletons[interface]
            
            if descriptor.instance:
                self._singletons[interface] = descriptor.instance
                return descriptor.instance
        
        # Return scoped instance if available
        if descriptor.lifetime == ServiceLifetime.SCOPED and interface in self._scoped_instances:
            return self._scoped_instances[interface]
        
        # Create new instance
        self._is_resolving.add(interface)
        try:
            instance = self._create_instance(descriptor)
            
            # Store instance based on lifetime
            if descriptor.lifetime == ServiceLifetime.SINGLETON:
                self._singletons[interface] = instance
            elif descriptor.lifetime == ServiceLifetime.SCOPED:
                self._scoped_instances[interface] = instance
            
            return instance
        finally:
            self._is_resolving.remove(interface)
    
    def _create_instance(self, descriptor: ServiceDescriptor) -> Any:
        """Create an instance of a service"""
        if descriptor.factory:
            return descriptor.factory(self)
        
        if not descriptor.implementation:
            raise ValueError(f"No implementation or factory for {descriptor.interface.__name__}")
        
        # Resolve dependencies
        dependencies = {}
        for dep_interface in descriptor.dependencies:
            dependencies[dep_interface] = self.get(dep_interface)
        
        # Create instance
        return descriptor.implementation(**dependencies)
    
    def _get_dependencies(self, cls: Type) -> list:
        """Get constructor dependencies for a class"""
        import inspect
        
        try:
            sig = inspect.signature(cls.__init__)
            dependencies = []
            
            for param_name, param in sig.parameters.items():
                if param_name == 'self':
                    continue
                
                if param.annotation != inspect.Parameter.empty:
                    dependencies.append(param.annotation)
            
            return dependencies
        except Exception as e:
            logger.warning(f"Could not inspect dependencies for {cls.__name__}: {e}")
            return []
    
    @asynccontextmanager
    async def create_scope(self):
        """Create a new scope for scoped services"""
        old_scoped = self._scoped_instances.copy()
        self._scoped_instances = {}
        
        try:
            yield self
        finally:
            # Cleanup scoped instances
            for instance in self._scoped_instances.values():
                if hasattr(instance, 'close'):
                    try:
                        if asyncio.iscoroutinefunction(instance.close):
                            await instance.close()
                        else:
                            instance.close()
                    except Exception as e:
                        logger.error(f"Error closing scoped instance: {e}")
            
            self._scoped_instances = old_scoped
    
    def clear_scoped(self):
        """Clear all scoped instances"""
        for instance in self._scoped_instances.values():
            if hasattr(instance, 'close'):
                try:
                    instance.close()
                except Exception as e:
                    logger.error(f"Error closing scoped instance: {e}")
        self._scoped_instances.clear()
    
    def is_registered(self, interface: Type) -> bool:
        """Check if a service is registered"""
        return interface in self._services
    
    def get_registered_services(self) -> Dict[Type, ServiceDescriptor]:
        """Get all registered services"""
        return self._services.copy()

# Global container instance
container = DIContainer()

# Decorators for easy registration
def singleton(interface: Type):
    """Decorator to register a class as a singleton"""
    def decorator(cls: Type) -> Type:
        container.register_singleton(interface, cls)
        return cls
    return decorator

def transient(interface: Type):
    """Decorator to register a class as transient"""
    def decorator(cls: Type) -> Type:
        container.register_transient(interface, cls)
        return cls
    return decorator

def scoped(interface: Type):
    """Decorator to register a class as scoped"""
    def decorator(cls: Type) -> Type:
        container.register_scoped(interface, cls)
        return cls
    return decorator

# Service base classes
class BaseService(ABC):
    """Base class for all services"""
    
    def __init__(self, **kwargs):
        # Store resolved dependencies
        for name, value in kwargs.items():
            setattr(self, name, value)
    
    async def initialize(self) -> None:
        """Initialize the service"""
        pass
    
    async def cleanup(self) -> None:
        """Cleanup the service"""
        pass

class IRepository(ABC):
    """Base repository interface"""
    pass

class IService(ABC):
    """Base service interface"""
    pass

# Configuration for dependency injection
class DIConfig:
    """Configuration for dependency injection setup"""
    
    @staticmethod
    def configure_services(container: DIContainer) -> None:
        """Configure all services in the container"""
        from core.config import Settings
        from core.neo4j_db import Neo4jManager
        from core.redis_manager import RedisManager
        from tools.tool_registry import ToolRegistry
        
        # Register core services
        container.register_singleton(Settings, Settings)
        container.register_singleton(Neo4jManager, Neo4jManager)
        container.register_singleton(RedisManager, RedisManager)
        container.register_singleton(ToolRegistry, ToolRegistry)
        
        logger.info("Dependency injection container configured")