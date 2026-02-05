# app/models/domain/agent.py
"""
Pydantic models for Agent entities with comprehensive validation.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field, validator, EmailStr
from pydantic.config import ConfigDict


class AgentStatus(str, Enum):
    """Agent status enumeration"""
    READY = "ready"
    BUSY = "busy"
    OFFLINE = "offline"


class AgentPermission(str, Enum):
    """Agent permission enumeration"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"


class Agent(BaseModel):
    """
    Agent entity model with comprehensive validation.
    """
    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        arbitrary_types_allowed=True,
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    # Core fields
    id: str = Field(..., description="Unique agent identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Agent display name")
    
    # ERP integration
    erp_agent_id: Optional[str] = Field(None, description="ERP system agent ID")
    erp_type: Optional[str] = Field(None, description="ERP system type")
    
    # Status and activity
    status: AgentStatus = Field(AgentStatus.OFFLINE, description="Current agent status")
    current_task_id: Optional[str] = Field(None, description="Currently assigned task ID")
    last_active_at: Optional[datetime] = Field(None, description="Last activity timestamp")
    
    # Groups and permissions
    group_names: List[str] = Field(default_factory=list, description="Group memberships")
    permissions: List[AgentPermission] = Field(default_factory=list, description="Agent permissions")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    # Additional metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional agent metadata")
    
    @validator('name')
    def validate_name(cls, v):
        """Validate agent name"""
        if not v or not v.strip():
            raise ValueError('Agent name cannot be empty')
        return v.strip()
    
    @validator('group_names')
    def validate_group_names(cls, v):
        """Validate group names"""
        if v:
            # Remove duplicates and empty strings
            return list(set(filter(None, v)))
        return []
    
    @validator('permissions')
    def validate_permissions(cls, v):
        """Validate permissions"""
        if v:
            # Remove duplicates
            return list(set(v))
        return []
    
    @validator('metadata')
    def validate_metadata(cls, v):
        """Validate metadata"""
        if v is None:
            return {}
        return v
    
    def model_dump(self, **kwargs) -> Dict[str, Any]:
        """Custom serialization for Neo4j storage"""
        data = super().model_dump(**kwargs)
        
        # Convert enums to strings
        if 'status' in data and isinstance(data['status'], AgentStatus):
            data['status'] = data['status'].value
        
        if 'permissions' in data:
            data['permissions'] = [p.value if isinstance(p, AgentPermission) else p for p in data['permissions']]
        
        # Convert datetime to ISO format
        for field in ['created_at', 'updated_at', 'last_active_at']:
            if field in data and isinstance(data[field], datetime):
                data[field] = data[field].isoformat()
        
        # Serialize lists and dicts to JSON strings for Neo4j
        if 'group_names' in data:
            data['group_names'] = data['group_names']  # Keep as list for pyneo4j-ogm
        
        if 'metadata' in data:
            data['metadata'] = data['metadata']  # Keep as dict for pyneo4j-ogm
        
        return data


class AgentCreate(BaseModel):
    """Model for creating new agents"""
    name: str = Field(..., min_length=1, max_length=100)
    erp_agent_id: Optional[str] = None
    erp_type: Optional[str] = None
    group_names: List[str] = Field(default_factory=list)
    permissions: List[AgentPermission] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentUpdate(BaseModel):
    """Model for updating agents"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    status: Optional[AgentStatus] = None
    current_task_id: Optional[str] = None
    group_names: Optional[List[str]] = None
    permissions: Optional[List[AgentPermission]] = None
    metadata: Optional[Dict[str, Any]] = None


class AgentQuery(BaseModel):
    """Model for agent queries"""
    status: Optional[AgentStatus] = None
    group_name: Optional[str] = None
    has_permission: Optional[AgentPermission] = None
    is_busy: Optional[bool] = None
    erp_type: Optional[str] = None