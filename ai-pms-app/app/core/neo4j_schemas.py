# app/core/neo4j_schemas.py
"""
Neo4j node and relationship schemas for the Hotel AI system.
Replaces SQLAlchemy models with graph-based data structures.
"""

from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
import json


class AgentStatus(Enum):
    """Agent status enumeration"""
    READY = "ready"
    BUSY = "busy"
    OFFLINE = "offline"


class UserRole(Enum):
    """User role enumeration"""
    USER = "user"
    ADMIN = "admin"


class IntegrationPlatform(Enum):
    """Integration platform enumeration"""
    SLACK = "slack"
    WHATSAPP = "whatsapp"
    EMAIL = "email"
    TELEGRAM = "telegram"
    DISCORD = "discord"
    WEBHOOK = "webhook"


class IntegrationStatus(Enum):
    """Integration status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    PENDING = "pending"


class WebhookStatus(Enum):
    """Webhook delivery status enumeration"""
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    RETRY = "retry"


class NodeFactory:
    """Factory class for creating Neo4j node dictionaries"""
    
    @staticmethod
    def create_agent_node(
        id: str,
        erp_agent_id: str,
        erp_type: str,
        name: str,
        group_names: List[str],
        permissions: List[str],
        status: AgentStatus = AgentStatus.OFFLINE,
        current_task_id: Optional[str] = None,
        last_active_at: Optional[datetime] = None,
        last_sync_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create an Agent node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["Agent"],
            "properties": {
                "id": id,
                "erp_agent_id": erp_agent_id,
                "erp_type": erp_type,
                "name": name,
                "group_names": json.dumps(group_names),
                "permissions": json.dumps(permissions),
                "status": status.value,
                "current_task_id": current_task_id,
                "last_active_at": last_active_at.isoformat() if last_active_at else None,
                "last_sync_at": last_sync_at.isoformat() if last_sync_at else now.isoformat(),
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_user_node(
        id: str,
        user_id: str,
        username: Optional[str] = None,
        role: UserRole = UserRole.USER,
        is_active: bool = True,
        created_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a User node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["User"],
            "properties": {
                "id": id,
                "user_id": user_id,
                "username": username,
                "role": role.value,
                "is_active": is_active,
                "created_at": created_at.isoformat() if created_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_chat_node(
        id: str,
        user_id: str,
        question: Optional[str] = None,
        answer: Optional[str] = None,
        session_id: str = "default",
        extra_data: Optional[Dict[str, Any]] = None,
        created_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a Chat node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["Chat"],
            "properties": {
                "id": id,
                "user_id": user_id,
                "question": question,
                "answer": answer,
                "session_id": session_id,
                "extra_data": json.dumps(extra_data or {}),
                "created_at": created_at.isoformat() if created_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_integration_node(
        id: str,
        name: str,
        platform: IntegrationPlatform,
        status: IntegrationStatus = IntegrationStatus.PENDING,
        config: Optional[Dict[str, Any]] = None,
        webhook_secret: Optional[str] = None,
        webhook_url: Optional[str] = None,
        event_types: Optional[List[str]] = None,
        filters: Optional[Dict[str, Any]] = None,
        description: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        last_webhook_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create an Integration node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["Integration"],
            "properties": {
                "id": id,
                "name": name,
                "platform": platform.value,
                "status": status.value,
                "config": json.dumps(config or {}),
                "webhook_secret": webhook_secret,
                "webhook_url": webhook_url,
                "event_types": json.dumps(event_types or []),
                "filters": json.dumps(filters or {}),
                "description": description,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat(),
                "last_webhook_at": last_webhook_at.isoformat() if last_webhook_at else None
            }
        }
    
    @staticmethod
    def create_webhook_log_node(
        id: str,
        integration_id: str,
        direction: str,
        webhook_url: str,
        headers: Optional[Dict[str, Any]] = None,
        payload: Optional[Dict[str, Any]] = None,
        status: WebhookStatus = WebhookStatus.PENDING,
        event_type: Optional[str] = None,
        response_status_code: Optional[int] = None,
        response_body: Optional[str] = None,
        response_headers: Optional[Dict[str, Any]] = None,
        attempt_count: int = 1,
        next_retry_at: Optional[datetime] = None,
        delivered_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a WebhookLog node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["WebhookLog"],
            "properties": {
                "id": id,
                "integration_id": integration_id,
                "direction": direction,
                "webhook_url": webhook_url,
                "headers": json.dumps(headers or {}),
                "payload": json.dumps(payload or {}),
                "status": status.value,
                "event_type": event_type,
                "response_status_code": response_status_code,
                "response_body": response_body,
                "response_headers": json.dumps(response_headers or {}),
                "attempt_count": attempt_count,
                "next_retry_at": next_retry_at.isoformat() if next_retry_at else None,
                "delivered_at": delivered_at.isoformat() if delivered_at else None,
                "created_at": created_at.isoformat() if created_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_message_delivery_node(
        id: str,
        source_type: str,
        source_id: Optional[str],
        message_type: str,
        message_content: str,
        integration_id: str,
        external_recipient: str,
        external_message_id: Optional[str] = None,
        message_metadata: Optional[Dict[str, Any]] = None,
        status: WebhookStatus = WebhookStatus.PENDING,
        error_message: Optional[str] = None,
        created_at: Optional[datetime] = None,
        delivered_at: Optional[datetime] = None,
        acknowledged_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a MessageDelivery node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["MessageDelivery"],
            "properties": {
                "id": id,
                "source_type": source_type,
                "source_id": source_id,
                "message_type": message_type,
                "message_content": message_content,
                "integration_id": integration_id,
                "external_recipient": external_recipient,
                "external_message_id": external_message_id,
                "message_metadata": json.dumps(message_metadata or {}),
                "status": status.value,
                "error_message": error_message,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "delivered_at": delivered_at.isoformat() if delivered_at else None,
                "acknowledged_at": acknowledged_at.isoformat() if acknowledged_at else None
            }
        }


class RelationshipFactory:
    """Factory class for creating Neo4j relationship dictionaries"""
    
    @staticmethod
    def create_participates_in_relationship(user_id: str, chat_id: str, role: str = "participant") -> Dict[str, Any]:
        """Create a User participates in Chat relationship"""
        return {
            "type": "PARTICIPATES_IN",
            "start_node_labels": ["User"],
            "start_node_property": "id",
            "start_node_value": user_id,
            "end_node_labels": ["Chat"],
            "end_node_property": "id",
            "end_node_value": chat_id,
            "properties": {
                "role": role,
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_owns_chat_relationship(agent_id: str, chat_id: str) -> Dict[str, Any]:
        """Create an Agent owns Chat relationship"""
        return {
            "type": "OWNS_CHAT",
            "start_node_labels": ["Agent"],
            "start_node_property": "id",
            "start_node_value": agent_id,
            "end_node_labels": ["Chat"],
            "end_node_property": "id",
            "end_node_value": chat_id,
            "properties": {
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def creates_member_of_relationship(agent_id: str, group_name: str) -> Dict[str, Any]:
        """Create an Agent member of Group relationship"""
        return {
            "type": "MEMBER_OF",
            "start_node_labels": ["Agent"],
            "start_node_property": "id",
            "start_node_value": agent_id,
            "end_node_labels": ["Group"],
            "end_node_property": "name",
            "end_node_value": group_name,
            "properties": {
                "joined_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_generates_webhook_relationship(integration_id: str, webhook_id: str) -> Dict[str, Any]:
        """Create an Integration generates Webhook relationship"""
        return {
            "type": "GENERATES",
            "start_node_labels": ["Integration"],
            "start_node_property": "id",
            "start_node_value": integration_id,
            "end_node_labels": ["WebhookLog"],
            "end_node_property": "id",
            "end_node_value": webhook_id,
            "properties": {
                "generated_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_delivers_message_relationship(message_delivery_id: str, webhook_id: str) -> Dict[str, Any]:
        """Create a MessageDelivery delivers via Webhook relationship"""
        return {
            "type": "DELIVERED_VIA",
            "start_node_labels": ["MessageDelivery"],
            "start_node_property": "id",
            "start_node_value": message_delivery_id,
            "end_node_labels": ["WebhookLog"],
            "end_node_property": "id",
            "end_node_value": webhook_id,
            "properties": {
                "delivered_at": datetime.utcnow().isoformat()
            }
        }


# Utility functions for converting between Neo4j and application objects
def neo4j_node_to_dict(node) -> Dict[str, Any]:
    """Convert a Neo4j node to a dictionary"""
    return {
        "id": node.get("id"),
        "labels": list(node.labels),
        "properties": dict(node)
    }


def parse_json_field(field: str) -> Any:
    """Parse a JSON field from Neo4j"""
    if field is None or field == "":
        return None
    try:
        return json.loads(field)
    except (json.JSONDecodeError, TypeError):
        return field


def format_datetime_field(dt_str: Optional[str]) -> Optional[datetime]:
    """Format a datetime field from Neo4j"""
    if dt_str is None:
        return None
    try:
        return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return None