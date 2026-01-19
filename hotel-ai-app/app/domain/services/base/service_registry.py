# app/services/base/service_registry.py
"""
ServiceRegistry - Centralized service registry for dependency injection and lifecycle management
Manages all business services with proper initialization and cleanup
"""

import logging
from typing import Dict, Any, Type, Optional, List
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
import asyncio

from app.services.pricing.pricing_service import PricingService
from app.services.reservations.reservation_service import ReservationService
from app.services.rooms.room_service import RoomService

# Import new operational efficiency services
from app.domain.services.staff_scheduling_service import StaffSchedulingService
from app.application.analytics.staff_performance_analytics import StaffPerformanceAnalytics
from app.infrastructure.business_tools.staff_optimization_tool import StaffOptimizationTool
from app.domain.services.inventory_management_service import InventoryManagementService
from app.application.analytics.cost_optimization_analytics import CostOptimizationAnalytics
from app.application.workflows.guest_processing_workflow import GuestProcessingWorkflow
from app.domain.services.dynamic_pricing_service import DynamicPricingService
from app.domain.services.department_coordination_service import DepartmentCoordinationService

logger = logging.getLogger(__name__)

class ServiceLifecycle(ABC):
    """Interface for service lifecycle management"""
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the service"""
        pass
    
    @abstractmethod
    async def cleanup(self) -> bool:
        """Cleanup service resources"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check service health"""
        pass

class ServiceRegistry:
    """Central registry for managing business services"""
    
    _instance: Optional['ServiceRegistry'] = None
    _services: Dict[str, Any] = {}
    _lifecycle_managers: Dict[str, ServiceLifecycle] = {}
    _initialization_order: List[str] = []
    
    def __new__(cls) -> 'ServiceRegistry':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._initialized = False
            self._lock = asyncio.Lock()
    
    async def initialize(self) -> bool:
        """Initialize all services in the correct order"""
        if self._initialized:
            return True
        
        async with self._lock:
            if self._initialized:
                return True
            
            logger.info("Initializing Service Registry...")
            
            try:
                # Define initialization order (dependencies first)
                self._initialization_order = [
                    # Core services (no dependencies)
                    'staff_scheduling',
                    'inventory_management', 
                    'dynamic_pricing',
                    'staff_performance_analytics',
                    'cost_optimization_analytics',
                    'department_coordination',
                    
                    # Services with dependencies
                    'staff_optimization_tool',      # Depends on staff_scheduling, staff_performance_analytics
                    'guest_processing_workflow',      # Depends on dynamic_pricing
                    'pricing',                       # Legacy service
                    'rooms',                         # Depends on pricing
                    'reservations'                   # Depends on pricing and rooms
                ]
                
                # Initialize services in order
                for service_name in self._initialization_order:
                    await self._initialize_service(service_name)
                
                self._initialized = True
                logger.info("Service Registry initialization completed")
                return True
                
            except Exception as e:
                logger.error(f"Service Registry initialization failed: {str(e)}")
                await self.cleanup()  # Cleanup any partially initialized services
                return False
    
    async def _initialize_service(self, service_name: str) -> None:
        """Initialize a specific service"""
        if service_name in self._services:
            return  # Already initialized
        
        logger.info(f"Initializing service: {service_name}")
        
        try:
            # Phase 1: Staff Management & Scheduling Services
            if service_name == 'staff_scheduling':
                from app.core.neo4j_db import Neo4jConnection
                from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
                neo4j = Neo4jConnection()
                analytics = AdvancedAnalyticsEngine()
                service = StaffSchedulingService(neo4j, analytics)
                
            elif service_name == 'staff_performance_analytics':
                from app.core.neo4j_db import Neo4jConnection
                from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
                neo4j = Neo4jConnection()
                analytics = AdvancedAnalyticsEngine()
                service = StaffPerformanceAnalytics(neo4j, analytics)
                
            elif service_name == 'staff_optimization_tool':
                from app.core.neo4j_db import Neo4jConnection
                neo4j = Neo4jConnection()
                service = StaffOptimizationTool(neo4j)
                # Inject dependencies after all services are initialized
                if 'staff_scheduling' in self._services:
                    service.set_dependencies(self._services['staff_scheduling'], self._services['staff_performance_analytics'])
                
            # Phase 2: Inventory & Resource Management Services
            elif service_name == 'inventory_management':
                from app.core.neo4j_db import Neo4jConnection
                from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
                neo4j = Neo4jConnection()
                analytics = AdvancedAnalyticsEngine()
                service = InventoryManagementService(neo4j, analytics)
                
            elif service_name == 'cost_optimization_analytics':
                from app.core.neo4j_db import Neo4jConnection
                from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
                neo4j = Neo4jConnection()
                analytics = AdvancedAnalyticsEngine()
                service = CostOptimizationAnalytics(neo4j, analytics)
                # Inject inventory service after initialization
                if 'inventory_management' in self._services:
                    service.set_inventory_service(self._services['inventory_management'])
                
            # Phase 3: Advanced Automation Workflows
            elif service_name == 'guest_processing_workflow':
                from app.core.neo4j_db import Neo4jConnection
                neo4j = Neo4jConnection()
                service = GuestProcessingWorkflow(neo4j)
                # Inject dependencies after initialization
                if hasattr(self, 'dispatcher') and hasattr(self, 'notification_tool'):
                    service.set_dependencies(self.dispatcher, self.notification_tool)
                
            elif service_name == 'dynamic_pricing':
                from app.core.neo4j_db import Neo4jConnection
                from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
                neo4j = Neo4jConnection()
                analytics = AdvancedAnalyticsEngine()
                service = DynamicPricingService(neo4j, analytics)
                
            # Phase 4: Cross-Departmental Coordination
            elif service_name == 'department_coordination':
                from app.core.neo4j_db import Neo4jConnection
                neo4j = Neo4jConnection()
                service = DepartmentCoordinationService(neo4j)
                # Inject notification tool after initialization
                if hasattr(self, 'notification_tool'):
                    service.set_notification_tool(self.notification_tool)
                
            # Legacy Services
            elif service_name == 'pricing':
                service = PricingService()
                
            elif service_name == 'rooms':
                pricing_service = self.get_service('pricing')
                service = RoomService(pricing_service)
                
            elif service_name == 'reservations':
                pricing_service = self.get_service('pricing')
                service = ReservationService(pricing_service)
                
            else:
                raise ValueError(f"Unknown service: {service_name}")
            
            # Test service health
            if hasattr(service, 'health_check'):
                health_ok = await service.health_check()
                if not health_ok:
                    logger.warning(f"Service {service_name} health check failed during initialization")
            
            self._services[service_name] = service
            
            # Add to lifecycle managers if it implements the interface
            if isinstance(service, ServiceLifecycle):
                self._lifecycle_managers[service_name] = service
            
            logger.info(f"Service {service_name} initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize service {service_name}: {str(e)}")
            raise
    
    def get_service(self, service_name: str) -> Any:
        """Get a service instance"""
        if service_name not in self._services:
            raise ValueError(f"Service '{service_name}' not initialized or not found")
        return self._services[service_name]
    
    async def get_pricing_service(self) -> PricingService:
        """Get pricing service instance"""
        return self.get_service('pricing')
    
    async def get_reservation_service(self) -> ReservationService:
        """Get reservation service instance"""
        return self.get_service('reservations')
    
    async def get_room_service(self) -> RoomService:
        """Get room service instance"""
        return self.get_service('rooms')
    
    # New Operational Efficiency Services
    async def get_staff_scheduling_service(self) -> StaffSchedulingService:
        """Get staff scheduling service instance"""
        return self.get_service('staff_scheduling')
    
    async def get_staff_performance_analytics(self) -> StaffPerformanceAnalytics:
        """Get staff performance analytics instance"""
        return self.get_service('staff_performance_analytics')
    
    async def get_staff_optimization_tool(self) -> StaffOptimizationTool:
        """Get staff optimization tool instance"""
        return self.get_service('staff_optimization_tool')
    
    async def get_inventory_management_service(self) -> InventoryManagementService:
        """Get inventory management service instance"""
        return self.get_service('inventory_management')
    
    async def get_cost_optimization_analytics(self) -> CostOptimizationAnalytics:
        """Get cost optimization analytics instance"""
        return self.get_service('cost_optimization_analytics')
    
    async def get_guest_processing_workflow(self) -> GuestProcessingWorkflow:
        """Get guest processing workflow instance"""
        return self.get_service('guest_processing_workflow')
    
    async def get_dynamic_pricing_service(self) -> DynamicPricingService:
        """Get dynamic pricing service instance"""
        return self.get_service('dynamic_pricing')
    
    async def get_department_coordination_service(self) -> DepartmentCoordinationService:
        """Get department coordination service instance"""
        return self.get_service('department_coordination')
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of all registered services"""
        if not self._initialized:
            return {"status": "not_initialized", "services": {}}
        
        service_health = {}
        overall_healthy = True
        
        for service_name, service in self._services.items():
            try:
                if hasattr(service, 'health_check'):
                    is_healthy = await service.health_check()
                    service_health[service_name] = {
                        "status": "healthy" if is_healthy else "unhealthy",
                        "checked_at": asyncio.get_event_loop().time()
                    }
                    if not is_healthy:
                        overall_healthy = False
                else:
                    service_health[service_name] = {
                        "status": "unknown",
                        "checked_at": asyncio.get_event_loop().time()
                    }
            except Exception as e:
                service_health[service_name] = {
                    "status": "error",
                    "error": str(e),
                    "checked_at": asyncio.get_event_loop().time()
                }
                overall_healthy = False
        
        return {
            "registry_status": "healthy" if overall_healthy else "unhealthy",
            "initialized": self._initialized,
            "services": service_health,
            "total_services": len(self._services)
        }
    
    async def get_service_metrics(self) -> Dict[str, Any]:
        """Get metrics from all services"""
        metrics = {}
        
        for service_name, service in self._services.items():
            try:
                if hasattr(service, 'get_service_metrics'):
                    service_metrics = await service.get_service_metrics()
                    metrics[service_name] = service_metrics
                else:
                    metrics[service_name] = {"status": "metrics_not_available"}
            except Exception as e:
                metrics[service_name] = {
                    "status": "error",
                    "error": str(e)
                }
        
        return {
            "timestamp": asyncio.get_event_loop().time(),
            "registry_initialized": self._initialized,
            "services": metrics
        }
    
    async def cleanup(self) -> bool:
        """Cleanup all registered services"""
        logger.info("Cleaning up Service Registry...")
        
        cleanup_success = True
        
        # Cleanup in reverse order of initialization
        for service_name in reversed(self._initialization_order):
            if service_name in self._lifecycle_managers:
                try:
                    logger.info(f"Cleaning up service: {service_name}")
                    success = await self._lifecycle_managers[service_name].cleanup()
                    if not success:
                        logger.warning(f"Service {service_name} cleanup failed")
                        cleanup_success = False
                except Exception as e:
                    logger.error(f"Error during cleanup of service {service_name}: {str(e)}")
                    cleanup_success = False
            elif service_name in self._services:
                # Try to cleanup service directly if it has cleanup method
                service = self._services[service_name]
                if hasattr(service, 'close'):
                    try:
                        await service.close()
                    except Exception as e:
                        logger.error(f"Error during cleanup of service {service_name}: {str(e)}")
                        cleanup_success = False
        
        # Clear all references
        self._services.clear()
        self._lifecycle_managers.clear()
        self._initialization_order.clear()
        self._initialized = False
        
        logger.info(f"Service Registry cleanup completed. Success: {cleanup_success}")
        return cleanup_success
    
    async def restart_service(self, service_name: str) -> bool:
        """Restart a specific service"""
        if service_name not in self._services:
            logger.error(f"Cannot restart service '{service_name}': not found")
            return False
        
        logger.info(f"Restarting service: {service_name}")
        
        try:
            # Cleanup existing service
            if service_name in self._lifecycle_managers:
                await self._lifecycle_managers[service_name].cleanup()
            elif hasattr(self._services[service_name], 'close'):
                await self._services[service_name].close()
            
            # Remove from registry
            del self._services[service_name]
            if service_name in self._lifecycle_managers:
                del self._lifecycle_managers[service_name]
            
            # Reinitialize
            await self._initialize_service(service_name)
            
            logger.info(f"Service {service_name} restarted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to restart service {service_name}: {str(e)}")
            return False
    
    def list_services(self) -> List[str]:
        """List all registered services"""
        return list(self._services.keys())
    
    def is_initialized(self) -> bool:
        """Check if the registry is initialized"""
        return self._initialized
    
    @asynccontextmanager
    async def get_service_context(self, service_name: str):
        """Get service with automatic cleanup context manager"""
        service = self.get_service(service_name)
        try:
            yield service
        finally:
            # Context cleanup if needed
            if hasattr(service, 'context_cleanup'):
                await service.context_cleanup()

# Global instance
service_registry = ServiceRegistry()

# Convenience functions for direct access
async def get_pricing_service() -> PricingService:
    """Get pricing service instance (convenience function)"""
    return await service_registry.get_pricing_service()

async def get_reservation_service() -> ReservationService:
    """Get reservation service instance (convenience function)"""
    return await service_registry.get_reservation_service()

async def get_room_service() -> RoomService:
    """Get room service instance (convenience function)"""
    return await service_registry.get_room_service()

# New Operational Efficiency Services Convenience Functions
async def get_staff_scheduling_service() -> StaffSchedulingService:
    """Get staff scheduling service instance (convenience function)"""
    return await service_registry.get_staff_scheduling_service()

async def get_staff_performance_analytics() -> StaffPerformanceAnalytics:
    """Get staff performance analytics instance (convenience function)"""
    return await service_registry.get_staff_performance_analytics()

async def get_staff_optimization_tool() -> StaffOptimizationTool:
    """Get staff optimization tool instance (convenience function)"""
    return await service_registry.get_staff_optimization_tool()

async def get_inventory_management_service() -> InventoryManagementService:
    """Get inventory management service instance (convenience function)"""
    return await service_registry.get_inventory_management_service()

async def get_cost_optimization_analytics() -> CostOptimizationAnalytics:
    """Get cost optimization analytics instance (convenience function)"""
    return await service_registry.get_cost_optimization_analytics()

async def get_guest_processing_workflow() -> GuestProcessingWorkflow:
    """Get guest processing workflow instance (convenience function)"""
    return await service_registry.get_guest_processing_workflow()

async def get_dynamic_pricing_service() -> DynamicPricingService:
    """Get dynamic pricing service instance (convenience function)"""
    return await service_registry.get_dynamic_pricing_service()

async def get_department_coordination_service() -> DepartmentCoordinationService:
    """Get department coordination service instance (convenience function)"""
    return await service_registry.get_department_coordination_service()

async def initialize_services() -> bool:
    """Initialize all services (convenience function)"""
    return await service_registry.initialize()

async def cleanup_services() -> bool:
    """Cleanup all services (convenience function)"""
    return await service_registry.cleanup()