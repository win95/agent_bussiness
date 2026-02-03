"""
Role Management System

Provides comprehensive role-based access control (RBAC) with hierarchical permissions,
dynamic role assignment, and context-aware authorization for the Hotel AI system.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union, Set
from enum import Enum
from pydantic import BaseModel, Field, validator

from app.agents.database import AIAgent
from app.core.neo4j_db import neo4j_manager
from core.langchain_compat import tool, warn_if_unavailable

logger = logging.getLogger(__name__)

class PermissionType(str, Enum):
    """Types of permissions in the system"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    EXECUTE = "execute"
    ADMIN = "admin"
    APPROVE = "approve"
    ASSIGN = "assign"
    MANAGE = "manage"

class ResourceType(str, Enum):
    """Resource types that can be protected"""
    AGENT = "agent"
    SCHEDULE = "schedule"
    WORKLOAD = "workload"
    SKILLS = "skills"
    PERFORMANCE = "performance"
    COMMUNICATION = "communication"
    RESERVATION = "reservation"
    CLIENT = "client"
    ROOM = "room"
    SYSTEM = "system"
    AUDIT = "audit"
    CONFIGURATION = "configuration"

class RoleType(str, Enum):
    """Types of roles in the system"""
    SYSTEM = "system"
    OPERATIONAL = "operational"
    FUNCTIONAL = "functional"
    TEMPORARY = "temporary"
    DELEGATED = "delegated"

class Permission(BaseModel):
    """Individual permission definition"""
    permission_id: str
    name: str
    description: str
    resource_type: ResourceType
    permission_type: PermissionType
    scope: Optional[str] = None  # Specific resource scope (e.g., "own", "team", "all")
    conditions: Optional[Dict[str, Any]] = None  # Additional conditions
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str
    metadata: Optional[Dict[str, Any]] = None

class Role(BaseModel):
    """Role definition with permissions"""
    role_id: str
    name: str
    description: str
    role_type: RoleType
    permissions: List[str]  # Permission IDs
    parent_role_ids: Optional[List[str]] = None  # For role hierarchy
    constraints: Optional[Dict[str, Any]] = None  # Role-specific constraints
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str
    expires_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None
    
    @validator('parent_role_ids')
    def validate_parent_roles(cls, v):
        if v is None:
            return []
        return v

class RoleAssignment(BaseModel):
    """Role assignment to an agent"""
    assignment_id: str
    agent_id: str
    role_id: str
    assigned_by: str
    assigned_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    conditions: Optional[Dict[str, Any]] = None  # Assignment-specific conditions
    context: Optional[Dict[str, Any]] = None  # Assignment context (department, team, etc.)
    is_active: bool = True
    metadata: Optional[Dict[str, Any]] = None

class AccessContext(BaseModel):
    """Context for access evaluation"""
    agent_id: str
    resource_id: Optional[str] = None
    resource_type: ResourceType
    action: PermissionType
    context_data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ip_address: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None

class AccessDecision(BaseModel):
    """Access control decision"""
    allowed: bool
    reason: str
    applied_permissions: List[str]
    applied_roles: List[str]
    decision_time: datetime = Field(default_factory=datetime.utcnow)
    conditions_met: Optional[Dict[str, Any]] = None
    additional_factors: Optional[Dict[str, Any]] = None

class RoleManagementTool:
    """Comprehensive role and permission management tool"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def create_permission(
        self,
        name: str,
        description: str,
        resource_type: ResourceType,
        permission_type: PermissionType,
        scope: Optional[str] = None,
        conditions: Optional[Dict[str, Any]] = None,
        created_by: str = "system"
    ) -> Permission:
        """Create a new permission"""
        
        permission_id = f"perm_{int(datetime.utcnow().timestamp())}"
        
        permission = Permission(
            permission_id=permission_id,
            name=name,
            description=description,
            resource_type=resource_type,
            permission_type=permission_type,
            scope=scope,
            conditions=conditions,
            created_by=created_by
        )
        
        await self._store_permission(permission)
        
        self.logger.info(f"Created permission: {permission_id} - {name}")
        
        return permission
    
    async def _store_permission(self, permission: Permission):
        """Store permission in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (p:Permission {
                    id: $permission_id,
                    name: $name,
                    description: $description,
                    resource_type: $resource_type,
                    permission_type: $permission_type,
                    scope: $scope,
                    conditions: $conditions,
                    is_active: $is_active,
                    created_at: datetime($created_at),
                    created_by: $created_by,
                    metadata: $metadata
                })
            """, **permission.model_dump(exclude_none=True))
    
    async def create_role(
        self,
        name: str,
        description: str,
        role_type: RoleType,
        permission_ids: List[str],
        parent_role_ids: Optional[List[str]] = None,
        constraints: Optional[Dict[str, Any]] = None,
        created_by: str = "system",
        expires_at: Optional[datetime] = None
    ) -> Role:
        """Create a new role with permissions"""
        
        role_id = f"role_{int(datetime.utcnow().timestamp())}"
        
        # Validate permissions exist
        await self._validate_permissions_exist(permission_ids)
        
        # Validate parent roles exist
        if parent_role_ids:
            await self._validate_roles_exist(parent_role_ids)
        
        role = Role(
            role_id=role_id,
            name=name,
            description=description,
            role_type=role_type,
            permissions=permission_ids,
            parent_role_ids=parent_role_ids,
            constraints=constraints,
            created_by=created_by,
            expires_at=expires_at
        )
        
        await self._store_role(role)
        
        self.logger.info(f"Created role: {role_id} - {name} with {len(permission_ids)} permissions")
        
        return role
    
    async def _validate_permissions_exist(self, permission_ids: List[str]):
        """Validate that all permission IDs exist"""
        
        async with neo4j_manager.get_session() as session:
            for perm_id in permission_ids:
                result = await session.run(
                    "MATCH (p:Permission {id: $permission_id}) RETURN count(p) as count",
                    permission_id=perm_id
                )
                data = await result.single()
                if not data or data['count'] == 0:
                    raise ValueError(f"Permission {perm_id} does not exist")
    
    async def _validate_roles_exist(self, role_ids: List[str]):
        """Validate that all role IDs exist"""
        
        async with neo4j_manager.get_session() as session:
            for role_id in role_ids:
                result = await session.run(
                    "MATCH (r:Role {id: $role_id}) RETURN count(r) as count",
                    role_id=role_id
                )
                data = await result.single()
                if not data or data['count'] == 0:
                    raise ValueError(f"Role {role_id} does not exist")
    
    async def _store_role(self, role: Role):
        """Store role in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            # Create role node
            await session.run("""
                CREATE (r:Role {
                    id: $role_id,
                    name: $name,
                    description: $description,
                    role_type: $role_type,
                    permissions: $permissions,
                    constraints: $constraints,
                    is_active: $is_active,
                    created_at: datetime($created_at),
                    created_by: $created_by,
                    expires_at: $expires_at,
                    metadata: $metadata
                })
            """, **role.model_dump(exclude_none=True))
            
            # Create parent role relationships
            if role.parent_role_ids:
                for parent_id in role.parent_role_ids:
                    await session.run("""
                        MATCH (r:Role {id: $role_id}), (p:Role {id: $parent_id})
                        CREATE (r)-[:INHERITS_FROM]->(p)
                    """, role_id=role.role_id, parent_id=parent_id)
            
            # Create permission relationships
            for perm_id in role.permissions:
                await session.run("""
                    MATCH (r:Role {id: $role_id}), (p:Permission {id: $permission_id})
                    CREATE (r)-[:HAS_PERMISSION]->(p)
                """, role_id=role.role_id, permission_id=perm_id)
    
    async def assign_role_to_agent(
        self,
        agent_id: str,
        role_id: str,
        assigned_by: str,
        expires_at: Optional[datetime] = None,
        conditions: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> RoleAssignment:
        """Assign a role to an agent"""
        
        # Validate agent and role exist
        await self._validate_agent_exists(agent_id)
        await self._validate_role_exists(role_id)
        
        assignment_id = f"assign_{int(datetime.utcnow().timestamp())}_{agent_id}_{role_id}"
        
        assignment = RoleAssignment(
            assignment_id=assignment_id,
            agent_id=agent_id,
            role_id=role_id,
            assigned_by=assigned_by,
            expires_at=expires_at,
            conditions=conditions,
            context=context
        )
        
        await self._store_role_assignment(assignment)
        
        self.logger.info(f"Assigned role {role_id} to agent {agent_id} by {assigned_by}")
        
        return assignment
    
    async def _validate_agent_exists(self, agent_id: str):
        """Validate that agent exists"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run(
                "MATCH (a:Agent {id: $agent_id}) RETURN count(a) as count",
                agent_id=agent_id
            )
            data = await result.single()
            if not data or data['count'] == 0:
                raise ValueError(f"Agent {agent_id} does not exist")
    
    async def _validate_role_exists(self, role_id: str):
        """Validate that role exists"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run(
                "MATCH (r:Role {id: $role_id}) RETURN count(r) as count",
                role_id=role_id
            )
            data = await result.single()
            if not data or data['count'] == 0:
                raise ValueError(f"Role {role_id} does not exist")
    
    async def _store_role_assignment(self, assignment: RoleAssignment):
        """Store role assignment in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (a:Agent {id: $agent_id}), (r:Role {id: $role_id})
                CREATE (a)-[:HAS_ROLE {
                    assignment_id: $assignment_id,
                    assigned_by: $assigned_by,
                    assigned_at: datetime($assigned_at),
                    expires_at: $expires_at,
                    conditions: $conditions,
                    context: $context,
                    is_active: $is_active,
                    metadata: $metadata
                }]->(r)
            """, **assignment.model_dump(exclude_none=True, include={'agent_id', 'role_id', 'assignment_id', 'assigned_by', 'assigned_at', 'expires_at', 'conditions', 'context', 'is_active', 'metadata'}))
    
    async def check_access(
        self,
        agent_id: str,
        resource_type: ResourceType,
        action: PermissionType,
        resource_id: Optional[str] = None,
        context_data: Optional[Dict[str, Any]] = None
    ) -> AccessDecision:
        """Check if an agent has access to perform an action on a resource"""
        
        access_context = AccessContext(
            agent_id=agent_id,
            resource_id=resource_id,
            resource_type=resource_type,
            action=action,
            context_data=context_data
        )
        
        # Get agent's active roles and permissions
        roles, permissions = await self._get_agent_permissions(agent_id)
        
        # Evaluate access based on permissions
        allowed_permissions = []
        conditions_met = {}
        
        for permission in permissions:
            if await self._evaluate_permission(permission, access_context):
                allowed_permissions.append(permission.permission_id)
                if permission.conditions:
                    conditions_met[permission.permission_id] = True
        
        # Make access decision
        allowed = len(allowed_permissions) > 0
        
        if not allowed:
            reason = f"Agent {agent_id} does not have {action.value} permission on {resource_type.value}"
            if resource_id:
                reason += f" ({resource_id})"
        else:
            reason = f"Access granted based on permissions: {', '.join(allowed_permissions)}"
        
        decision = AccessDecision(
            allowed=allowed,
            reason=reason,
            applied_permissions=allowed_permissions,
            applied_roles=[role.role_id for role in roles],
            conditions_met=conditions_met if conditions_met else None
        )
        
        # Log access decision for auditing
        await self._log_access_decision(access_context, decision)
        
        return decision
    
    async def _get_agent_permissions(self, agent_id: str) -> tuple[List[Role], List[Permission]]:
        """Get all active roles and permissions for an agent"""
        
        async with neo4j_manager.get_session() as session:
            # Get agent's roles (including inherited permissions)
            roles_query = """
                MATCH (a:Agent {id: $agent_id})-[:HAS_ROLE]->(r:Role)
                WHERE r.is_active = true 
                  AND (r.expires_at IS NULL OR r.expires_at > datetime())
                OPTIONAL MATCH (r)-[:INHERITS_FROM*]->(parent:Role)
                WHERE parent.is_active = true
                  AND (parent.expires_at IS NULL OR parent.expires_at > datetime())
                WITH COLLECT(DISTINCT r) + COLLECT(DISTINCT parent) as all_roles
                UNWIND all_roles as role
                RETURN DISTINCT role
            """
            
            roles_result = await session.run(roles_query, agent_id=agent_id)
            roles = []
            
            async for record in roles_result:
                role_data = dict(record["role"])
                roles.append(Role(**role_data))
            
            # Get all permissions for these roles
            if roles:
                role_ids = [role.role_id for role in roles]
                perms_query = """
                    MATCH (r:Role)-[:HAS_PERMISSION]->(p:Permission)
                    WHERE r.id IN $role_ids AND p.is_active = true
                    RETURN DISTINCT p
                """
                
                perms_result = await session.run(perms_query, role_ids=role_ids)
                permissions = []
                
                async for record in perms_result:
                    perm_data = dict(record["p"])
                    permissions.append(Permission(**perm_data))
            else:
                permissions = []
            
            return roles, permissions
    
    async def _evaluate_permission(
        self,
        permission: Permission,
        context: AccessContext
    ) -> bool:
        """Evaluate if a permission allows the requested access"""
        
        # Check resource type match
        if permission.resource_type != context.resource_type:
            return False
        
        # Check permission type match
        if permission.permission_type != context.action:
            return False
        
        # Check scope conditions
        if permission.scope:
            if not await self._check_scope_condition(permission, context):
                return False
        
        # Check additional conditions
        if permission.conditions:
            if not await self._check_permission_conditions(permission, context):
                return False
        
        return True
    
    async def _check_scope_condition(
        self,
        permission: Permission,
        context: AccessContext
    ) -> bool:
        """Check if permission scope allows access"""
        
        if permission.scope == "own":
            # Can only access own resources
            return context.resource_id and context.resource_id.startswith(context.agent_id)
        elif permission.scope == "team":
            # Can access team resources (would need team membership check)
            return await self._check_team_membership(context.agent_id, context.resource_id)
        elif permission.scope == "all":
            # Can access all resources
            return True
        
        # Custom scope logic would go here
        return False
    
    async def _check_team_membership(self, agent_id: str, resource_id: str) -> bool:
        """Check if agent belongs to the same team as the resource"""
        
        # This would be implemented based on your team structure
        # For now, return False (restrictive)
        return False
    
    async def _check_permission_conditions(
        self,
        permission: Permission,
        context: AccessContext
    ) -> bool:
        """Check additional permission conditions"""
        
        conditions = permission.conditions
        if not conditions:
            return True
        
        # Time-based conditions
        if "time_range" in conditions:
            time_range = conditions["time_range"]
            current_time = context.timestamp.time()
            start_time = datetime.strptime(time_range["start"], "%H:%M").time()
            end_time = datetime.strptime(time_range["end"], "%H:%M").time()
            if not (start_time <= current_time <= end_time):
                return False
        
        # Day-based conditions
        if "days_allowed" in conditions:
            days_allowed = conditions["days_allowed"]
            current_day = context.timestamp.strftime("%A").lower()
            if current_day not in [d.lower() for d in days_allowed]:
                return False
        
        # IP-based conditions
        if "allowed_ips" in conditions and context.ip_address:
            if context.ip_address not in conditions["allowed_ips"]:
                return False
        
        # Custom context conditions
        if "context_conditions" in conditions and context.context_data:
            for key, expected_value in conditions["context_conditions"].items():
                if context.context_data.get(key) != expected_value:
                    return False
        
        return True
    
    async def _log_access_decision(
        self,
        context: AccessContext,
        decision: AccessDecision
    ):
        """Log access decision for auditing"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (l:AccessLog {
                    agent_id: $agent_id,
                    resource_id: $resource_id,
                    resource_type: $resource_type,
                    action: $action,
                    allowed: $allowed,
                    reason: $reason,
                    applied_permissions: $applied_permissions,
                    applied_roles: $applied_roles,
                    timestamp: datetime($timestamp),
                    ip_address: $ip_address,
                    session_id: $session_id,
                    request_id: $request_id,
                    decision_time: datetime($decision_time)
                })
            """, 
                agent_id=context.agent_id,
                resource_id=context.resource_id,
                resource_type=context.resource_type.value,
                action=context.action.value,
                allowed=decision.allowed,
                reason=decision.reason,
                applied_permissions=decision.applied_permissions,
                applied_roles=decision.applied_roles,
                timestamp=context.timestamp.isoformat(),
                ip_address=context.ip_address,
                session_id=context.session_id,
                request_id=context.request_id,
                decision_time=decision.decision_time.isoformat()
            )
    
    async def get_agent_roles(self, agent_id: str, include_inactive: bool = False) -> List[Role]:
        """Get all roles assigned to an agent"""
        
        async with neo4j_manager.get_session() as session:
            if include_inactive:
                query = """
                    MATCH (a:Agent {id: $agent_id})-[:HAS_ROLE]->(r:Role)
                    RETURN r
                """
            else:
                query = """
                    MATCH (a:Agent {id: $agent_id})-[:HAS_ROLE]->(r:Role)
                    WHERE r.is_active = true 
                      AND (r.expires_at IS NULL OR r.expires_at > datetime())
                    RETURN r
                """
            
            result = await session.run(query, agent_id=agent_id)
            roles = []
            
            async for record in result:
                role_data = dict(record["r"])
                roles.append(Role(**role_data))
            
            return roles
    
    async def revoke_role_assignment(
        self,
        agent_id: str,
        role_id: str,
        revoked_by: str,
        reason: Optional[str] = None
    ) -> bool:
        """Revoke a role assignment from an agent"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (a:Agent {id: $agent_id})-[rel:HAS_ROLE]->(r:Role {id: $role_id})
                WHERE rel.is_active = true
                SET rel.is_active = false,
                    rel.revoked_at = datetime(),
                    rel.revoked_by = $revoked_by,
                    revocation_reason = $reason
                RETURN count(rel) as updated
            """, agent_id=agent_id, role_id=role_id, revoked_by=revoked_by, reason=reason)
            
            data = await result.single()
            updated = data['updated'] if data else 0
            
            if updated > 0:
                self.logger.info(f"Revoked role {role_id} from agent {agent_id} by {revoked_by}")
                return True
            
            return False

# Initialize the role management tool
role_management = RoleManagementTool()

# Tool definitions for LangChain integration
@tool
async def create_permission(
    name: str,
    description: str,
    resource_type: str,
    permission_type: str,
    scope: Optional[str] = None,
    conditions: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create a new permission in the system.
    
    Args:
        name: Permission name
        description: Permission description
        resource_type: Type of resource (agent, schedule, workload, skills, etc.)
        permission_type: Type of permission (read, write, delete, execute, admin, etc.)
        scope: Permission scope (own, team, all)
        conditions: Additional conditions for permission
    
    Returns:
        Created permission details
    """
    try:
        resource_enum = ResourceType(resource_type)
        permission_enum = PermissionType(permission_type)
        
        permission = await role_management.create_permission(
            name=name,
            description=description,
            resource_type=resource_enum,
            permission_type=permission_enum,
            scope=scope,
            conditions=conditions
        )
        
        return {
            "success": True,
            "permission": permission.model_dump(),
            "permission_id": permission.permission_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to create permission"}

@tool
async def create_role(
    name: str,
    description: str,
    role_type: str,
    permission_ids: List[str],
    parent_role_ids: Optional[List[str]] = None,
    constraints: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create a new role with specified permissions.
    
    Args:
        name: Role name
        description: Role description
        role_type: Type of role (system, operational, functional, temporary, delegated)
        permission_ids: List of permission IDs to assign to this role
        parent_role_ids: Optional list of parent role IDs for inheritance
        constraints: Optional role-specific constraints
    
    Returns:
        Created role details
    """
    try:
        role_enum = RoleType(role_type)
        
        role = await role_management.create_role(
            name=name,
            description=description,
            role_type=role_enum,
            permission_ids=permission_ids,
            parent_role_ids=parent_role_ids,
            constraints=constraints
        )
        
        return {
            "success": True,
            "role": role.model_dump(),
            "role_id": role.role_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to create role"}

@tool
async def assign_role_to_agent(
    agent_id: str,
    role_id: str,
    assigned_by: str,
    expires_at: Optional[str] = None,
    conditions: Optional[Dict[str, Any]] = None,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Assign a role to an agent.
    
    Args:
        agent_id: ID of the agent
        role_id: ID of the role to assign
        assigned_by: ID of the user assigning the role
        expires_at: Optional expiration date (ISO format)
        conditions: Optional assignment-specific conditions
        context: Optional assignment context (department, team, etc.)
    
    Returns:
        Role assignment details
    """
    try:
        expiry_dt = datetime.fromisoformat(expires_at) if expires_at else None
        
        assignment = await role_management.assign_role_to_agent(
            agent_id=agent_id,
            role_id=role_id,
            assigned_by=assigned_by,
            expires_at=expiry_dt,
            conditions=conditions,
            context=context
        )
        
        return {
            "success": True,
            "assignment": assignment.model_dump(),
            "assignment_id": assignment.assignment_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to assign role to agent"}

@tool
async def check_agent_access(
    agent_id: str,
    resource_type: str,
    action: str,
    resource_id: Optional[str] = None,
    context_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Check if an agent has permission to perform an action on a resource.
    
    Args:
        agent_id: ID of the agent
        resource_type: Type of resource (agent, schedule, workload, skills, etc.)
        action: Action to perform (read, write, delete, execute, admin, etc.)
        resource_id: Optional specific resource ID
        context_data: Optional context for the access check
    
    Returns:
        Access decision with reason and applied permissions
    """
    try:
        resource_enum = ResourceType(resource_type)
        action_enum = PermissionType(action)
        
        decision = await role_management.check_access(
            agent_id=agent_id,
            resource_type=resource_enum,
            action=action_enum,
            resource_id=resource_id,
            context_data=context_data
        )
        
        return {
            "success": True,
            "access_decision": decision.model_dump(),
            "allowed": decision.allowed,
            "reason": decision.reason
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to check agent access"}

@tool
async def get_agent_roles(
    agent_id: str,
    include_inactive: bool = False
) -> Dict[str, Any]:
    """
    Get all roles assigned to an agent.
    
    Args:
        agent_id: ID of the agent
        include_inactive: Whether to include inactive roles
    
    Returns:
        List of agent roles with details
    """
    try:
        roles = await role_management.get_agent_roles(
            agent_id=agent_id,
            include_inactive=include_inactive
        )
        
        return {
            "success": True,
            "roles": [role.model_dump() for role in roles],
            "agent_id": agent_id,
            "role_count": len(roles)
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to get agent roles"}

@tool
async def revoke_agent_role(
    agent_id: str,
    role_id: str,
    revoked_by: str,
    reason: Optional[str] = None
) -> Dict[str, Any]:
    """
    Revoke a role assignment from an agent.
    
    Args:
        agent_id: ID of the agent
        role_id: ID of the role to revoke
        revoked_by: ID of the user revoking the role
        reason: Optional reason for revocation
    
    Returns:
        Success status and details
    """
    try:
        success = await role_management.revoke_role_assignment(
            agent_id=agent_id,
            role_id=role_id,
            revoked_by=revoked_by,
            reason=reason
        )
        
        return {
            "success": success,
            "agent_id": agent_id,
            "role_id": role_id,
            "revoked_by": revoked_by,
            "revoked": success
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to revoke agent role"}