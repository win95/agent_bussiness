# app/models/domain/admin_agent.py
"""
Admin Agent Models - Extended agent models for administrative operations
Includes admin-specific fields and validation
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field, validator

from .agent import Agent, AgentCreate, AgentUpdate, AgentPermission, AgentStatus
from .staff_agent import StaffRole


class AdminAgentType(str, Enum):
    """Admin agent type enumeration"""
    
    SYSTEM_ADMIN = "system_admin"
    DEPARTMENT_ADMIN = "department_admin"
    SUPERVISOR_ADMIN = "supervisor_admin"
    EMERGENCY_ADMIN = "emergency_admin"


class AdminAccessLevel(str, Enum):
    """Admin access level enumeration"""
    
    READ_ONLY = "read_only"
    LIMITED = "limited"
    FULL_ACCESS = "full_access"
    SUPER_ADMIN = "super_admin"


class BulkAgentRequest(BaseModel):
    """Request model for bulk agent operations"""
    
    agents: List[Dict[str, Any]] = Field(..., min_items=1, max_items=100, description="List of agent creation data")
    transaction: bool = Field(True, description="Whether to run as transaction (rollback on error)")
    continue_on_error: bool = Field(False, description="Continue processing if individual agents fail")
    
    @validator("agents")
    def validate_agents(cls, v):
        """Validate each agent data structure"""
        for i, agent_data in enumerate(v):
            if not isinstance(agent_data, dict):
                raise ValueError(f"Agent data at index {i} must be a dictionary")
            if "name" not in agent_data:
                raise ValueError(f"Agent data at index {i} missing required 'name' field")
        return v


class BulkAgentUpdate(BaseModel):
    """Request model for bulk agent updates"""
    
    updates: List[Dict[str, Any]] = Field(..., min_items=1, max_items=100, description="List of agent update data")
    transaction: bool = Field(True, description="Whether to run as transaction")
    continue_on_error: bool = Field(False, description="Continue processing if individual updates fail")
    
    @validator("updates")
    def validate_updates(cls, v):
        """Validate each update data structure"""
        for i, update_data in enumerate(v):
            if not isinstance(update_data, dict):
                raise ValueError(f"Update data at index {i} must be a dictionary")
            if "agent_id" not in update_data:
                raise ValueError(f"Update data at index {i} missing required 'agent_id' field")
        return v


class AdminAgentCreate(AgentCreate):
    """Extended agent creation model for admin agents"""
    
    agent_type: AdminAgentType = Field(AdminAgentType.SYSTEM_ADMIN, description="Admin agent type")
    access_level: AdminAccessLevel = Field(AdminAccessLevel.SUPER_ADMIN, description="Access level")
    email: Optional[str] = Field(None, description="Admin contact email")
    emergency_override: bool = Field(True, description="Emergency override capabilities")
    system_config_access: bool = Field(True, description="System configuration access")
    auto_assign_skills: bool = Field(True, description="Automatically assign all skills")
    skill_level_override: Optional[str] = Field("expert", description="Force skill level assignment")


class AdminAgentUpdate(AgentUpdate):
    """Extended agent update model for admin agents"""
    
    agent_type: Optional[AdminAgentType] = None
    access_level: Optional[AdminAccessLevel] = None
    emergency_override: Optional[bool] = None
    system_config_access: Optional[bool] = None
    last_admin_action: Optional[str] = None
    admin_notes: Optional[str] = None


class AdminAgentProfile(BaseModel):
    """Admin agent profile with extended fields"""
    
    agent_id: str = Field(..., description="Associated agent ID")
    profile_id: str = Field(..., description="Profile unique identifier")
    agent_type: AdminAgentType = Field(..., description="Admin agent type")
    access_level: AdminAccessLevel = Field(..., description="Access level")
    email: Optional[str] = Field(None, description="Contact email")
    emergency_override: bool = Field(True, description="Emergency override capabilities")
    system_config_access: bool = Field(True, description="System configuration access")
    last_admin_action: Optional[str] = Field(None, description="Last administrative action performed")
    admin_notes: Optional[str] = Field(None, description="Administrative notes")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Profile creation time")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update time")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional admin metadata")


class AgentOperationResult(BaseModel):
    """Result model for single agent operations"""
    
    success: bool = Field(..., description="Operation success status")
    agent_id: Optional[str] = Field(None, description="Agent ID if applicable")
    operation: str = Field(..., description="Operation type")
    message: str = Field(..., description="Result message")
    data: Optional[Dict[str, Any]] = Field(None, description="Additional result data")
    error: Optional[str] = Field(None, description="Error message if failed")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Operation timestamp")


class BulkAgentOperationResult(BaseModel):
    """Result model for bulk agent operations"""
    
    success: bool = Field(..., description="Overall operation success")
    operation: str = Field(..., description="Operation type")
    total_requested: int = Field(..., description="Total items requested")
    success_count: int = Field(..., description="Successful operations count")
    failed_count: int = Field(..., description="Failed operations count")
    results: List[AgentOperationResult] = Field(..., description="Individual operation results")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="Error details")
    duration_ms: Optional[int] = Field(None, description="Operation duration in milliseconds")
    started_at: datetime = Field(..., description="Operation start time")
    completed_at: datetime = Field(default_factory=datetime.utcnow, description="Operation completion time")


class AgentFilter(BaseModel):
    """Agent filtering parameters for queries"""
    
    status: Optional[AgentStatus] = Field(None, description="Filter by agent status")
    group_names: Optional[List[str]] = Field(None, description="Filter by group names")
    permissions: Optional[List[AgentPermission]] = Field(None, description="Filter by permissions")
    agent_type: Optional[AdminAgentType] = Field(None, description="Filter by admin agent type")
    access_level: Optional[AdminAccessLevel] = Field(None, description="Filter by access level")
    created_after: Optional[datetime] = Field(None, description="Filter agents created after date")
    created_before: Optional[datetime] = Field(None, description="Filter agents created before date")
    limit: int = Field(100, ge=1, le=1000, description="Maximum results to return")
    offset: int = Field(0, ge=0, description="Results offset for pagination")
    sort_by: Optional[str] = Field("created_at", description="Sort field")
    sort_order: Optional[str] = Field("desc", description="Sort order: asc or desc")


class AgentStats(BaseModel):
    """Agent statistics and metrics"""
    
    total_agents: int = Field(..., description="Total number of agents")
    active_agents: int = Field(..., description="Currently active agents")
    busy_agents: int = Field(..., description="Currently busy agents")
    offline_agents: int = Field(..., description="Currently offline agents")
    admin_agents: int = Field(..., description="Number of admin agents")
    agents_by_department: Dict[str, int] = Field(..., description="Agent count by department")
    agents_by_role: Dict[str, int] = Field(..., description="Agent count by role")
    agents_with_skills: int = Field(..., description="Agents with assigned skills")
    average_workload: float = Field(..., description="Average workload score")
    last_updated: datetime = Field(default_factory=datetime.utcnow, description="Last update time")


class SystemConfig(BaseModel):
    """System configuration settings managed by admin"""
    
    config_id: str = Field(..., description="Configuration identifier")
    key: str = Field(..., description="Configuration key")
    value: Any = Field(..., description="Configuration value")
    description: Optional[str] = Field(None, description="Configuration description")
    category: str = Field("general", description="Configuration category")
    is_sensitive: bool = Field(False, description="Whether value is sensitive")
    requires_restart: bool = Field(False, description="Whether change requires restart")
    created_by: str = Field(..., description="Admin who created this config")
    updated_by: Optional[str] = Field(None, description="Admin who last updated this config")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")


class AdminAuditLog(BaseModel):
    """Admin operation audit log entry"""
    
    log_id: str = Field(..., description="Log entry unique identifier")
    admin_agent_id: str = Field(..., description="Admin agent who performed action")
    action: str = Field(..., description="Administrative action performed")
    target_agent_id: Optional[str] = Field(None, description="Target agent ID if applicable")
    target_type: str = Field(..., description="Type of target (agent, system, config)")
    details: Dict[str, Any] = Field(..., description="Action details")
    ip_address: Optional[str] = Field(None, description="Admin IP address")
    user_agent: Optional[str] = Field(None, description="Client user agent")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Action timestamp")
    success: bool = Field(..., description="Action success status")
    error_message: Optional[str] = Field(None, description="Error message if failed")


# Validation helpers
class AdminValidators:
    """Validators for admin operations"""
    
    @staticmethod
    def validate_admin_access(access_level: AdminAccessLevel, required_level: AdminAccessLevel) -> bool:
        """Check if admin has required access level"""
        level_hierarchy = {
            AdminAccessLevel.READ_ONLY: 1,
            AdminAccessLevel.LIMITED: 2,
            AdminAccessLevel.FULL_ACCESS: 3,
            AdminAccessLevel.SUPER_ADMIN: 4,
        }
        return level_hierarchy.get(access_level, 0) >= level_hierarchy.get(required_level, 0)
    
    @staticmethod
    def validate_admin_operation(admin_agent: Agent, operation: str) -> bool:
        """Validate if admin agent can perform operation"""
        # All admin agents can perform basic operations
        if operation in ["create_agent", "update_agent", "get_agents"]:
            return True
        
        # Only super admins can perform system-level operations
        system_ops = ["delete_agent", "bulk_delete", "system_config", "emergency_override"]
        metadata = admin_agent.metadata or {}
        
        if operation in system_ops:
            return metadata.get("access_level") == AdminAccessLevel.SUPER_ADMIN.value
        
        return False