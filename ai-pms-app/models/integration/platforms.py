"""
Integration Platform Models
Consolidated from multiple locations
- integrations/models.py
- infrastructure/integrations/models.py
"""

from enum import Enum
from datetime import datetime
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field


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


class Integration(BaseModel):
    """Integration configuration - unified representation"""

    id: str
    platform: IntegrationPlatform
    name: str
    config: Dict[str, Any]
    status: IntegrationStatus = IntegrationStatus.ACTIVE
    webhook_secret: Optional[str] = None
    event_types: List[str] = Field(default_factory=list)
    filters: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WebhookLog(BaseModel):
    """Webhook event log - unified representation"""

    id: str
    integration_id: str
    event_type: str
    payload: Dict[str, Any]
    status: WebhookStatus
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MessageDelivery(BaseModel):
    """Message delivery tracking - unified representation"""

    id: str
    integration_id: str
    message_id: str
    external_id: str
    status: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


__all__ = ["Integration", "IntegrationPlatform", "IntegrationStatus", "WebhookLog", "WebhookStatus", "MessageDelivery"]
