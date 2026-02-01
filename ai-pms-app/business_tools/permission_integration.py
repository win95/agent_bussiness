"""
Role-Based Permission Integration Layer

Integrates role-based permissions with existing agent tools and workflows,
providing secure access control and permission checks throughout the system.
"""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Union, Callable
from functools import wraps
from contextlib import asynccontextmanager

from business_tools.role_management_tool import (
    RoleManagementTool,
    ResourceType, PermissionType
)
from business_tools.contextual_permission_tool import ContextualPermissionTool
from business_tools.security_audit_tool import SecurityAuditTool
from business_tools.compliance_framework_tool import ComplianceFrameworkTool

logger = logging.getLogger(__name__)

class PermissionDeniedError(Exception):
    """Exception raised when permission is denied"""
    pass

class RolePermissionIntegration:
    """Integration layer for role-based permissions across the system"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.role_manager = RoleManagementTool()
        self.contextual_permissions = ContextualPermissionTool()
        self.security_audit = SecurityAuditTool()
        self.compliance_framework = ComplianceFrameworkTool()
    
    def require_permission(
        self,
        resource_type: ResourceType,
        action: PermissionType,
        resource_id_param: Optional[str] = None,
        context_check: bool = True
    ):
        """Decorator to require permission for a function"""
        
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Extract agent_id from kwargs or args
                agent_id = self._extract_agent_id(args, kwargs)
                if not agent_id:
                    raise PermissionDeniedError("Agent ID required for permission check")
                
                # Extract resource_id if parameter name provided
                resource_id = None
                if resource_id_param:
                    resource_id = kwargs.get(resource_id_param) or args[0] if args else None
                
                # Check permissions
                has_permission = await self.check_permission(
                    agent_id=agent_id,
                    resource_type=resource_type,
                    action=action,
                    resource_id=resource_id,
                    context_check=context_check,
                    context_data=kwargs.get('permission_context')
                )
                
                if not has_permission:
                    # Log access denied
                    await self.security_audit.log_security_event(
                        event_type="access_denied",
                        description=f"Permission denied for {action.value} on {resource_type.value}",
                        agent_id=agent_id,
                        resource_type=resource_type,
                        resource_id=resource_id,
                        action=action,
                        details={"function": func.__name__, "args": args, "kwargs": kwargs}
                    )
                    raise PermissionDeniedError(
                        f"Agent {agent_id} does not have {action.value} permission "
                        f"on {resource_type.value}" + (f" ({resource_id})" if resource_id else "")
                    )
                
                # Log access granted
                await self.security_audit.log_security_event(
                    event_type="access_granted",
                    description=f"Permission granted for {action.value} on {resource_type.value}",
                    agent_id=agent_id,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    action=action,
                    details={"function": func.__name__}
                )
                
                # Execute the function
                return await func(*args, **kwargs)
            
            return wrapper
        return decorator
    
    def _extract_agent_id(self, args: tuple, kwargs: dict) -> Optional[str]:
        """Extract agent_id from function arguments"""
        
        # Check kwargs first
        if 'agent_id' in kwargs:
            return kwargs['agent_id']
        
        # Check for user_id as fallback
        if 'user_id' in kwargs:
            return kwargs['user_id']
        
        # Check args (assuming first argument might be agent_id)
        if args and isinstance(args[0], str):
            return args[0]
        
        # Check for agent object with id attribute
        for arg in args:
            if hasattr(arg, 'id'):
                return arg.id
        
        return None
    
    async def check_permission(
        self,
        agent_id: str,
        resource_type: ResourceType,
        action: PermissionType,
        resource_id: Optional[str] = None,
        context_check: bool = True,
        context_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Check if an agent has permission for an action"""
        
        try:
            if context_check:
                # Use contextual permission checking
                allowed, _ = await self.contextual_permissions.evaluate_agent_context(
                    agent_id=agent_id,
                    resource_type=resource_type,
                    action=action,
                    context_data=context_data
                )
                return allowed
            else:
                # Use basic permission checking
                decision = await self.role_manager.check_access(
                    agent_id=agent_id,
                    resource_type=resource_type,
                    action=action,
                    resource_id=resource_id,
                    context_data=context_data
                )
                return decision.allowed
        
        except Exception as e:
            self.logger.error(f"Permission check failed: {e}")
            # Fail securely - deny permission on error
            return False
    
    @asynccontextmanager
    async def permission_context(
        self,
        agent_id: str,
        additional_permissions: Optional[List[Dict[str, Any]]] = None,
        elevation_reason: Optional[str] = None
    ):
        """Context manager for temporary permission elevation"""
        
        original_permissions = []
        elevation_applied = False
        
        try:
            if additional_permissions:
                # Apply temporary role elevation
                for perm in additional_permissions:
                    # This would implement temporary permission assignment
                    # For now, we'll just log the attempt
                    await self.security_audit.log_security_event(
                        event_type="privilege_escalation",
                        description=f"Temporary permission elevation: {elevation_reason or 'Context change'}",
                        agent_id=agent_id,
                        details={"additional_permissions": additional_permissions}
                    )
                    elevation_applied = True
            
            yield {"elevation_applied": elevation_applied}
        
        finally:
            # Clean up temporary permissions
            if elevation_applied:
                # Log privilege de-escalation
                await self.security_audit.log_security_event(
                    event_type="privilege_escalation",
                    description="Temporary permission elevation revoked",
                    agent_id=agent_id,
                    details={"reason": "Context ended"}
                )
    
    async def create_default_roles_and_permissions(self):
        """Create default roles and permissions for the hotel system"""
        
        # Define default permissions
        permissions = [
            # Agent Management Permissions
            ("read_own_agent", "Read own agent information", ResourceType.AGENT, PermissionType.READ, "own"),
            ("write_own_agent", "Update own agent information", ResourceType.AGENT, PermissionType.WRITE, "own"),
            ("read_all_agents", "Read all agents information", ResourceType.AGENT, PermissionType.READ, "all"),
            ("manage_agents", "Manage agent accounts", ResourceType.AGENT, PermissionType.MANAGE, "all"),
            
            # Schedule Permissions
            ("read_own_schedule", "Read own schedule", ResourceType.SCHEDULE, PermissionType.READ, "own"),
            ("write_own_schedule", "Update own schedule", ResourceType.SCHEDULE, PermissionType.WRITE, "own"),
            ("manage_team_schedule", "Manage team schedule", ResourceType.SCHEDULE, PermissionType.MANAGE, "team"),
            ("admin_schedule", "Administrative schedule access", ResourceType.SCHEDULE, PermissionType.ADMIN, "all"),
            
            # Workload Permissions
            ("read_own_workload", "Read own workload", ResourceType.WORKLOAD, PermissionType.READ, "own"),
            ("read_team_workload", "Read team workload", ResourceType.WORKLOAD, PermissionType.READ, "team"),
            ("manage_workload", "Manage workload distribution", ResourceType.WORKLOAD, PermissionType.MANAGE, "all"),
            
            # Skills Permissions
            ("read_own_skills", "Read own skills", ResourceType.SKILLS, PermissionType.READ, "own"),
            ("update_own_skills", "Update own skills", ResourceType.SKILLS, PermissionType.WRITE, "own"),
            ("manage_skills", "Manage skills database", ResourceType.SKILLS, PermissionType.MANAGE, "all"),
            ("assess_skills", "Assess agent skills", ResourceType.SKILLS, PermissionType.EXECUTE, "team"),
            
            # Performance Permissions
            ("read_own_performance", "Read own performance", ResourceType.PERFORMANCE, PermissionType.READ, "own"),
            ("read_team_performance", "Read team performance", ResourceType.PERFORMANCE, PermissionType.READ, "team"),
            ("manage_performance", "Manage performance data", ResourceType.PERFORMANCE, PermissionType.MANAGE, "all"),
            
            # Communication Permissions
            ("send_messages", "Send messages", ResourceType.COMMUNICATION, PermissionType.WRITE, "team"),
            ("manage_groups", "Manage communication groups", ResourceType.COMMUNICATION, PermissionType.MANAGE, "team"),
            ("admin_communication", "Administrative communication access", ResourceType.COMMUNICATION, PermissionType.ADMIN, "all"),
            
            # System Permissions
            ("read_system", "Read system information", ResourceType.SYSTEM, PermissionType.READ, "all"),
            ("manage_system", "Manage system configuration", ResourceType.SYSTEM, PermissionType.ADMIN, "all"),
            ("audit_system", "Audit system access", ResourceType.SYSTEM, PermissionType.ADMIN, "all"),
            
            # Reservation Permissions
            ("read_reservations", "Read reservations", ResourceType.RESERVATION, PermissionType.READ, "team"),
            ("write_reservations", "Create/Update reservations", ResourceType.RESERVATION, PermissionType.WRITE, "team"),
            ("delete_reservations", "Delete reservations", ResourceType.RESERVATION, PermissionType.DELETE, "own"),
            ("manage_reservations", "Manage all reservations", ResourceType.RESERVATION, PermissionType.MANAGE, "all"),
            
            # Client Permissions
            ("read_clients", "Read client information", ResourceType.CLIENT, PermissionType.READ, "team"),
            ("write_clients", "Update client information", ResourceType.CLIENT, PermissionType.WRITE, "team"),
            ("manage_clients", "Manage client data", ResourceType.CLIENT, PermissionType.MANAGE, "all"),
        ]
        
        # Create permissions
        created_permissions = {}
        for perm_name, description, resource_type, action, scope in permissions:
            permission = await self.role_manager.create_permission(
                name=perm_name,
                description=description,
                resource_type=resource_type,
                permission_type=action,
                scope=scope
            )
            created_permissions[perm_name] = permission.permission_id
        
        # Define default roles
        roles = [
            # Front Desk Agent
            ("front_desk_agent", "Front Desk Agent", [
                "read_own_agent", "write_own_agent",
                "read_own_schedule", "write_own_schedule",
                "read_own_workload",
                "read_own_skills", "update_own_skills",
                "read_own_performance",
                "send_messages",
                "read_reservations", "write_reservations",
                "read_clients", "write_clients"
            ]),
            
            # Team Lead
            ("team_lead", "Team Lead", [
                "read_all_agents",
                "read_own_schedule", "write_own_schedule", "manage_team_schedule",
                "read_own_workload", "read_team_workload", "manage_workload",
                "read_own_skills", "update_own_skills", "assess_skills",
                "read_own_performance", "read_team_performance",
                "send_messages", "manage_groups",
                "read_reservations", "write_reservations", "delete_reservations",
                "read_clients", "write_clients"
            ]),
            
            # Manager
            ("manager", "Manager", [
                "read_all_agents", "manage_agents",
                "admin_schedule",
                "read_own_workload", "read_team_workload", "manage_workload",
                "read_own_skills", "update_own_skills", "manage_skills", "assess_skills",
                "read_own_performance", "read_team_performance", "manage_performance",
                "send_messages", "manage_groups", "admin_communication",
                "manage_reservations",
                "manage_clients",
                "read_system"
            ]),
            
            # System Administrator
            ("system_admin", "System Administrator", [
                # All permissions
            ]),
            
            # Auditor
            ("auditor", "Auditor", [
                "read_all_agents",
                "read_own_schedule", "admin_schedule",
                "read_team_workload",
                "read_team_performance",
                "audit_system",
                "read_reservations",
                "read_clients"
            ]),
        ]
        
        # Create roles
        for role_name, description, permission_names in roles:
            if role_name == "system_admin":
                # Admin gets all permissions
                permission_ids = list(created_permissions.values())
            else:
                permission_ids = [created_permissions.get(perm) for perm in permission_names if created_permissions.get(perm)]
            
            role = await self.role_manager.create_role(
                name=role_name,
                description=description,
                role_type="operational",
                permission_ids=permission_ids
            )
            
            self.logger.info(f"Created role: {role_name} with {len(permission_ids)} permissions")
        
        self.logger.info("Default roles and permissions created successfully")
    
    async def integrate_with_agent_tools(self):
        """Apply permission checks to existing agent tools"""
        
        # This would monkey-patch existing tools to include permission checks
        # For now, we'll create permission-aware wrappers
        
        permission_wrappers = {
            # Agent Schedule Tool
            "get_agent_schedule": self.require_permission(ResourceType.SCHEDULE, PermissionType.READ),
            "create_shift_template": self.require_permission(ResourceType.SCHEDULE, PermissionType.MANAGE),
            "assign_agent_to_shift": self.require_permission(ResourceType.SCHEDULE, PermissionType.WRITE),
            "swap_shift": self.require_permission(ResourceType.SCHEDULE, PermissionType.WRITE),
            
            # Agent Workload Tool
            "calculate_workload_metrics": self.require_permission(ResourceType.WORKLOAD, PermissionType.READ),
            "balance_workload": self.require_permission(ResourceType.WORKLOAD, PermissionType.MANAGE),
            "assign_task": self.require_permission(ResourceType.WORKLOAD, PermissionType.WRITE),
            
            # Agent Skills Tool
            "get_agent_skills": self.require_permission(ResourceType.SKILLS, PermissionType.READ),
            "assign_skill": self.require_permission(ResourceType.SKILLS, PermissionType.WRITE),
            "assess_skill_level": self.require_permission(ResourceType.SKILLS, PermissionType.EXECUTE),
            
            # Agent Performance Tool
            "get_performance_metrics": self.require_permission(ResourceType.PERFORMANCE, PermissionType.READ),
            "generate_performance_report": self.require_permission(ResourceType.PERFORMANCE, PermissionType.READ),
            "track_performance_goal": self.require_permission(ResourceType.PERFORMANCE, PermissionType.WRITE),
            
            # Agent Communication Tool
            "send_message": self.require_permission(ResourceType.COMMUNICATION, PermissionType.WRITE),
            "create_communication_group": self.require_permission(ResourceType.COMMUNICATION, PermissionType.MANAGE),
            "get_messages": self.require_permission(ResourceType.COMMUNICATION, PermissionType.READ),
            
            # Reservation Tool
            "get_reservation": self.require_permission(ResourceType.RESERVATION, PermissionType.READ),
            "create_reservation": self.require_permission(ResourceType.RESERVATION, PermissionType.WRITE),
            "update_reservation": self.require_permission(ResourceType.RESERVATION, PermissionType.WRITE),
            "cancel_reservation": self.require_permission(ResourceType.RESERVATION, PermissionType.DELETE),
            
            # Client Tool
            "get_client": self.require_permission(ResourceType.CLIENT, PermissionType.READ),
            "update_client": self.require_permission(ResourceType.CLIENT, PermissionType.WRITE),
            "create_client": self.require_permission(ResourceType.CLIENT, PermissionType.WRITE),
        }
        
        # Store wrappers for later use
        self.permission_wrappers = permission_wrappers
        
        self.logger.info(f"Created permission wrappers for {len(permission_wrappers)} agent tools")
    
    async def get_agent_permissions_summary(self, agent_id: str) -> Dict[str, Any]:
        """Get comprehensive summary of agent's permissions"""
        
        # Get agent's roles
        roles = await self.role_manager.get_agent_roles(agent_id)
        
        # Get all permissions for these roles
        all_permissions = set()
        role_details = []
        
        for role in roles:
            # Get role permissions
            role_permissions = await self._get_role_permissions(role.role_id)
            all_permissions.update(role_permissions)
            
            role_details.append({
                "role_id": role.role_id,
                "role_name": role.name,
                "permission_count": len(role_permissions),
                "permissions": list(role_permissions)
            })
        
        # Group permissions by resource type
        permission_groups = {}
        for perm in all_permissions:
            resource_type = perm.get('resource_type', 'unknown')
            if resource_type not in permission_groups:
                permission_groups[resource_type] = []
            permission_groups[resource_type].append({
                "name": perm.get('name'),
                "action": perm.get('permission_type'),
                "scope": perm.get('scope')
            })
        
        return {
            "agent_id": agent_id,
            "roles": role_details,
            "total_permissions": len(all_permissions),
            "permission_groups": permission_groups,
            "summary": {
                "agent_management": len(permission_groups.get('agent', [])),
                "schedule": len(permission_groups.get('schedule', [])),
                "workload": len(permission_groups.get('workload', [])),
                "skills": len(permission_groups.get('skills', [])),
                "performance": len(permission_groups.get('performance', [])),
                "communication": len(permission_groups.get('communication', [])),
                "reservations": len(permission_groups.get('reservation', [])),
                "clients": len(permission_groups.get('client', [])),
                "system": len(permission_groups.get('system', []))
            }
        }
    
    async def _get_role_permissions(self, role_id: str) -> List[Dict[str, Any]]:
        """Get all permissions for a role"""
        
        async with self.role_manager.neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (r:Role {id: $role_id})-[:HAS_PERMISSION]->(p:Permission)
                WHERE p.is_active = true
                RETURN p
            """, role_id=role_id)
            
            permissions = []
            async for record in result:
                permissions.append(dict(record["p"]))
            
            return permissions
    
    async def setup_workflow_permission_checks(self):
        """Setup permission checks for LangGraph workflows"""
        
        # This would integrate with the LangGraph workflow system
        # to check permissions at each workflow node
        
        workflow_permission_checks = {
            # Workflow node permissions
            "assign_task": {
                "resource": ResourceType.WORKLOAD,
                "action": PermissionType.WRITE,
                "description": "Assign task to agent"
            },
            "execute_task": {
                "resource": ResourceType.WORKLOAD,
                "action": PermissionType.EXECUTE,
                "description": "Execute assigned task"
            },
            "access_reservation": {
                "resource": ResourceType.RESERVATION,
                "action": PermissionType.READ,
                "description": "Access reservation data"
            },
            "modify_reservation": {
                "resource": ResourceType.RESERVATION,
                "action": PermissionType.WRITE,
                "description": "Modify reservation"
            },
            "view_performance": {
                "resource": ResourceType.PERFORMANCE,
                "action": PermissionType.READ,
                "description": "View performance metrics"
            },
            "manage_schedule": {
                "resource": ResourceType.SCHEDULE,
                "action": PermissionType.MANAGE,
                "description": "Manage agent schedules"
            }
        }
        
        # Store workflow permission checks
        self.workflow_permission_checks = workflow_permission_checks
        
        self.logger.info(f"Setup permission checks for {len(workflow_permission_checks)} workflow nodes")
    
    async def check_workflow_permission(
        self,
        agent_id: str,
        node_name: str,
        context_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Check permission for workflow node execution"""
        
        if node_name not in self.workflow_permission_checks:
            # No specific permission required for this node
            return True
        
        node_config = self.workflow_permission_checks[node_name]
        
        return await self.check_permission(
            agent_id=agent_id,
            resource_type=node_config["resource"],
            action=node_config["action"],
            context_data=context_data
        )

# Initialize the integration layer
permission_integration = RolePermissionIntegration()

# Export permission decorators and utilities
__all__ = [
    'permission_integration',
    'require_permission',
    'PermissionDeniedError',
    'RolePermissionIntegration'
]

# Global require_permission decorator for easy use
def require_permission(
    resource_type: ResourceType,
    action: PermissionType,
    resource_id_param: Optional[str] = None,
    context_check: bool = True
):
    """Global permission decorator using the integration layer"""
    return permission_integration.require_permission(
        resource_type=resource_type,
        action=action,
        resource_id_param=resource_id_param,
        context_check=context_check
    )