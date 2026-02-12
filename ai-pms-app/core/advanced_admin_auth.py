# ai-pms-app/core/advanced_admin_auth.py
"""
Advanced Admin Authentication & Authorization System
Enterprise-grade security with JWT, RBAC, and audit trails
"""

import logging
from typing import Dict, Any, List, Optional, Set, Union
from datetime import datetime, timedelta
from enum import Enum
import uuid
import jwt
import hashlib
import secrets
import json
from fastapi import HTTPException, Depends, Request
from starlette.status import HTTP_401_UNAUTHORIZED, HTTP_403_FORBIDDEN
from pydantic import BaseModel

from .config import settings
from .redis_manager import redis_manager
from .neo4j_ogm import neo4j_ogm_manager as neo4j_manager
from .event_bus import event_bus

logger = logging.getLogger(__name__)


class AdminRole(str, Enum):
    """Admin role hierarchy"""
    
    SUPER_ADMIN = "super_admin"
    SYSTEM_ADMIN = "system_admin"
    DEPARTMENT_ADMIN = "department_admin"
    OPERATOR = "operator"
    VIEWER = "viewer"


class PermissionScope(str, Enum):
    """Permission scope levels"""
    
    SYSTEM = "system"
    DEPARTMENT = "department"
    AGENT = "agent"
    CONFIGURATION = "configuration"
    AUDIT = "audit"
    MONITORING = "monitoring"
    USER_MANAGEMENT = "user_management"


class AdminAction(str, Enum):
    """Admin actions for permissions"""
    
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    APPROVE = "approve"
    EXPORT = "export"
    IMPORT = "import"


class AdminSession(BaseModel):
    """Admin session model"""
    
    session_id: str
    admin_id: str
    admin_name: str
    email: str
    roles: List[AdminRole]
    permissions: Set[str]
    department_access: List[str]
    created_at: datetime
    expires_at: datetime
    last_activity: datetime
    ip_address: str
    user_agent: str
    is_active: bool = True
    
    @property
    def is_expired(self) -> bool:
        """Check if session is expired"""
        return datetime.utcnow() > self.expires_at
    
    @property
    def needs_refresh(self) -> bool:
        """Check if session needs refresh"""
        return datetime.utcnow() > (self.last_activity + timedelta(hours=1))


class AdminUser(BaseModel):
    """Admin user model"""
    
    admin_id: str
    username: str
    email: str
    full_name: str
    roles: List[AdminRole]
    permissions: Set[str]
    department_access: List[str]
    is_active: bool = True
    created_at: datetime
    last_login: Optional[datetime] = None
    failed_login_attempts: int = 0
    locked_until: Optional[datetime] = None
    password_hash: str
    mfa_secret: Optional[str] = None
    mfa_enabled: bool = False
    
    @property
    def is_locked(self) -> bool:
        """Check if account is locked"""
        return self.locked_until and datetime.utcnow() < self.locked_until


class RolePermissionMatrix:
    """Role-based permission matrix"""
    
    ROLE_PERMISSIONS = {
        AdminRole.SUPER_ADMIN: {
            "system": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE, AdminAction.DELETE, AdminAction.EXECUTE],
            "department": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE, AdminAction.DELETE, AdminAction.EXECUTE],
            "agent": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE, AdminAction.DELETE, AdminAction.EXECUTE],
            "configuration": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE, AdminAction.DELETE, AdminAction.EXECUTE, AdminAction.IMPORT],
            "audit": [AdminAction.READ, AdminAction.EXPORT],
            "monitoring": [AdminAction.READ, AdminAction.EXPORT],
            "user_management": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE, AdminAction.DELETE, AdminAction.APPROVE],
        },
        AdminRole.SYSTEM_ADMIN: {
            "system": [AdminAction.READ, AdminAction.UPDATE, AdminAction.EXECUTE],
            "department": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE, AdminAction.DELETE],
            "agent": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE, AdminAction.DELETE],
            "configuration": [AdminAction.READ, AdminAction.UPDATE],
            "audit": [AdminAction.READ],
            "monitoring": [AdminAction.READ],
            "user_management": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE],
        },
        AdminRole.DEPARTMENT_ADMIN: {
            "department": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE],
            "agent": [AdminAction.CREATE, AdminAction.READ, AdminAction.UPDATE],
            "configuration": [AdminAction.READ],
            "audit": [AdminAction.READ],
            "monitoring": [AdminAction.READ],
        },
        AdminRole.OPERATOR: {
            "agent": [AdminAction.READ, AdminAction.UPDATE],
            "configuration": [AdminAction.READ],
            "audit": [AdminAction.READ],
            "monitoring": [AdminAction.READ],
        },
        AdminRole.VIEWER: {
            "agent": [AdminAction.READ],
            "configuration": [AdminAction.READ],
            "audit": [AdminAction.READ],
            "monitoring": [AdminAction.READ],
        },
    }


class AdvancedAdminAuth:
    """
    Advanced admin authentication system with enterprise features
    Supports JWT tokens, session management, MFA, and comprehensive audit trails
    """
    
    def __init__(self):
        self.redis_manager = redis_manager
        self.neo4j_manager = neo4j_manager
        self.jwt_secret = settings.JWT_SECRET_KEY
        self.jwt_algorithm = "HS256"
        self.session_timeout = timedelta(hours=8)
        self.max_failed_attempts = 5
        self.lockout_duration = timedelta(minutes=30)
        self.permission_matrix = RolePermissionMatrix()
    
    async def initialize(self):
        """Initialize the authentication system"""
        try:
            # Create default super admin if none exists
            await self._create_default_admin()
            logger.info("Advanced admin authentication system initialized")
        except Exception as e:
            logger.error(f"Failed to initialize admin auth: {e}")
            raise
    
    # ==================== USER MANAGEMENT ====================
    
    async def create_admin_user(
        self,
        username: str,
        email: str,
        full_name: str,
        password: str,
        roles: List[AdminRole] = None,
        department_access: List[str] = None,
        created_by: str = "system"
    ) -> Dict[str, Any]:
        """Create a new admin user"""
        try:
            # Check if user already exists
            existing_user = await self._get_admin_user_by_username(username)
            if existing_user:
                return {"success": False, "error": "Admin user already exists"}
            
            existing_email = await self._get_admin_user_by_email(email)
            if existing_email:
                return {"success": False, "error": "Email already registered"}
            
            # Validate password strength
            password_validation = self._validate_password(password)
            if not password_validation["valid"]:
                return {"success": False, "error": password_validation["error"]}
            
            # Hash password
            password_hash = self._hash_password(password)
            
            # Create admin user
            admin_user = AdminUser(
                admin_id=str(uuid.uuid4()),
                username=username,
                email=email,
                full_name=full_name,
                roles=roles or [AdminRole.VIEWER],
                permissions=set(),
                department_access=department_access or [],
                is_active=True,
                created_at=datetime.utcnow(),
                password_hash=password_hash,
            )
            
            # Calculate permissions based on roles
            admin_user.permissions = self._calculate_permissions(admin_user.roles)
            
            # Store in database
            await self._store_admin_user(admin_user)
            
            # Log user creation
            await event_bus.publish_admin_user_created(
                admin_id=admin_user.admin_id,
                username=username,
                roles=[r.value for r in admin_user.roles],
                created_by=created_by
            )
            
            logger.info(f"Created admin user '{username}' with roles {[r.value for r in admin_user.roles]}")
            
            return {
                "success": True,
                "admin_id": admin_user.admin_id,
                "username": username,
                "roles": [r.value for r in admin_user.roles],
                "created_at": admin_user.created_at.isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to create admin user '{username}': {e}")
            return {"success": False, "error": str(e)}
    
    async def authenticate_admin(
        self,
        username: str,
        password: str,
        ip_address: str,
        user_agent: str,
        mfa_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Authenticate admin user and create session"""
        try:
            # Get admin user
            admin_user = await self._get_admin_user_by_username(username)
            if not admin_user:
                await self._log_failed_attempt(username, ip_address, "User not found")
                return {"success": False, "error": "Invalid credentials"}
            
            # Check if account is locked
            if admin_user.is_locked:
                return {"success": False, "error": "Account is temporarily locked"}
            
            # Check if account is active
            if not admin_user.is_active:
                return {"success": False, "error": "Account is disabled"}
            
            # Verify password
            if not self._verify_password(password, admin_user.password_hash):
                await self._handle_failed_login(admin_user, ip_address)
                return {"success": False, "error": "Invalid credentials"}
            
            # Verify MFA if enabled
            if admin_user.mfa_enabled:
                if not mfa_token or not await self._verify_mfa_token(admin_user, mfa_token):
                    await self._handle_failed_login(admin_user, ip_address)
                    return {"success": False, "error": "Invalid MFA token"}
            
            # Reset failed attempts
            await self._reset_failed_attempts(admin_user.admin_id)
            
            # Create session
            session = await self._create_session(admin_user, ip_address, user_agent)
            
            # Update last login
            await self._update_last_login(admin_user.admin_id)
            
            # Log successful login
            await event_bus.publish_admin_login(
                admin_id=admin_user.admin_id,
                username=username,
                ip_address=ip_address,
                session_id=session.session_id
            )
            
            logger.info(f"Admin user '{username}' authenticated successfully")
            
            return {
                "success": True,
                "access_token": self._generate_jwt_token(session),
                "refresh_token": self._generate_refresh_token(session),
                "session_id": session.session_id,
                "expires_at": session.expires_at.isoformat(),
                "admin_info": {
                    "admin_id": admin_user.admin_id,
                    "username": username,
                    "full_name": admin_user.full_name,
                    "roles": [r.value for r in admin_user.roles],
                    "permissions": list(admin_user.permissions),
                }
            }
            
        except Exception as e:
            logger.error(f"Authentication failed for '{username}': {e}")
            return {"success": False, "error": "Authentication failed"}
    
    async def refresh_session(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh admin session using refresh token"""
        try:
            # Decode refresh token
            payload = jwt.decode(refresh_token, self.jwt_secret, algorithms=[self.jwt_algorithm])
            session_id = payload.get("session_id")
            
            if not session_id:
                return {"success": False, "error": "Invalid refresh token"}
            
            # Get session
            session = await self._get_session(session_id)
            if not session or session.is_expired or not session.is_active:
                return {"success": False, "error": "Session expired or invalid"}
            
            # Update session
            session.last_activity = datetime.utcnow()
            session.expires_at = datetime.utcnow() + self.session_timeout
            
            # Store updated session
            await self._store_session(session)
            
            # Generate new tokens
            return {
                "success": True,
                "access_token": self._generate_jwt_token(session),
                "refresh_token": self._generate_refresh_token(session),
                "expires_at": session.expires_at.isoformat(),
            }
            
        except jwt.ExpiredSignatureError:
            return {"success": False, "error": "Refresh token expired"}
        except jwt.InvalidTokenError:
            return {"success": False, "error": "Invalid refresh token"}
        except Exception as e:
            logger.error(f"Session refresh failed: {e}")
            return {"success": False, "error": "Session refresh failed"}
    
    async def logout_admin(self, session_id: str) -> Dict[str, Any]:
        """Logout admin user and invalidate session"""
        try:
            # Get session
            session = await self._get_session(session_id)
            if not session:
                return {"success": False, "error": "Session not found"}
            
            # Invalidate session
            session.is_active = False
            await self._store_session(session)
            
            # Remove from Redis cache
            await self.redis_manager.delete(f"session:{session_id}")
            
            # Log logout
            await event_bus.publish_admin_logout(
                admin_id=session.admin_id,
                username=session.admin_name,
                session_id=session_id
            )
            
            logger.info(f"Admin user '{session.admin_name}' logged out")
            
            return {"success": True, "logged_out_at": datetime.utcnow().isoformat()}
            
        except Exception as e:
            logger.error(f"Logout failed for session {session_id}: {e}")
            return {"success": False, "error": "Logout failed"}
    
    # ==================== AUTHORIZATION ====================
    
    async def verify_permission(
        self,
        admin_id: str,
        scope: PermissionScope,
        action: AdminAction,
        resource_id: Optional[str] = None
    ) -> bool:
        """Verify if admin has permission for specific action"""
        try:
            # Get admin user
            admin_user = await self._get_admin_user(admin_id)
            if not admin_user or not admin_user.is_active:
                return False
            
            # Check specific permission
            permission_key = f"{scope.value}:{action.value}"
            if permission_key in admin_user.permissions:
                # For department-scoped permissions, check department access
                if scope == PermissionScope.DEPARTMENT and resource_id:
                    return resource_id in admin_user.department_access
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Permission verification failed: {e}")
            return False
    
    async def require_permission(
        self,
        scope: PermissionScope,
        action: AdminAction,
        resource_id: Optional[str] = None
    ):
        """FastAPI dependency to require specific permission"""
        async def dependency(current_session: AdminSession = Depends(self.get_current_session)):
            if not await self.verify_permission(
                admin_id=current_session.admin_id,
                scope=scope,
                action=action,
                resource_id=resource_id
            ):
                raise HTTPException(
                    status_code=HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions for {action.value} on {scope.value}"
                )
            return current_session
        return dependency
    
    async def get_current_session(self, request: Request) -> AdminSession:
        """FastAPI dependency to get current admin session"""
        try:
            # Extract token from Authorization header
            auth_header = request.headers.get("Authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                raise HTTPException(
                    status_code=HTTP_401_UNAUTHORIZED,
                    detail="Missing or invalid authorization header"
                )
            
            token = auth_header.split(" ")[1]
            
            # Decode JWT token
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.jwt_algorithm])
            session_id = payload.get("session_id")
            
            if not session_id:
                raise HTTPException(
                    status_code=HTTP_401_UNAUTHORIZED,
                    detail="Invalid token structure"
                )
            
            # Get session
            session = await self._get_session(session_id)
            if not session or session.is_expired or not session.is_active:
                raise HTTPException(
                    status_code=HTTP_401_UNAUTHORIZED,
                    detail="Session expired or invalid"
                )
            
            # Update last activity
            session.last_activity = datetime.utcnow()
            await self._store_session(session)
            
            return session
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=HTTP_401_UNAUTHORIZED,
                detail="Token expired"
            )
        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Session validation failed: {e}")
            raise HTTPException(
                status_code=HTTP_401_UNAUTHORIZED,
                detail="Authentication failed"
            )
    
    # ==================== USER MANAGEMENT ====================
    
    async def update_admin_user(
        self,
        admin_id: str,
        updated_by: str,
        roles: Optional[List[AdminRole]] = None,
        department_access: Optional[List[str]] = None,
        is_active: Optional[bool] = None,
        full_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update admin user details"""
        try:
            # Get current admin user
            admin_user = await self._get_admin_user(admin_id)
            if not admin_user:
                return {"success": False, "error": "Admin user not found"}
            
            # Update fields
            if roles is not None:
                admin_user.roles = roles
                admin_user.permissions = self._calculate_permissions(roles)
            
            if department_access is not None:
                admin_user.department_access = department_access
            
            if is_active is not None:
                admin_user.is_active = is_active
            
            if full_name is not None:
                admin_user.full_name = full_name
            
            # Store updated user
            await self._store_admin_user(admin_user)
            
            # Invalidate all active sessions for this user if deactivated
            if not is_active:
                await self._invalidate_user_sessions(admin_id)
            
            # Log update
            await event_bus.publish_admin_user_updated(
                admin_id=admin_id,
                username=admin_user.username,
                updated_by=updated_by
            )
            
            logger.info(f"Updated admin user '{admin_user.username}'")
            
            return {
                "success": True,
                "admin_id": admin_id,
                "updated_fields": [f for f in ["roles", "department_access", "is_active", "full_name"] if locals().get(f) is not None],
            }
            
        except Exception as e:
            logger.error(f"Failed to update admin user {admin_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def reset_admin_password(
        self,
        admin_id: str,
        new_password: str,
        reset_by: str
    ) -> Dict[str, Any]:
        """Reset admin user password"""
        try:
            # Get admin user
            admin_user = await self._get_admin_user(admin_id)
            if not admin_user:
                return {"success": False, "error": "Admin user not found"}
            
            # Validate new password
            password_validation = self._validate_password(new_password)
            if not password_validation["valid"]:
                return {"success": False, "error": password_validation["error"]}
            
            # Update password
            admin_user.password_hash = self._hash_password(new_password)
            await self._store_admin_user(admin_user)
            
            # Invalidate all sessions (force re-login)
            await self._invalidate_user_sessions(admin_id)
            
            # Log password reset
            await event_bus.publish_admin_password_reset(
                admin_id=admin_id,
                username=admin_user.username,
                reset_by=reset_by
            )
            
            logger.info(f"Password reset for admin user '{admin_user.username}'")
            
            return {
                "success": True,
                "admin_id": admin_id,
                "reset_at": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to reset password for admin {admin_id}: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== PRIVATE METHODS ====================
    
    def _validate_password(self, password: str) -> Dict[str, Any]:
        """Validate password strength"""
        if len(password) < 8:
            return {"valid": False, "error": "Password must be at least 8 characters"}
        
        if not any(c.isupper() for c in password):
            return {"valid": False, "error": "Password must contain at least one uppercase letter"}
        
        if not any(c.islower() for c in password):
            return {"valid": False, "error": "Password must contain at least one lowercase letter"}
        
        if not any(c.isdigit() for c in password):
            return {"valid": False, "error": "Password must contain at least one digit"}
        
        special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
        if not any(c in special_chars for c in password):
            return {"valid": False, "error": "Password must contain at least one special character"}
        
        return {"valid": True}
    
    def _hash_password(self, password: str) -> str:
        """Hash password using SHA-256 with salt"""
        salt = secrets.token_hex(32)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{password_hash}"
    
    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        try:
            salt, hash_value = password_hash.split(":")
            computed_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            return computed_hash == hash_value
        except:
            return False
    
    def _calculate_permissions(self, roles: List[AdminRole]) -> Set[str]:
        """Calculate permissions based on roles"""
        permissions = set()
        
        for role in roles:
            role_permissions = self.permission_matrix.ROLE_PERMISSIONS.get(role, {})
            for scope, actions in role_permissions.items():
                for action in actions:
                    permissions.add(f"{scope}:{action}")
        
        return permissions
    
    def _generate_jwt_token(self, session: AdminSession) -> str:
        """Generate JWT access token"""
        payload = {
            "session_id": session.session_id,
            "admin_id": session.admin_id,
            "username": session.admin_name,
            "roles": [r.value for r in session.roles],
            "permissions": list(session.permissions),
            "exp": session.expires_at.timestamp(),
            "iat": datetime.utcnow().timestamp(),
            "type": "access"
        }
        
        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
    
    def _generate_refresh_token(self, session: AdminSession) -> str:
        """Generate JWT refresh token"""
        payload = {
            "session_id": session.session_id,
            "admin_id": session.admin_id,
            "exp": (session.expires_at + timedelta(days=30)).timestamp(),
            "iat": datetime.utcnow().timestamp(),
            "type": "refresh"
        }
        
        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
    
    async def _create_session(
        self,
        admin_user: AdminUser,
        ip_address: str,
        user_agent: str
    ) -> AdminSession:
        """Create admin session"""
        session = AdminSession(
            session_id=str(uuid.uuid4()),
            admin_id=admin_user.admin_id,
            admin_name=admin_user.username,
            email=admin_user.email,
            roles=admin_user.roles,
            permissions=admin_user.permissions,
            department_access=admin_user.department_access,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + self.session_timeout,
            last_activity=datetime.utcnow(),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        
        await self._store_session(session)
        return session
    
    async def _store_session(self, session: AdminSession):
        """Store session in Redis and database"""
        # Store in Redis for fast access
        session_data = session.model_dump()
        await self.redis_manager.setex(
            f"session:{session.session_id}",
            int(self.session_timeout.total_seconds()) + 3600,  # Extra buffer
            json.dumps(session_data, default=str)
        )
        
        # Store in Neo4j for persistence
        async with self.neo4j_manager.get_session() as neo4j_session:
            query = """
                MERGE (s:AdminSession {session_id: $session_id})
                SET s += $session_data
            """
            
            await neo4j_session.run(query, {
                "session_id": session.session_id,
                "session_data": session_data
            })
    
    async def _get_session(self, session_id: str) -> Optional[AdminSession]:
        """Get session from cache or database"""
        try:
            # Try Redis first
            cached = await self.redis_manager.get(f"session:{session_id}")
            if cached:
                session_data = json.loads(cached)
                return AdminSession(**session_data)
            
            # Fallback to Neo4j
            async with self.neo4j_manager.get_session() as neo4j_session:
                query = """
                    MATCH (s:AdminSession {session_id: $session_id})
                    RETURN s
                """
                
                result = await neo4j_session.run(query, {"session_id": session_id})
                record = await result.single()
                
                if record:
                    session_data = dict(record["s"])
                    session = AdminSession(**session_data)
                    
                    # Cache in Redis
                    await self.redis_manager.setex(
                        f"session:{session_id}",
                        int(self.session_timeout.total_seconds()) + 3600,
                        json.dumps(session_data, default=str)
                    )
                    
                    return session
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get session {session_id}: {e}")
            return None
    
    async def _store_admin_user(self, admin_user: AdminUser):
        """Store admin user in database"""
        async with self.neo4j_manager.get_session() as session:
            query = """
                MERGE (a:AdminUser {admin_id: $admin_id})
                SET a += $user_data
            """
            
            user_data = admin_user.model_dump()
            user_data["permissions"] = list(user_data["permissions"])  # Convert set to list
            
            await session.run(query, {
                "admin_id": admin_user.admin_id,
                "user_data": user_data
            })
    
    async def _get_admin_user(self, admin_id: str) -> Optional[AdminUser]:
        """Get admin user by ID"""
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (a:AdminUser {admin_id: $admin_id})
                    RETURN a
                """
                
                result = await session.run(query, {"admin_id": admin_id})
                record = await result.single()
                
                if record:
                    user_data = dict(record["a"])
                    user_data["permissions"] = set(user_data.get("permissions", []))
                    return AdminUser(**user_data)
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to get admin user {admin_id}: {e}")
            return None
    
    async def _get_admin_user_by_username(self, username: str) -> Optional[AdminUser]:
        """Get admin user by username"""
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (a:AdminUser {username: $username})
                    RETURN a
                """
                
                result = await session.run(query, {"username": username})
                record = await result.single()
                
                if record:
                    user_data = dict(record["a"])
                    user_data["permissions"] = set(user_data.get("permissions", []))
                    return AdminUser(**user_data)
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to get admin user by username '{username}': {e}")
            return None
    
    async def _get_admin_user_by_email(self, email: str) -> Optional[AdminUser]:
        """Get admin user by email"""
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (a:AdminUser {email: $email})
                    RETURN a
                """
                
                result = await session.run(query, {"email": email})
                record = await result.single()
                
                if record:
                    user_data = dict(record["a"])
                    user_data["permissions"] = set(user_data.get("permissions", []))
                    return AdminUser(**user_data)
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to get admin user by email '{email}': {e}")
            return None
    
    async def _create_default_admin(self):
        """Create default super admin user"""
        existing_admin = await self._get_admin_user_by_username("admin")
        if not existing_admin:
            await self.create_admin_user(
                username="admin",
                email="admin@hotel-ai.com",
                full_name="System Administrator",
                password="Admin123!@#",  # Change in production
                roles=[AdminRole.SUPER_ADMIN],
                created_by="system"
            )
            logger.warning("Created default admin user - change password immediately!")
    
    async def _handle_failed_login(self, admin_user: AdminUser, ip_address: str):
        """Handle failed login attempt"""
        admin_user.failed_login_attempts += 1
        
        if admin_user.failed_login_attempts >= self.max_failed_attempts:
            admin_user.locked_until = datetime.utcnow() + self.lockout_duration
        
        await self._store_admin_user(admin_user)
        
        # Log failed attempt
        await event_bus.publish_admin_login_failed(
            admin_id=admin_user.admin_id,
            username=admin_user.username,
            ip_address=ip_address,
            reason="Invalid credentials"
        )
    
    async def _reset_failed_attempts(self, admin_id: str):
        """Reset failed login attempts"""
        admin_user = await self._get_admin_user(admin_id)
        if admin_user:
            admin_user.failed_login_attempts = 0
            admin_user.locked_until = None
            await self._store_admin_user(admin_user)
    
    async def _invalidate_user_sessions(self, admin_id: str):
        """Invalidate all sessions for a user"""
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (s:AdminSession {admin_id: $admin_id, is_active: true})
                    SET s.is_active = false, s.invalidated_at = $timestamp
                """
                
                await session.run(query, {
                    "admin_id": admin_id,
                    "timestamp": datetime.utcnow()
                })
            
            # Clear from Redis
            pattern = f"session:*"
            keys = await self.redis_manager.keys(pattern)
            for key in keys:
                cached = await self.redis_manager.get(key)
                if cached:
                    session_data = json.loads(cached)
                    if session_data.get("admin_id") == admin_id:
                        await self.redis_manager.delete(key)
            
        except Exception as e:
            logger.error(f"Failed to invalidate sessions for admin {admin_id}: {e}")
    
    async def _verify_mfa_token(self, admin_user: AdminUser, token: str) -> bool:
        """Verify MFA token (simplified implementation)"""
        # In production, use proper TOTP libraries like pyotp
        if not admin_user.mfa_enabled or not admin_user.mfa_secret:
            return True  # MFA not required
        
        # Simplified verification for demo
        # In production, verify using time-based OTP
        return token == "123456"  # Temporary verification
    
    async def _update_last_login(self, admin_id: str):
        """Update last login timestamp"""
        admin_user = await self._get_admin_user(admin_id)
        if admin_user:
            admin_user.last_login = datetime.utcnow()
            await self._store_admin_user(admin_user)


# Global authentication instance
advanced_admin_auth = AdvancedAdminAuth()


# ==================== FASTAPI DEPENDENCIES ====================

async def get_current_admin_session(request: Request) -> AdminSession:
    """Get current admin session from request"""
    return await advanced_admin_auth.get_current_session(request)


async def require_super_admin(current_session: AdminSession = Depends(get_current_admin_session)):
    """Require super admin role"""
    if AdminRole.SUPER_ADMIN not in current_session.roles:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="Super admin access required"
        )
    return current_session


async def require_system_admin(current_session: AdminSession = Depends(get_current_admin_session)):
    """Require system admin role or higher"""
    if not any(role in current_session.roles for role in [AdminRole.SUPER_ADMIN, AdminRole.SYSTEM_ADMIN]):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="System admin access required"
        )
    return current_session


def require_permission(scope: PermissionScope, action: AdminAction, resource_id: Optional[str] = None):
    """Custom dependency for requiring specific permission"""
    return advanced_admin_auth.require_permission(scope, action, resource_id)