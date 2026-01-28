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


class PropertyType(Enum):
    """Property type enumeration"""
    HOTEL = "hotel"
    APARTMENT = "apartment"
    CONDOMINIUM = "condominium"
    RESIDENTIAL_COMPLEX = "residential_complex"
    MIXED_USE = "mixed_use"


class UnitType(Enum):
    """Apartment unit type enumeration"""
    STUDIO = "studio"
    ONE_BEDROOM = "one_bedroom"
    TWO_BEDROOM = "two_bedroom"
    THREE_BEDROOM = "three_bedroom"
    FOUR_BEDROOM = "four_bedroom"
    PENTHOUSE = "penthouse"
    TOWNHOUSE = "townhouse"
    LOFT = "loft"


class LeaseStatus(Enum):
    """Lease status enumeration"""
    ACTIVE = "active"
    EXPIRED = "expired"
    PENDING = "pending"
    TERMINATED = "terminated"
    RENEWAL_PENDING = "renewal_pending"
    NOTICE_GIVEN = "notice_given"


class MaintenancePriority(Enum):
    """Maintenance request priority enumeration"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EMERGENCY = "emergency"


class TenantStatus(Enum):
    """Tenant status enumeration"""
    PROSPECTIVE = "prospective"
    APPROVED = "approved"
    ACTIVE = "active"
    VACATING = "vacating"
    FORMER = "former"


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
    
    @staticmethod
    def create_property_node(
        id: str,
        name: str,
        property_type: PropertyType,
        address: str,
        city: str,
        state: str,
        postal_code: str,
        total_units: int,
        amenities: List[str],
        year_built: Optional[int] = None,
        management_company: Optional[str] = None,
        contact_phone: Optional[str] = None,
        contact_email: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a Property node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["Property"],
            "properties": {
                "id": id,
                "name": name,
                "property_type": property_type.value,
                "address": address,
                "city": city,
                "state": state,
                "postal_code": postal_code,
                "total_units": total_units,
                "amenities": json.dumps(amenities),
                "year_built": year_built,
                "management_company": management_company,
                "contact_phone": contact_phone,
                "contact_email": contact_email,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_unit_node(
        id: str,
        property_id: str,
        unit_number: str,
        unit_type: UnitType,
        bedrooms: int,
        bathrooms: int,
        square_footage: float,
        base_rent: float,
        is_furnished: bool = False,
        floor_level: Optional[int] = None,
        max_occupants: int = 2,
        amenities: Optional[List[str]] = None,
        description: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a Unit node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["Unit"],
            "properties": {
                "id": id,
                "property_id": property_id,
                "unit_number": unit_number,
                "unit_type": unit_type.value,
                "bedrooms": bedrooms,
                "bathrooms": bathrooms,
                "square_footage": square_footage,
                "base_rent": base_rent,
                "is_furnished": is_furnished,
                "floor_level": floor_level,
                "max_occupants": max_occupants,
                "amenities": json.dumps(amenities or []),
                "description": description,
                "is_available": True,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_tenant_node(
        id: str,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        date_of_birth: str,
        emergency_contact_name: str,
        emergency_contact_phone: str,
        annual_income: Optional[float] = None,
        employer: Optional[str] = None,
        status: TenantStatus = TenantStatus.PROSPECTIVE,
        credit_score: Optional[int] = None,
        background_check_status: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a Tenant node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["Tenant"],
            "properties": {
                "id": id,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone,
                "date_of_birth": date_of_birth,
                "emergency_contact_name": emergency_contact_name,
                "emergency_contact_phone": emergency_contact_phone,
                "annual_income": annual_income,
                "employer": employer,
                "status": status.value,
                "credit_score": credit_score,
                "background_check_status": background_check_status,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_lease_node(
        id: str,
        unit_id: str,
        tenant_id: str,
        lease_start: datetime,
        lease_end: datetime,
        monthly_rent: float,
        security_deposit: float,
        status: LeaseStatus = LeaseStatus.PENDING,
        lease_type: str = "standard",
        renewal_option: bool = False,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a Lease node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["Lease"],
            "properties": {
                "id": id,
                "unit_id": unit_id,
                "tenant_id": tenant_id,
                "lease_start": lease_start.isoformat(),
                "lease_end": lease_end.isoformat(),
                "monthly_rent": monthly_rent,
                "security_deposit": security_deposit,
                "status": status.value,
                "lease_type": lease_type,
                "renewal_option": renewal_option,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat()
            }
        }
    
    @staticmethod
    def create_maintenance_request_node(
        id: str,
        unit_id: str,
        tenant_id: str,
        issue_type: str,
        description: str,
        priority: MaintenancePriority = MaintenancePriority.MEDIUM,
        assigned_agent_id: Optional[str] = None,
        status: str = "open",
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a MaintenanceRequest node dictionary"""
        now = datetime.utcnow()
        return {
            "labels": ["MaintenanceRequest"],
            "properties": {
                "id": id,
                "unit_id": unit_id,
                "tenant_id": tenant_id,
                "issue_type": issue_type,
                "description": description,
                "priority": priority.value,
                "assigned_agent_id": assigned_agent_id,
                "status": status,
                "created_at": created_at.isoformat() if created_at else now.isoformat(),
                "updated_at": updated_at.isoformat() if updated_at else now.isoformat()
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
    
    @staticmethod
    def create_property_has_units_relationship(property_id: str, unit_id: str) -> Dict[str, Any]:
        """Create a Property HAS_UNIT relationship"""
        return {
            "type": "HAS_UNIT",
            "start_node_labels": ["Property"],
            "start_node_property": "id",
            "start_node_value": property_id,
            "end_node_labels": ["Unit"],
            "end_node_property": "id",
            "end_node_value": unit_id,
            "properties": {
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_unit_current_lease_relationship(unit_id: str, lease_id: str) -> Dict[str, Any]:
        """Create a Unit CURRENT_LEASE relationship"""
        return {
            "type": "CURRENT_LEASE",
            "start_node_labels": ["Unit"],
            "start_node_property": "id",
            "start_node_value": unit_id,
            "end_node_labels": ["Lease"],
            "end_node_property": "id",
            "end_node_value": lease_id,
            "properties": {
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_lease_leased_to_relationship(lease_id: str, tenant_id: str) -> Dict[str, Any]:
        """Create a Lease LEASED_TO relationship"""
        return {
            "type": "LEASED_TO",
            "start_node_labels": ["Lease"],
            "start_node_property": "id",
            "start_node_value": lease_id,
            "end_node_labels": ["Tenant"],
            "end_node_property": "id",
            "end_node_value": tenant_id,
            "properties": {
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_unit_maintenance_request_relationship(unit_id: str, maintenance_id: str) -> Dict[str, Any]:
        """Create a Unit HAS_MAINTENANCE relationship"""
        return {
            "type": "HAS_MAINTENANCE",
            "start_node_labels": ["Unit"],
            "start_node_property": "id",
            "start_node_value": unit_id,
            "end_node_labels": ["MaintenanceRequest"],
            "end_node_property": "id",
            "end_node_value": maintenance_id,
            "properties": {
                "created_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_maintenance_assigned_to_relationship(maintenance_id: str, agent_id: str) -> Dict[str, Any]:
        """Create a MaintenanceRequest ASSIGNED_TO relationship"""
        return {
            "type": "ASSIGNED_TO",
            "start_node_labels": ["MaintenanceRequest"],
            "start_node_property": "id",
            "start_node_value": maintenance_id,
            "end_node_labels": ["Agent"],
            "end_node_property": "id",
            "end_node_value": agent_id,
            "properties": {
                "assigned_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_tenant_submitted_maintenance_relationship(tenant_id: str, maintenance_id: str) -> Dict[str, Any]:
        """Create a Tenant SUBMITTED relationship"""
        return {
            "type": "SUBMITTED",
            "start_node_labels": ["Tenant"],
            "start_node_property": "id",
            "start_node_value": tenant_id,
            "end_node_labels": ["MaintenanceRequest"],
            "end_node_property": "id",
            "end_node_value": maintenance_id,
            "properties": {
                "submitted_at": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def create_agent_manages_property_relationship(agent_id: str, property_id: str) -> Dict[str, Any]:
        """Create an Agent MANAGES_PROPERTY relationship"""
        return {
            "type": "MANAGES_PROPERTY",
            "start_node_labels": ["Agent"],
            "start_node_property": "id",
            "start_node_value": agent_id,
            "end_node_labels": ["Property"],
            "end_node_property": "id",
            "end_node_value": property_id,
            "properties": {
                "assigned_at": datetime.utcnow().isoformat()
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