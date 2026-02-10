# app/integrations/models.py
"""
Integration models and enums - simplified version for sample integrations
PostgreSQL database models removed - using Neo4j exclusively
"""

from enum import Enum
from typing import Dict, Any, Optional
from datetime import datetime


class IntegrationPlatform(str, Enum):
    """Integration platform types"""

    WHATSAPP = "whatsapp"
    SLACK = "slack"
    EMAIL = "email"
    WEBHOOK = "webhook"
    API = "api"


class IntegrationStatus(str, Enum):
    """Integration status types"""

    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    PENDING = "pending"


class WebhookStatus(str, Enum):
    """Webhook processing status"""

    SUCCESS = "success"
    FAILED = "failed"
    RETRY = "retry"
    PENDING = "pending"


# Simplified data classes for integration management
class Integration:
    """Integration configuration - in-memory representation"""

    def __init__(
        self,
        id: str,
        platform: IntegrationPlatform,
        name: str,
        config: Dict[str, Any],
        status: IntegrationStatus = IntegrationStatus.ACTIVE,
        created_at: Optional[datetime] = None,
    ):
        self.id = id
        self.platform = platform
        self.name = name
        self.config = config
        self.status = status
        self.created_at = created_at or datetime.utcnow()


class WebhookLog:
    """Webhook event log - in-memory representation"""

    def __init__(
        self,
        id: str,
        integration_id: str,
        event_type: str,
        payload: Dict[str, Any],
        status: WebhookStatus,
        created_at: Optional[datetime] = None,
    ):
        self.id = id
        self.integration_id = integration_id
        self.event_type = event_type
        self.payload = payload
        self.status = status
        self.created_at = created_at or datetime.utcnow()


class MessageDelivery:
    """Message delivery tracking - in-memory representation"""

    def __init__(
        self,
        id: str,
        integration_id: str,
        message_id: str,
        external_id: str,
        status: str,
        created_at: Optional[datetime] = None,
    ):
        self.id = id
        self.integration_id = integration_id
        self.message_id = message_id
        self.external_id = external_id
        self.status = status
        self.created_at = created_at or datetime.utcnow()


# Note: These are simplified in-memory models for sample integrations
# For production use, these would be stored in Neo4j with proper graph relationships
