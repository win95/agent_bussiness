"""
Unified Models Module for Hotel AI System
Central location for all Pydantic models, dataclasses, and type definitions.

This module consolidates scattered model files from multiple directories into a single,
well-organized structure that eliminates duplication and provides clear separation of concerns.

## 📁 Directory Structure
- core/           # Business domain models (Employee, Guest, Reservation, Room)
- api/            # API request/response models
- integration/     # Integration infrastructure models (events, service mesh, monitoring)
- workflow/        # Workflow and state management models
- configuration/   # System and component configuration models
- analytics/       # Analytics and machine learning models
"""

# Core business models
from .core.staff import Employee, Department, DepartmentType, EmploymentStatus
from .core.guest import Guest, GuestStatus, GuestType
from .core.room import Room, RoomStatus, RoomType

# API models
from .api.dynamic import (
    DynamicRequest, ResumeRequest,
    OpenAIMessage, OpenAIRequest, OpenAIChoice, OpenAIUsage, OpenAIResponse
)

# Integration models
# from .integration.platforms import (
#     Integration, IntegrationPlatform, IntegrationStatus, 
#     WebhookLog, WebhookStatus, MessageDelivery
# )

# Workflow models
from .workflow.dynamic_state import DynamicWorkflowState
from .workflow.dispatcher import InitialAnalysis, FlowDecision

# Configuration models
from .configuration.graphiti import (
    GraphitiConfig, HotelSearchConfigs,
    GuestSearchConfig, BookingSearchConfig, RoomSearchConfig
)
from .configuration.templates import (
    MessageTemplatesConfig, WorkflowTasksConfig, PromptsConfig
)

# Analytics models
from .analytics.ml_models import MLModelConfig, OperationsAnalytics

__all__ = [
    # Core models
    'Employee', 'Department', 'DepartmentType', 'EmploymentStatus',
    'Guest', 'Reservation', 'Room',
    
    # API models
    'DynamicRequest', 'OpenAIRequest', 'OpenAIResponse', 'ResumeRequest',
    'IntegrationCreateRequest', 'MessageSendRequest', 'IntegrationUpdateRequest',
    'SearchRequest', 'SearchResponse', 'RelationshipQuery', 'RelationshipResponse',
    'IndexStatusRequest', 'DataLoadRequest', 'ExportRequest', 'HealthStatusResponse',
    
    # Integration models
    'Integration', 'IntegrationPlatform', 'IntegrationStatus', 'WebhookStatus',
    'Event', 'EventPriority', 'EventStatus', 'Saga', 'SagaStatus',
    'Metric', 'Alert', 'AlertRule', 'MetricType', 'AlertSeverity',
    'ServiceInstance', 'ServiceConfig', 'LoadBalancingStrategy',
    'APIRoute',
    
    # Workflow models
    'DynamicWorkflowState', 'InitialAnalysis', 'FlowDecision',
    
    # Configuration models
    'GraphitiConfig', 'HotelSearchConfigs', 'MessageTemplatesConfig', 'WorkflowTasksConfig', 'PromptsConfig',
    
    # Analytics models
    'MLModelConfig', 'OperationsAnalytics',
]

# Version information
__version__ = "1.0.0"