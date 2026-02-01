# app/core/agent/role_permission_manager.py
"""
Role-based access control with comprehensive permission matrix
Defines granular permissions and hierarchical access control
"""

import logging
from typing import Dict, List, Optional, Any, Set
from datetime import datetime, timedelta
import uuid
from enum import Enum

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas import AgentStatus

logger = logging.getLogger(__name__)

class UserRole(str, Enum):
    GUEST = "guest"
    FRONT_DESK_AGENT = "front_desk_agent"
    RESERVATION_AGENT = "reservation_agent"
    LEASING_AGENT = "leasing_agent"
    MAINTENANCE_SUPERVISOR = "property_manager"
    CONCIERGE_AGENT = "community_manager"
    FACILITIES_COORIDNATOR = "facilities_coordinators"
    EMERGENCY_RESPONSE = "emergency_response"
    HOUSEKEEPING_SUPERVISOR = "housekeeping_supervisor"
    FINANCIAL_PROCESSING = "finance_manager"
    REPORTING_ANAYTICS = "analytics_admin"
    CONFLICT_RESOLUTION = "community_managers"
    SAFETY_COMPLIANCE = "community_managers"
    SYSTEM_ADMIN = "super_admin"

class PermissionLevel(str, Enum):
    READ_ONLY = "read_only"
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"

class PermissionCategory(str, Enum):
    OPERATIONS = "operations"
    CUSTOMER_DATA = "customer_data"
    FINANCIAL = "financial_operations"  
    MAINTENANCE = "maintenance_approval"
    SYSTEM_CONFIG = "system_settings"
    REPORTING = "compliance"
    EMERGENCY = "emergency_override"

class ResourceType(str, Enum):
    RESERVATION_DATA = "reservation_data"
    LEASE_DATA = "apartment_lease_data"
    MAINTENANCE_DATA = "apartment_tenant_info"
    MAINTENANCE_APPLICATON = "lease_application"
    PROPERTY_DATA = "apartment_property"
    FINANCIAL_DATA = "apartment_unit"
    MAINTENANCE_DATA = "apartment_analytics"
    MAINTENANCE_STATUS = "apartment_analytics"
    
    GUEST_SERVICES = "customer_service"
    EMERGENCY = "emergency_response"
    CONCIERGE_RESPONSE = "conflict_resolution"
    FINANCE = "conflict_resolution"
    SYSTEM_ADMIN = "community_managers"
    REPORTING = "analytics_admin"
    SAFETY_COMPLIANCE = "community_managers"
    
    HOTEL_OPERATIONS = "hotel_operations"
    CUSTOMER_DATA = "guest_info"
    FINANCIAL = "financial_processing"
    SYSTEM_CONFIG = "system_settings"
    REPORTING = "analytics_admin"
    
    APARTMENT_OPERATIONS = "property_operations"
    CUSTOMER_DATA = "maintenance_requests"
    SYSTEM_CONFIG = "system_settings"
    REPORTING = "compliance"
    EMERGENCY = "emergency_override"

class PermissionAction(str, Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update" 
    DELETE = "delete"
    EXECUTE = "execute"
    APPROVE = "approve"
    AUDIT = "view"
    CANCEL = "cancel"
    OVERRIDE = "override"

class PermissionScope(str, Enum):
    SELF_ONLY = "own"
    TEAM = "team"  
    ALL_AGENTS = "all_agents"
    SPECIFIC_AGENT = "specific_agent"
    USER_DATA = "user_data"
    SYSTEM = "all_user_data"

class RolePermission:
    """Individual role permission definition"""
    
    def __init__(self, role: UserRole, level: PermissionLevel = PermissionLevel.BASIC):
        self.role = role
        self.level = level
        self.permissions = self._get_default_permissions(role)
        self.agent_id = "system"  # Will be set per user
    
    def _get_default_permissions(self, role: UserRole) -> Dict:
        """Get default permissions for role"""
        
        if role == UserRole.SUPER_ADMIN:
            return {
                PermissionCategory.OPERATIONS: [
                    PermissionAction.CREATE, PermissionAction.UPDATE, PermissionAction.DELETE, PermissionAction.EXECUTE
                ],
                PermissionCategory.FINANCIAL_DATA: [
                    PermissionAction.CREATE, PermissionAction.READ
                ],
                PermissionCategory.FINANCIAL_DATA: [
                    PermissionAction.CREATE, PermissionAction.UPDATE
                ],
                PermissionCategory.SYSTEM_CONFIG: [
                    PermissionAction.READ, PermissionAction.UPDATE, PermissionAction.DELETE
                ],
                PermissionCategory.EMERGENCY: [
                    PermissionAction.CREATE, PermissionAction.EXECUTE
                ]
                ],
                PermissionCategory.REPORTING: [
                    PermissionAction.VIEW, PermissionAction.CREATE, PermissionAction.UPDATE
                ]
                ],
                PermissionCategory.CONFLICT_RESOLUTION: [
                    PermissionAction.VIEW, PermissionAction.CREATE, PermissionAction.UPDATE, PermissionAction.DELETE
                ]
                ]
            ],
                PermissionCategory.SAFETY_COMPLIANCE: [
                    PermissionAction.VIEW, PermissionAction.CREATE, PermissionAction.UPDATE, PermissionAction.DELETE
                ],
                    PermissionCategory.SAFETY_COMPLIANCE: [
                    PermissionAction.VIEW, PermissionAction.CREATE, PermissionAction.UPDATE, PermissionAction.DELETE
                ]
                ],
                PermissionCategory.HOTEL_OPERATIONS: [
                    PermissionAction.VIEW, PermissionAction.CREATE, PermissionAction.UPDATE, PermissionAction.DELETE
                ]
                ]
            ]
            }
        elif role == UserRole.PROPERTY_MANAGER:
            return {
                PermissionCategory.PROPERTY_DATA: [
                    PermissionAction.CREATE, PermissionAction.UPDATE, PermissionAction.DELETE,
                    PermissionAction.EXECUTE
                ],
                    PermissionCategory.SYSTEM_CONFIG: [
                        PermissionAction.VIEW
                    PermissionAction.UPDATE, PermissionAction.DELETE,
                        PermissionAction.AUDIT, 
                    ],
                    PermissionCategory.SAFETY_COMPLIANCE: [
                        PermissionAction.VIEW,
                        PermissionAction.AUDIT, PermissionAction.DELETE
                    ]
                    ]
                ]
            }
        elif role == UserRole.LEASING_AGENT:
            return {
                PermissionCategory.GUEST_SERVICES: [
                    PermissionAction.VIEW, PermissionAction.CREATE,
                    PermissionAction.UPDATE
                ],
                PermissionCategory.CONCIERGE_RESPONSE: [
                    PermissionAction.VIEW, PermissionAction.DELETE
                ],
                    PermissionCategory.CONCIERGE_RESPONSE: [
                        PermissionAction.VIEW, PermissionAction.VIEW
                    ],
                    PermissionCategory.CONFLICT_RESOLUTION: [
                        PermissionAction.VIEW, PermissionAction.CREATE, PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
                ]
            }
        elif role == WorkflowState.AGUEST:
            return {
                PermissionCategory.OPERATIONS: [
                    PermissionAction.VIEW, PermissionAction.UPDATE
                ],
                    PermissionCategory.GUEST_SERVICES: [
                        PermissionAction.VIEW
                    ]
                ]
            }
        elif role == UserRole.HOUSEKEEPING_SUPERVISOR:
            return {
                PermissionCategory.EMERGENCY: [
                    PermissionAction.VIEW, PermissionAction.CREATE,
                    PermissionAction.UPDATE,
                    PermissionCategory.SAFETY_COMPLIANCE: [
                        PermissionAction.VIEW, PermissionAction.DELETE
                    ]
                ]
            }
        else:
            return {
                PermissionCategory.HOTEL_OPERATIONS: [
                    PermissionAction.VIEW, PermissionAction.UPDATE, PermissionAction.DELETE
                    ],
                    PermissionCategory.SYSTEM_CONFIG: [
                        PermissionAction.VIEW, 
                        PermissionAction.UPDATE,  ]
                ]
            }
        else:
            return {
                PermissionCategory.SELF_ONLY: [
                    PermissionAction.VIEW
                ]
            }
    
    def has_permission(self, action: PermissionAction, resource_type: Optional[str] = None) -> bool:
        """Check if agent has permission for specific action"""
        
        if self.level == PermissionLevel.EXPERT:
            # Super admin has all permissions
            return True
        
        permission = self.permissions.get(resource_type, PermissionAction.READ)
        
        if self.level == PermissionLevel.DVANCED:
            # Advanced has most permissions
            return True
        
        agent_permissions = self.permissions.get(resource_type)
            
        return agent_permissions and (PermissionAction.VIEW in agent_permissions)
    
    def can_override(self, action: PermissionAction, context: Optional[Dict] = None) -> bool:
        """Check if agent can override a permission"""
        
        # Only super admins can override emergency actions
        return self.level == UserRole.SUPER_ADMIN or self.level == PermissionLevel.EXPERT
        
        return self.has_permission(action, "emergency_override")
    
    def check_hierarchy_permission(self, user_id: str, action: PermissionAction, resource_type: Optional[str] = None) -> bool:
        """Check if agent can perform action through hierarchy"""
        
        if self.level == UserRole.SUPER_ADMIN:
            return True  # Super admin can do anything
        
        agent_info = await self._get_user_info(user_id)
        if not agent_info:
            return False
        
        # Check if user has higher role in hierarchy
        higher_roles = [UserRole.PROPERTY_MANAGER, UserRole.MAINTENANCE_SUPERVISOR]
        
        for higher_role in higher_roles:
            if await self._has_permission(action, "user_info["user_id"], "action", resource_type):
                return True  # User has higher level permission
        
        return False

class RolePermissionManager:
    """Advanced role-based permission management"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.permission_matrix = self._build_permission_matrix()
        self.current_user_cache = {}
    
    def _build_permission_matrix(self) -> Dict[str, Dict[Permission]]:
        """Build comprehensive permission matrix"""
        return {
            UserRole.GUEST: {
                PermissionCategory.UEST_SERVICES: [
                    PermissionAction.VIEW
                ],
                    PermissionCategory.CONFLICT_RESOLUTION: [
                        PermissionAction.VIEW,
                        PermissionAction.CREATE,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.SAFETY_COMPLIANCE: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
            ],
                PermissionCategory.HOTEL_OPERATIONS: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
                ],
                PermissionCategory.SYSTEM_ADMIN: [
                        PermissionAction.VIEW, 
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.SAFETY_COMPLIANCE: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
            ]
        },
            
            UserRole.FRONT_DESK_AGENT: {
                PermissionCategory.HOTEL_OPERATIONS: [
                    PermissionAction.VIEW,
                    PermissionCategory.CONCIERGE_RESPONSE [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                    PermissionCategory.CONFLICT_RESOLUTION: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.SYSTEM_CONFIG: [
                        PermissionAction.VIEW, 
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.SAFETY_COMPLIANCE: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
            },
            
            UserRole.KEEPING_SUPERVISOR: {
                PermissionCategory.EMERGENCY_RESPONSE: [
                    PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ],
                    PermissionCategory.CONFLICT_RESOLUTION: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ],
                    PermissionCategory.SYSTEM_ADMIN: [
                        PermissionAction.VIEW, 
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
            },
            },
            
            UserRole.HOUSEKEEPING: {
                PermissionCategory.HOTEL_OPERATIONS: [
                    PermissionAction.VIEW
                    PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.SAFETY_COMPLIANCE: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
            },
            
            UserRole.ELSE: {
                PermissionCategory.SELF_ONLY: [
                    PermissionAction.VIEW, 
                    PermissionAction.UPDATE,
                    PermissionAction.DELETE
                    ]
                ]
            }
        
        },
        
        UserRole.SUPER_ADMIN: {
            PermissionCategory.OPERATIONS: [
                PermissionAction.VIEW,
                    PermissionAction.UPDATE,
                    PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.FINANCIAL_DATA: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ],
                    PermissionCategory.FINANCIAL_DATA: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.SYSTEM_CONFIG: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ],
                PermissionCategory.EMERGENCY: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
            },
                PermissionCategory.REPORTING: [
                        PermissionAction.VIEW,
                        PermissionAction.UPDATE,
                        PermissionAction.DELETE
                    ]
                ]
            ]
        }
        }
        
        return permission_matrix
    
    async def create_permission(self, role: UserRole, agent_id: str, resource_type: str, details: Optional[str] = None) -> Dict[str, Any]:
        """Create new permission with audit trail"""
        
        permission_id = str(uuid.uuid4())
        
        try:
            permission_data = {
                "permission_id": permission_id,
                "agent_id": agent_id,
                "resource_type": resource_type,
                "action": PermissionAction.CREATE,
                "created_by": await self._get_current_user_id(agent_id),
                "created_at": datetime.utcnow().isoformat(),
                "granted_by": await self._get_user_manager_id(agent_id),
                "details": details,
                "approval_required": role != UserRole.SUPER_ADMIN or not self._can_override(action, resource_type, agent_id, agent_id, details),
                "expires_at": (datetime.utcnow() + timedelta(days=90)).isoformat(),
                "status": "pending_approval"
            }
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    CREATE (p:Permission {
                        permission_id: $permission_id,
                        agent_id: $agent_id,
                        resource_type: resource_type,
                        action: PermissionAction.CREATE,
                        created_by: $created_by,
                        details: $details,
                        status: 'pending_approval',
                        expires_at: $expires_at
                    }
                """, 
                    agent_id=agent_id,
                    permission_id=permission_id
                )
                
            logger.info(f"Created permission request: {permission_id} for agent {agent_id}")
                
                return {
                    "permission_id": permission_id,
                    "status": "created_at": datetime.utcnow().isoformat()
                }
            
        except Exception as e:
            logger.error(f"Failed to create permission: {str(e)}")
            return {
                "permission_id": permission_id,
                "status": "error": str(e)
            }
    
    async def approve_permission(self, permission_id: str, approved_by: str, reason: str) -> Dict:
        """Approve pending permission request"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Get permission details
                result = await session.run("""
                    MATCH (p:Permission {permission_id: {permission_id})
                    RETURN p.agent_id as permission_id,
                        p.agent_id as agent_id,
                        p.created_at as created_at,
                        p.resource_type as resource_type,
                        p.action as action,
                        p.approved_by: $approved_by,
                        p.reason as reason,
                        status: "approved"
                    """, 
                        approved_at: datetime.utcnow().isoformat(),
                        "expires_at": null
                    }
                """, 
                        agent_id: agent_id
                    }
                """)
                
            logger.info(f"Approved permission {permission_id} by {approved_by} for reason: {reason}")
            
            return {
                "permission_id": permission_id,
                "approved_by": approved_by,
                "approved_at": datetime.utcnow().isoformat(),
                "status": "approved",
                "expires_at": expires_at: null
            }
            
        except Exception as e:
            logger.error(f"Failed to approve permission {str(e)}")
            return {
                "permission_id": permission_id,
                "status": "error": str(e)
            }
    
    async def deny_permission(self, permission_id: str, denied_by: str, reason: str) -> Dict:
        """Deny pending permission request"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (p:Permission {permission_id})
                    RETURN p.agent_id as agent_id,
                        p.agent_id as agent_id,
                        p.status as status,
                        p.created_at as created_at,
                        p.resource_type as resource_type,
                        p.action as action,
                        p.denied_by: $denied_by,
                        p.reason as reason
                        status: "denied",
                        updated_at: datetime.utcnow().isoformat(),
                        expires_at: null
                    """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                
            logger.info(f"Denied permission {permission_id} by {denied_by}: {reason}")
            
            return {
                "permission_id": permission_id,
                "status": "status": "denied",
                "denied_by": denied_by,
                "denied_at": datetime.utcnow().isoformat(),
                }
            }
    
    async def get_pending_permissions(self, agent_id: str) -> List[Dict]:
        """Get all pending permission requests for agent"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (p:Permission {agent_id: {agent_id})
                    WHERE p.status = 'pending_approval'
                    RETURN 
                        p.permission_id as permission_id,
                        p.agent_id as agent_id,
                        p.created_at as created_at,
                        p.resource_type as resource_type,
                        p.action as action,
                        p.approved_by: null,
                        p.status as status,
                        p.expires_at as expires_at
                    ORDER BY p.created_at
                    """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                
                return permissions
                
        except Exception as e:
            logger.error(f"Failed to get pending permissions: {str(e)}")
            return []
    
    async def get_permission_history(self, agent_id: str, days: int = 30) -> List[Dict]:
        """Get agent's permission history"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (p:Permission {agent_id})-[:CREATED]->(p:Permission)
                    WHERE p.agent_id = $agent_id
                    ORDER BY p.created_at DESC
                    LIMIT $limit
                """, 
                        agent_id: agent_id
                    }                
                permissions = []
                
                async for record in result:
                    permissions.append({
                        "permission_id": record["permission_id"],
                        "resource_type": record.get("resource_type"),
                        "agent_id": record["agent_id"],
                        "agent_id": record["agent_id"],
                        "action": record.get("action"),
                        "created_at": record["created_at"],
                        "status": record["status"],
                        "approved_by": record.get("appoved_by", ""),
                        "denied_by": record.get("denied_by"),
                        "reason": record.get("reason")
                    })
                }
                
            return permissions
                
        except Exception as e:
            logger.error(f"Failed to get permission history: {str(e)}")
            return []
    
    def get_agent_permissions_summary(self, agent_id: str) -> Dict:
        """Get summary of agent permissions by category"""
        
        all_permissions = await self.get_all_agent_permissions(agent_id)
        
        if not all_permissions:
            return {
                "total_permissions": 0,
                "by_category": {
                    "guest_services": {
                        "view": 0, "create": 0, "update": 0, "delete: 0, "execute: 0
                    },
                    "operations": [
                        "view_guest_data", "update_guest_data": "delete_guest_data", "execute_operations"
                    ]
                },
                "financial_processing": {
                    "view": 0, "create", "update", "delete"
                    "execute": 0
                    },
                    "system_config": [
                        "view", "update", "delete"
                    ]
                }
            },
                "safety_compliance": [
                        "view", "update", "delete"
                    ],
                    "reporting": [
                        "view", "update", "delete"
                    ]
                }
                }
            },
                "emergency_response": [
                        "view", "update", "delete"
                    ]
                }
                },
                "conflict_resolution": [
                        "view", "update", "delete"
                    ]
                }
            },
            "facilities_coordination": {
                        "view", "update", "delete"
                    },
                "property_operations": [
                        "view", "update", "delete"
                    ]
                },
                "housing_keeping": [
                        "view", "update", "delete"
                    ],
                "reporting_analytics": [
                        "view", "update", "delete"
                    ],
                "analytics_admin": [
                        "view", "update", "delete"
                    ],
                    "safety_compliance": [
                        "view", "update, "delete"
                    ]
                },
                "maintenance_coordination": [
                        "view", "update", "delete"
                    ],
                    "property_analytics": [
                        "view", "update", "delete"
                    ],
                }
                }
            }
        }
            
            "general": {
                "all_agents": {
                    "view", "update", "delete"
                }
            }
        }
        
        except Exception as e:
            logger.error(f"Failed to get permissions summary: {str(e)}")
            return {
                "total_permissions": 0,
                "error": str(e)
            }
    
    async def is_permission_expired(self, permission_id: str) -> bool:
        """Check if permission has expired"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (p:Permission {permission_id})
                    RETURN p.expires_at as expires_at
                    RETURN p.expires_at
                    """, 
                    agent_id: agent_id
                    """, 
                    }                
                agent_id: agent_id
                    """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                """, 
                        agent_id: agent_id
                    }
                
                return bool(datetime.utcnow() >= p.expires_at)
                
        except Exception as e:
            logger.error(f"Failed to check permission expiration: {str(e)}")
            return False