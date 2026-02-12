# app/core/admin_auth.py
"""
Admin Authentication Middleware
Simple authentication for admin API endpoints (to be enhanced later)
"""

import logging
from typing import Optional, Dict, Any
from fastapi import HTTPException, Depends, Query
from starlette.requests import Request

logger = logging.getLogger(__name__)


class AdminAuth:
    """
    Simple admin authentication system.
    In production, this should be replaced with proper JWT or OAuth authentication.
    """

    def __init__(self):
        # Simple admin API key (should be moved to environment variables)
        self.admin_api_key = "admin-key-12345"  # TODO: Move to env vars
        self.admin_tokens = {}  # Simple in-memory token store (use Redis in production)

    async def verify_admin_key(self, api_key: str) -> Dict[str, Any]:
        """Verify admin API key"""
        if not api_key or api_key.strip() == "":
            raise HTTPException(
                status_code=401, 
                detail="Admin API key required"
            )
        
        if api_key != self.admin_api_key:
            raise HTTPException(
                status_code=403, 
                detail="Invalid admin API key"
            )
        
        return {
            "authenticated": True,
            "auth_method": "api_key",
            "access_level": "admin",
            "timestamp": "2024-01-01T00:00:00Z"  # Placeholder
        }

    async def get_current_admin(self, request: Request) -> Dict[str, Any]:
        """Get current admin user from request"""
        # For now, return a generic admin context
        return {
            "admin_id": "system_admin",
            "admin_name": "System Administrator",
            "access_level": "super_admin",
            "authenticated": True,
            "ip_address": request.client.host if request.client else "unknown"
        }

    async def validate_admin_permission(self, required_permission: str) -> bool:
        """Validate admin has required permission"""
        # For now, all authenticated admins have all permissions
        return True


# Global auth instance
admin_auth = AdminAuth()


# ==================== DEPENDENCY FUNCTIONS ====================

async def get_admin_api_key(api_key: str = Query(..., description="Admin API key")):
    """Dependency to get admin API key from query"""
    return api_key


async def verify_admin_auth(api_key: str = Depends(get_admin_api_key)):
    """Dependency to verify admin authentication"""
    try:
        result = await admin_auth.verify_admin_key(api_key)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Admin auth verification failed: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")


async def get_current_admin_user(request: Request, auth: dict = Depends(verify_admin_auth)):
    """Dependency to get current admin user context"""
    try:
        admin_user = await admin_auth.get_current_admin(request)
        admin_user.update(auth)
        return admin_user
    except Exception as e:
        logger.error(f"Failed to get current admin user: {e}")
        raise HTTPException(status_code=500, detail="Failed to get admin context")


async def require_super_admin(current_admin: dict = Depends(get_current_admin_user)):
    """Dependency to require super admin level access"""
    if current_admin.get("access_level") != "super_admin":
        raise HTTPException(
            status_code=403, 
            detail="Super admin access required"
        )
    return current_admin


# ==================== AUTHENTICATION DECORATORS ====================

def require_permission(permission: str):
    """Decorator to require specific permission"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Extract current admin from kwargs (FastAPI dependency injection)
            current_admin = None
            for key, value in kwargs.items():
                if isinstance(value, dict) and "authenticated" in value:
                    current_admin = value
                    break
            
            if not current_admin:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            # Validate permission
            if not await admin_auth.validate_admin_permission(permission):
                raise HTTPException(status_code=403, detail=f"Permission '{permission}' required")
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# ==================== AUDIT LOGGING ====================

async def log_admin_action(
    admin_user: dict,
    action: str,
    target_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    success: bool = True,
    error_message: Optional[str] = None
):
    """Log administrative action for audit trail"""
    try:
        log_entry = {
            "admin_id": admin_user.get("admin_id"),
            "admin_name": admin_user.get("admin_name"),
            "action": action,
            "target_id": target_id,
            "details": details or {},
            "success": success,
            "error_message": error_message,
            "ip_address": admin_user.get("ip_address"),
            "timestamp": "2024-01-01T00:00:00Z"  # TODO: Use real timestamp
        }
        
        # TODO: Store audit log in database
        logger.info(f"Admin action logged: {log_entry}")
        
    except Exception as e:
        logger.error(f"Failed to log admin action: {e}")


# ==================== MIDDLEWARE ====================

class AdminAuditMiddleware:
    """Middleware to audit all admin API requests"""
    
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http" and scope.get("path", "").startswith("/admin/"):
            # This is an admin request - add audit logging
            await self.audit_request(scope, receive, send)
        else:
            # Pass through non-admin requests
            await self.app(scope, receive, send)

    async def audit_request(self, scope, receive, send):
        """Audit incoming admin request"""
        try:
            # Extract request information
            method = scope.get("method", "UNKNOWN")
            path = scope.get("path", "UNKNOWN")
            client_host = scope.get("client", [None, None])[0]
            
            # Log the request
            logger.info(f"Admin API request: {method} {path} from {client_host}")
            
            # Process the request
            await self.app(scope, receive, send)
            
        except Exception as e:
            logger.error(f"Admin request audit failed: {e}")
            await self.app(scope, receive, send)


# ==================== SECURITY UTILITIES ====================

class AdminSecurityUtils:
    """Security utilities for admin operations"""
    
    @staticmethod
    def validate_input(input_data: Any, max_length: int = 1000) -> bool:
        """Validate input data for security"""
        if not input_data:
            return True
        
        if isinstance(input_data, str):
            return len(input_data) <= max_length and not any(char in input_data for char in ['<', '>', '"', "'", '&'])
        
        if isinstance(input_data, dict):
            return all(AdminSecurityUtils.validate_input(v, max_length) for v in input_data.values())
        
        if isinstance(input_data, list):
            return all(AdminSecurityUtils.validate_input(item, max_length) for item in input_data)
        
        return True

    @staticmethod
    def sanitize_for_logging(data: Any) -> str:
        """Sanitize data for logging (remove sensitive information)"""
        if isinstance(data, dict):
            sanitized = {}
            for key, value in data.items():
                if any(sensitive in key.lower() for sensitive in ['password', 'token', 'key', 'secret']):
                    sanitized[key] = "***REDACTED***"
                else:
                    sanitized[key] = AdminSecurityUtils.sanitize_for_logging(value)
            return str(sanitized)
        
        if isinstance(data, str):
            if any(sensitive in data.lower() for sensitive in ['password', 'token', 'key', 'secret']):
                return "***REDACTED***"
        
        return str(data)