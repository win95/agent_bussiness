"""
Integration Module

Comprehensive integration system with API Gateway, Service Mesh, Event Bus, and Monitoring.
"""

from .api_gateway import api_gateway, APIGateway, ServiceRegistry, RateLimiter, CircuitBreaker
from .service_mesh import (
    service_mesh,
    ServiceMesh,
    ServiceInstance,
    ServiceConfig,
    LoadBalancer,
    LoadBalancingStrategy,
    initialize_default_services,
)
from .enhanced_event_bus import (
    enhanced_event_bus,
    EnhancedEventBus,
    Event,
    EventPriority,
    EventStatus,
    Saga,
    SagaStep,
    SagaStatus,
    EventRouter,
    EventStore,
)
from .event_sourcing import (
    event_store,
    command_bus,
    query_bus,
    event_projector,
    AggregateRoot,
    DomainEvent,
    Command,
    Query,
    EventStore,
    CommandBus,
    QueryBus,
)
from .aggregates import StaffMemberAggregate, TaskAggregate, StaffStatus, TaskStatus, TaskPriority
from .command_query_handlers import (
    StaffCommandHandler,
    TaskCommandHandler,
    StaffQueryHandler,
    TaskQueryHandler,
    CommandHandler,
    QueryHandler,
    HandlerFactory,
)
from .distributed_transactions import SagaOrchestrator, SagaOrchestration, SagaStep, SagaState, get_saga_orchestrator
from .event_replay import (
    snapshot_manager,
    event_replayer,
    get_event_replayer,
    SnapshotManager,
    EventReplayer,
    SnapshotConfig,
    ReplayRequest,
)
from .router import (
    IntegrationRouter,
    create_integration_router,
    get_integration_router,
    get_integration_router_dependency,
)
from .routes import integration_router as integration_routes
from .monitoring import (
    performance_monitor,
    PerformanceMonitor,
    MetricsCollector,
    AlertManager,
    Metric,
    Alert,
    AlertRule,
    MetricType,
    AlertSeverity,
)

__all__ = [
    # API Gateway
    "api_gateway",
    "APIGateway",
    "ServiceRegistry",
    "RateLimiter",
    "CircuitBreaker",
    # Service Mesh
    "service_mesh",
    "ServiceMesh",
    "ServiceInstance",
    "ServiceConfig",
    "LoadBalancer",
    "LoadBalancingStrategy",
    "initialize_default_services",
    # Enhanced Event Bus
    "enhanced_event_bus",
    "EnhancedEventBus",
    "Event",
    "EventPriority",
    "EventStatus",
    "Saga",
    "SagaStep",
    "SagaStatus",
    "EventRouter",
    "EventStore",
    # Event Sourcing & CQRS
    "event_store",
    "command_bus",
    "query_bus",
    "event_projector",
    "AggregateRoot",
    "DomainEvent",
    "Command",
    "Query",
    "EventStore",
    "CommandBus",
    "QueryBus",
    # Domain Aggregates
    "StaffMemberAggregate",
    "TaskAggregate",
    "StaffStatus",
    "TaskStatus",
    "TaskPriority",
    # Command & Query Handlers
    "StaffCommandHandler",
    "TaskCommandHandler",
    "StaffQueryHandler",
    "TaskQueryHandler",
    "CommandHandler",
    "QueryHandler",
    "HandlerFactory",
    # Distributed Transactions
    "SagaOrchestrator",
    "SagaOrchestration",
    "SagaStep",
    "SagaState",
    "get_saga_orchestrator",
    # Event Replay & Snapshots
    "snapshot_manager",
    "event_replayer",
    "get_event_replayer",
    "SnapshotManager",
    "EventReplayer",
    "SnapshotConfig",
    "ReplayRequest",
    # Integration Router
    "IntegrationRouter",
    "create_integration_router",
    "get_integration_router",
    "get_integration_router_dependency",
    "integration_routes",
    # Monitoring
    "performance_monitor",
    "PerformanceMonitor",
    "MetricsCollector",
    "AlertManager",
    "Metric",
    "Alert",
    "AlertRule",
    "MetricType",
    "AlertSeverity",
]

# Module version
__version__ = "1.0.0"


# Module initialization
async def initialize_integration():
    """Initialize all integration components."""
    global integration_router

    # Start service mesh
    await service_mesh.start()

    # Start enhanced event bus
    await enhanced_event_bus.start()

    # Start performance monitoring
    await performance_monitor.start()

    # Initialize CQRS components
    handler_factory = HandlerFactory(event_store)

    # Register command handlers
    command_bus.register_handler("create_staff_member", handler_factory.get_command_handler("create_staff_member"))
    command_bus.register_handler("update_staff_member", handler_factory.get_command_handler("update_staff_member"))
    command_bus.register_handler("change_staff_status", handler_factory.get_command_handler("change_staff_status"))
    command_bus.register_handler("record_performance", handler_factory.get_command_handler("record_performance"))
    command_bus.register_handler("create_task", handler_factory.get_command_handler("create_task"))
    command_bus.register_handler("assign_task", handler_factory.get_command_handler("assign_task"))
    command_bus.register_handler("change_task_status", handler_factory.get_command_handler("change_task_status"))

    # Register query handlers
    query_bus.register_handler("get_staff_member", handler_factory.get_query_handler("get_staff_member"))
    query_bus.register_handler("list_staff_members", handler_factory.get_query_handler("list_staff_members"))
    query_bus.register_handler("get_staff_performance", handler_factory.get_query_handler("get_staff_performance"))
    query_bus.register_handler("get_task", handler_factory.get_query_handler("get_task"))
    query_bus.register_handler("list_tasks", handler_factory.get_query_handler("list_tasks"))
    query_bus.register_handler("get_staff_tasks", handler_factory.get_query_handler("get_staff_tasks"))

    # Initialize integration router
    integration_router = await create_integration_router()

    # Initialize default services
    await initialize_default_services()

    # Initialize saga orchestrator
    await get_saga_orchestrator()

    # Initialize event replayer
    await get_event_replayer()

    print("Integration system initialized successfully")


async def shutdown_integration():
    """Shutdown all integration components."""
    # Stop performance monitoring
    await performance_monitor.stop()

    # Stop enhanced event bus
    await enhanced_event_bus.stop()

    # Stop service mesh
    await service_mesh.stop()

    print("Integration system shutdown completed")


# Integration status
def get_integration_status() -> dict:
    """Get overall integration status."""
    return {
        "api_gateway": {
            "status": "running",
            "routes": len(api_gateway.routes),
            "services": len(api_gateway.service_registry.services),
        },
        "service_mesh": {
            "status": "running" if service_mesh.session and not service_mesh.session.closed else "stopped",
            "services": len(service_mesh.instances),
        },
        "event_bus": {
            "status": "running" if enhanced_event_bus.running else "stopped",
            "events_processed": enhanced_event_bus.metrics["events_processed"],
        },
        "event_sourcing": {
            "status": "running",
            "event_store_size": len(event_store.events),
            "command_handlers": len(command_bus.handlers),
            "query_handlers": len(query_bus.handlers),
        },
        "distributed_transactions": {
            "status": "running" if saga_orchestrator else "stopped",
            "active_sagas": len(saga_orchestrator.get_active_sagas()) if saga_orchestrator else 0,
        },
        "event_replay": {
            "status": "available",
            "snapshots": len(snapshot_manager.snapshots),
            "active_replays": len(event_replayer.get_active_replays()) if event_replayer else 0,
        },
        "monitoring": {
            "status": "running" if performance_monitor.running else "stopped",
            "active_alerts": len(performance_monitor.alert_manager.get_active_alerts()),
        },
    }
