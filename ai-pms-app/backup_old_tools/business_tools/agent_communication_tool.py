"""
Agent Communication Tool

Provides secure messaging and collaboration features for agent teams,
including group messaging, announcements, and communication policies.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field, validator

from app.agents.database import AIAgent
from app.core.neo4j_db import neo4j_manager
from core.langchain_compat import tool, warn_if_unavailable

logger = logging.getLogger(__name__)

class MessageType(str, Enum):
    """Types of agent messages"""
    DIRECT = "direct"
    BROADCAST = "broadcast"
    GROUP = "group"
    ANNOUNCEMENT = "announcement"
    ALERT = "alert"
    STATUS_UPDATE = "status_update"

class MessagePriority(str, Enum):
    """Message priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

class MessageStatus(str, Enum):
    """Message delivery status"""
    DRAFT = "draft"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
    ARCHIVED = "archived"

class AgentMessage(BaseModel):
    """Agent communication message structure"""
    message_id: str
    sender_id: str
    recipient_id: Optional[str] = None  # None for broadcast/group messages
    group_id: Optional[str] = None     # For group messages
    message_type: MessageType
    priority: MessagePriority
    subject: Optional[str] = None
    content: str
    metadata: Optional[Dict[str, Any]] = None
    status: MessageStatus = MessageStatus.DRAFT
    created_at: datetime = Field(default_factory=datetime.utcnow)
    sent_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    reply_to: Optional[str] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    
    @validator('expires_at')
    def validate_expiry(cls, v, values):
        if v and 'created_at' in values and v <= values['created_at']:
            raise ValueError('Expiry time must be after creation time')
        return v

class CommunicationGroup(BaseModel):
    """Communication group structure"""
    group_id: str
    group_name: str
    description: Optional[str] = None
    member_ids: List[str]
    admin_ids: List[str]
    group_type: str = "custom"  # custom, department, role, project
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str
    last_activity: Optional[datetime] = None

class CommunicationPolicy(BaseModel):
    """Communication policy configuration"""
    policy_id: str
    policy_name: str
    description: str
    agent_groups: List[str]  # Groups this policy applies to
    allowed_message_types: List[MessageType]
    max_priority: MessagePriority
    require_approval: bool = False
    approval_required_for: List[MessageType] = []
    retention_days: int = 90
    rate_limit: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True

class AgentCommunicationTool:
    """Advanced agent communication and collaboration tool"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def send_message(
        self,
        sender_id: str,
        message_type: MessageType,
        content: str,
        recipient_id: Optional[str] = None,
        group_id: Optional[str] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        subject: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        expires_at: Optional[datetime] = None
    ) -> AgentMessage:
        """Send a message between agents or to groups"""
        
        # Validate message parameters
        self._validate_message_params(
            sender_id, message_type, recipient_id, group_id, content
        )
        
        # Check communication policies
        await self._check_communication_policies(
            sender_id, message_type, recipient_id, group_id, priority
        )
        
        # Create message
        message_id = f"msg_{int(datetime.utcnow().timestamp())}_{sender_id}"
        message = AgentMessage(
            message_id=message_id,
            sender_id=sender_id,
            recipient_id=recipient_id,
            group_id=group_id,
            message_type=message_type,
            priority=priority,
            subject=subject,
            content=content,
            metadata=metadata,
            status=MessageStatus.SENT,
            sent_at=datetime.utcnow(),
            expires_at=expires_at
        )
        
        # Store message in Neo4j
        await self._store_message(message)
        
        # Send notifications if urgent/high priority
        if priority in [MessagePriority.HIGH, MessagePriority.URGENT]:
            await self._send_priority_notifications(message)
        
        # Update group activity if group message
        if group_id:
            await self._update_group_activity(group_id)
        
        self.logger.info(
            f"Message sent: {message_id} from {sender_id} to {recipient_id or group_id}"
        )
        
        return message
    
    def _validate_message_params(
        self,
        sender_id: str,
        message_type: MessageType,
        recipient_id: Optional[str],
        group_id: Optional[str],
        content: str
    ):
        """Validate message parameters"""
        
        if not sender_id or not sender_id.strip():
            raise ValueError("Sender ID is required")
        
        if not content or not content.strip():
            raise ValueError("Message content is required")
        
        # Validate recipient logic
        if message_type == MessageType.DIRECT and not recipient_id:
            raise ValueError("Direct messages require a recipient")
        
        if message_type in [MessageType.GROUP, MessageType.BROADCAST] and not group_id:
            raise ValueError("Group/broadcast messages require a group ID")
        
        if recipient_id and group_id:
            raise ValueError("Cannot specify both recipient_id and group_id")
    
    async def _check_communication_policies(
        self,
        sender_id: str,
        message_type: MessageType,
        recipient_id: Optional[str],
        group_id: Optional[str],
        priority: MessagePriority
    ):
        """Check if message complies with communication policies"""
        
        async with neo4j_manager.get_session() as session:
            # Get sender's groups and roles
            sender_query = """
                MATCH (a:Agent {id: $sender_id})-[:MEMBER_OF]->(g:Group)
                RETURN collect(g.id) as groups
            """
            result = await session.run(sender_query, sender_id=sender_id)
            data = await result.single()
            sender_groups = data['groups'] if data else []
            
            # Get applicable policies
            policies_query = """
                MATCH (p:Policy {is_active: true})
                WHERE any(group IN p.agent_groups WHERE group IN $sender_groups)
                RETURN p
            """
            result = await session.run(policies_query, sender_groups=sender_groups)
            
            async for record in result:
                policy = record['p']
                
                # Check if message type is allowed
                if message_type not in policy.get('allowed_message_types', []):
                    raise ValueError(f"Message type {message_type} not allowed by policy {policy['policy_name']}")
                
                # Check priority limits
                policy_max_priority = policy.get('max_priority', 'normal')
                priority_order = {'low': 0, 'normal': 1, 'high': 2, 'urgent': 3}
                if priority_order[priority.value] > priority_order[policy_max_priority]:
                    raise ValueError(f"Priority {priority} exceeds maximum allowed by policy")
                
                # Check if approval required
                if policy.get('require_approval', False) and message_type in policy.get('approval_required_for', []):
                    # For now, auto-approve high-priority messages
                    if priority != MessagePriority.URGENT:
                        await self._request_message_approval(sender_id, message_type, policy['policy_id'])
    
    async def _store_message(self, message: AgentMessage):
        """Store message in Neo4j database"""
        
        async with neo4j_manager.get_session() as session:
            query = """
                CREATE (m:Message {
                    id: $message_id,
                    sender_id: $sender_id,
                    recipient_id: $recipient_id,
                    group_id: $group_id,
                    message_type: $message_type,
                    priority: $priority,
                    subject: $subject,
                    content: $content,
                    metadata: $metadata,
                    status: $status,
                    created_at: datetime($created_at),
                    sent_at: datetime($sent_at),
                    read_at: $read_at,
                    expires_at: $expires_at,
                    reply_to: $reply_to,
                    attachments: $attachments
                })
            """
            
            await session.run(query, **message.model_dump(exclude_none=True))
            
            # Create relationships
            if message.recipient_id:
                # Direct message relationship
                await session.run("""
                    MATCH (s:Agent {id: $sender_id}), (r:Agent {id: $recipient_id}), (m:Message {id: $message_id})
                    CREATE (s)-[:SENT]->(m)-[:RECEIVED_BY]->(r)
                """, sender_id=message.sender_id, recipient_id=message.recipient_id, message_id=message.message_id)
            
            if message.group_id:
                # Group message relationship
                await session.run("""
                    MATCH (g:Group {id: $group_id}), (m:Message {id: $message_id})
                    CREATE (m)-[:SENT_TO_GROUP]->(g)
                """, group_id=message.group_id, message_id=message.message_id)
    
    async def _send_priority_notifications(self, message: AgentMessage):
        """Send notifications for high/urgent priority messages"""
        
        # This would integrate with the notification service
        # For now, we'll just log it
        self.logger.warning(
            f"Priority {message.priority} message sent: {message.message_id} - {message.subject}"
        )
        
        # Update notification system here
        # await notification_service.send_alert(message)
    
    async def _update_group_activity(self, group_id: str):
        """Update group's last activity timestamp"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (g:Group {id: $group_id})
                SET g.last_activity = datetime()
            """, group_id=group_id)
    
    async def create_communication_group(
        self,
        group_name: str,
        creator_id: str,
        member_ids: List[str],
        description: Optional[str] = None,
        group_type: str = "custom"
    ) -> CommunicationGroup:
        """Create a new communication group"""
        
        group_id = f"group_{int(datetime.utcnow().timestamp())}"
        
        # Validate that all members exist
        await self._validate_agents_exist(member_ids)
        
        group = CommunicationGroup(
            group_id=group_id,
            group_name=group_name,
            description=description,
            member_ids=member_ids + [creator_id],  # Creator is automatically a member
            admin_ids=[creator_id],
            group_type=group_type,
            created_by=creator_id,
            last_activity=datetime.utcnow()
        )
        
        # Store group in Neo4j
        await self._store_group(group)
        
        self.logger.info(f"Created communication group: {group_id} by {creator_id}")
        
        return group
    
    async def _validate_agents_exist(self, agent_ids: List[str]):
        """Validate that all agent IDs exist"""
        
        async with neo4j_manager.get_session() as session:
            for agent_id in agent_ids:
                result = await session.run(
                    "MATCH (a:Agent {id: $agent_id}) RETURN count(a) as count",
                    agent_id=agent_id
                )
                data = await result.single()
                if not data or data['count'] == 0:
                    raise ValueError(f"Agent {agent_id} does not exist")
    
    async def _store_group(self, group: CommunicationGroup):
        """Store communication group in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            # Create group node
            await session.run("""
                CREATE (g:Group {
                    id: $group_id,
                    name: $group_name,
                    description: $description,
                    group_type: $group_type,
                    is_active: $is_active,
                    created_at: datetime($created_at),
                    created_by: $created_by,
                    last_activity: datetime($last_activity)
                })
            """, **group.model_dump(exclude=['member_ids', 'admin_ids']))
            
            # Create member relationships
            for member_id in group.member_ids:
                await session.run("""
                    MATCH (a:Agent {id: $member_id}), (g:Group {id: $group_id})
                    CREATE (a)-[:MEMBER_OF {
                        joined_at: datetime(),
                        is_admin: $member_id IN $admin_ids
                    }]->(g)
                """, member_id=member_id, group_id=group.group_id, admin_ids=group.admin_ids)
    
    async def get_agent_messages(
        self,
        agent_id: str,
        message_type: Optional[MessageType] = None,
        status: Optional[MessageStatus] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[AgentMessage]:
        """Get messages for an agent"""
        
        async with neo4j_manager.get_session() as session:
            # Build query dynamically based on filters
            base_query = """
                MATCH (a:Agent {id: $agent_id})
                OPTIONAL MATCH (a)<-[:RECEIVED_BY]-(m:Message)
                OPTIONAL MATCH (a)<-[:SENT]-(m2:Message)
                WITH a, m, m2
                CALL {
                    WITH m, m2
                    RETURN COALESCE(m, m2) as msg
                }
                WHERE msg IS NOT NULL
            """
            
            params = {"agent_id": agent_id, "limit": limit, "offset": offset}
            
            # Add filters
            if message_type:
                base_query += " AND msg.message_type = $message_type"
                params["message_type"] = message_type.value
            
            if status:
                base_query += " AND msg.status = $status"
                params["status"] = status.value
            
            base_query += """
                RETURN msg
                ORDER BY msg.created_at DESC
                SKIP $offset LIMIT $limit
            """
            
            result = await session.run(base_query, **params)
            messages = []
            
            async for record in result:
                msg_data = dict(record["msg"])
                # Convert to AgentMessage object
                messages.append(AgentMessage(**msg_data))
            
            return messages
    
    async def mark_message_read(self, message_id: str, agent_id: str) -> bool:
        """Mark a message as read by an agent"""
        
        async with neo4j_manager.get_session() as session:
            # Update message status
            result = await session.run("""
                MATCH (a:Agent {id: $agent_id})<-[:RECEIVED_BY]-(m:Message {id: $message_id})
                SET m.status = 'read', m.read_at = datetime()
                RETURN count(m) as updated
            """, agent_id=agent_id, message_id=message_id)
            
            data = await result.single()
            updated = data['updated'] if data else 0
            
            return updated > 0
    
    async def create_communication_policy(
        self,
        policy_name: str,
        description: str,
        agent_groups: List[str],
        allowed_message_types: List[MessageType],
        max_priority: MessagePriority = MessagePriority.NORMAL,
        require_approval: bool = False,
        approval_required_for: Optional[List[MessageType]] = None,
        retention_days: int = 90
    ) -> CommunicationPolicy:
        """Create a new communication policy"""
        
        policy_id = f"policy_{int(datetime.utcnow().timestamp())}"
        
        policy = CommunicationPolicy(
            policy_id=policy_id,
            policy_name=policy_name,
            description=description,
            agent_groups=agent_groups,
            allowed_message_types=allowed_message_types,
            max_priority=max_priority,
            require_approval=require_approval,
            approval_required_for=approval_required_for or [],
            retention_days=retention_days
        )
        
        # Store policy in Neo4j
        await self._store_policy(policy)
        
        self.logger.info(f"Created communication policy: {policy_id}")
        
        return policy
    
    async def _store_policy(self, policy: CommunicationPolicy):
        """Store communication policy in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (p:Policy {
                    id: $policy_id,
                    name: $policy_name,
                    description: $description,
                    agent_groups: $agent_groups,
                    allowed_message_types: $allowed_message_types,
                    max_priority: $max_priority,
                    require_approval: $require_approval,
                    approval_required_for: $approval_required_for,
                    retention_days: $retention_days,
                    created_at: datetime($created_at),
                    is_active: $is_active
                })
            """, **policy.model_dump())
    
    async def _request_message_approval(
        self,
        sender_id: str,
        message_type: MessageType,
        policy_id: str
    ):
        """Request approval for a message (placeholder implementation)"""
        
        self.logger.info(
            f"Approval requested for {message_type} message from {sender_id} under policy {policy_id}"
        )
        
        # This would integrate with the approval system
        # For now, we'll auto-approve after a short delay
        # await approval_system.request_approval(...)
    
    async def get_group_messages(
        self,
        group_id: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[AgentMessage]:
        """Get messages for a communication group"""
        
        async with neo4j_manager.get_session() as session:
            query = """
                MATCH (g:Group {id: $group_id})<-[:SENT_TO_GROUP]-(m:Message)
                RETURN m
                ORDER BY m.created_at DESC
                SKIP $offset LIMIT $limit
            """
            
            result = await session.run(query, group_id=group_id, limit=limit, offset=offset)
            messages = []
            
            async for record in result:
                msg_data = dict(record["m"])
                messages.append(AgentMessage(**msg_data))
            
            return messages
    
    async def cleanup_expired_messages(self):
        """Clean up expired messages"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (m:Message)
                WHERE m.expires_at < datetime()
                DETACH DELETE m
                RETURN count(m) as deleted_count
            """)
            
            data = await result.single()
            deleted_count = data['deleted_count'] if data else 0
            
            self.logger.info(f"Cleaned up {deleted_count} expired messages")
            
            return deleted_count

# Initialize the communication tool
agent_communication = AgentCommunicationTool()

# Tool definitions for LangChain integration
@tool
async def send_agent_message(
    sender_id: str,
    message_type: str,
    content: str,
    recipient_id: Optional[str] = None,
    group_id: Optional[str] = None,
    priority: str = "normal",
    subject: Optional[str] = None
) -> Dict[str, Any]:
    """
    Send a message between agents or to groups.
    
    Args:
        sender_id: ID of the sender agent
        message_type: Type of message (direct, broadcast, group, announcement, alert, status_update)
        content: Message content
        recipient_id: ID of recipient agent (for direct messages)
        group_id: ID of target group (for group messages)
        priority: Message priority (low, normal, high, urgent)
        subject: Optional message subject
    
    Returns:
        Message details and delivery status
    """
    try:
        msg_type = MessageType(message_type)
        msg_priority = MessagePriority(priority)
        
        message = await agent_communication.send_message(
            sender_id=sender_id,
            message_type=msg_type,
            content=content,
            recipient_id=recipient_id,
            group_id=group_id,
            priority=msg_priority,
            subject=subject
        )
        
        return {
            "success": True,
            "message": message.model_dump(),
            "message_id": message.message_id,
            "status": message.status.value
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to send agent message"}

@tool
async def create_agent_group(
    group_name: str,
    creator_id: str,
    member_ids: List[str],
    description: Optional[str] = None,
    group_type: str = "custom"
) -> Dict[str, Any]:
    """
    Create a new communication group for agents.
    
    Args:
        group_name: Name of the group
        creator_id: ID of the agent creating the group
        member_ids: List of agent IDs to be members
        description: Optional group description
        group_type: Type of group (custom, department, role, project)
    
    Returns:
        Group details and member information
    """
    try:
        group = await agent_communication.create_communication_group(
            group_name=group_name,
            creator_id=creator_id,
            member_ids=member_ids,
            description=description,
            group_type=group_type
        )
        
        return {
            "success": True,
            "group": group.model_dump(),
            "group_id": group.group_id,
            "member_count": len(group.member_ids)
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to create agent group"}

@tool
async def get_agent_messages(
    agent_id: str,
    message_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50
) -> Dict[str, Any]:
    """
    Get messages for a specific agent.
    
    Args:
        agent_id: ID of the agent
        message_type: Optional filter by message type
        status: Optional filter by message status
        limit: Maximum number of messages to return
    
    Returns:
        List of messages for the agent
    """
    try:
        msg_type = MessageType(message_type) if message_type else None
        msg_status = MessageStatus(status) if status else None
        
        messages = await agent_communication.get_agent_messages(
            agent_id=agent_id,
            message_type=msg_type,
            status=msg_status,
            limit=limit
        )
        
        return {
            "success": True,
            "messages": [msg.model_dump() for msg in messages],
            "count": len(messages),
            "agent_id": agent_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to get agent messages"}

@tool
async def mark_message_read(message_id: str, agent_id: str) -> Dict[str, Any]:
    """
    Mark a message as read by an agent.
    
    Args:
        message_id: ID of the message
        agent_id: ID of the agent marking it as read
    
    Returns:
        Success status and updated message information
    """
    try:
        success = await agent_communication.mark_message_read(message_id, agent_id)
        
        return {
            "success": success,
            "message_id": message_id,
            "agent_id": agent_id,
            "marked_as_read": success
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to mark message as read"}

@tool
async def create_communication_policy(
    policy_name: str,
    description: str,
    agent_groups: List[str],
    allowed_message_types: List[str],
    max_priority: str = "normal",
    require_approval: bool = False
) -> Dict[str, Any]:
    """
    Create a communication policy for agent groups.
    
    Args:
        policy_name: Name of the policy
        description: Policy description
        agent_groups: List of group IDs this policy applies to
        allowed_message_types: List of allowed message types
        max_priority: Maximum allowed priority level
        require_approval: Whether approval is required for certain messages
    
    Returns:
        Policy details and configuration
    """
    try:
        msg_types = [MessageType(mt) for mt in allowed_message_types]
        max_pri = MessagePriority(max_priority)
        
        policy = await agent_communication.create_communication_policy(
            policy_name=policy_name,
            description=description,
            agent_groups=agent_groups,
            allowed_message_types=msg_types,
            max_priority=max_pri,
            require_approval=require_approval
        )
        
        return {
            "success": True,
            "policy": policy.model_dump(),
            "policy_id": policy.policy_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to create communication policy"}

@tool
async def get_group_messages(
    group_id: str,
    limit: int = 50
) -> Dict[str, Any]:
    """
    Get messages for a communication group.
    
    Args:
        group_id: ID of the group
        limit: Maximum number of messages to return
    
    Returns:
        List of messages for the group
    """
    try:
        messages = await agent_communication.get_group_messages(
            group_id=group_id,
            limit=limit
        )
        
        return {
            "success": True,
            "messages": [msg.model_dump() for msg in messages],
            "count": len(messages),
            "group_id": group_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to get group messages"}