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
from .core.guest import Guest
from .core.reservation import Reservation
from .core.room import Room

# API models
from .api.dynamic import DynamicRequest, OpenAIRequest, OpenAIResponse, ResumeRequest
from .api.integrations import IntegrationCreateRequest, MessageSendRequest, IntegrationUpdateRequest
from .api.knowledge_graph import SearchRequest, SearchResponse, RelationshipQuery, RelationshipResponse
from .api.graphiti_admin import IndexStatusRequest, DataLoadRequest, ExportRequest, HealthStatusResponse

# Integration models
from .integration.platforms import Integration, IntegrationPlatform, IntegrationStatus, WebhookStatus
from .integration.event_bus import Event, EventPriority, EventStatus, Saga, SagaStatus
from .integration.monitoring import Metric, Alert, AlertRule, MetricType, AlertSeverity
from .integration.service_mesh import ServiceInstance, ServiceConfig, LoadBalancingStrategy
from .integration.api_gateway import APIRoute

# Workflow models
from .workflow.dynamic_state import DynamicWorkflowState
from .workflow.dispatcher import InitialAnalysis
from .workflow.analyze_flow import FlowDecision

# Configuration models
from .configuration.graphiti import GraphitiConfig, HotelSearchConfigs
from .configuration.templates import MessageTemplatesConfig, WorkflowTasksConfig, PromptsConfig

# Analytics models
from .analytics.ml_models import MLModelConfig
from .analytics.operations import OperationsAnalytics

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