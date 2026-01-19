# app/core/api_key_manager.py
"""
Simple API key management system for real-time agent status updates.
Handles key validation, role checking, and permission management.
"""

import json
import hashlib
import secrets
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class APIKeyInfo:
    """API key information and permissions."""
    api_key: str
    agent_id: Optional[str]
    role: str  # 'agent', 'manager', 'external'
    groups: List[str]
    permissions: List[str]
    created_at: datetime
    expires_at: Optional[datetime]
    is_active: bool
    metadata: Dict[str, Any]


class APIKeyManager:
    """
    Simple API key management system.
    Stores keys in memory with basic validation and permissions.
    """
    
    def __init__(self):
        # In-memory storage for API keys
        self.api_keys: Dict[str, APIKeyInfo] = {}
        
        # System-wide API key prefix
        self.key_prefix = "hk_"  # Hotel AI
        
        # Initialize with some default keys for development
        if settings.DEBUG:
            self._create_dev_keys()
    
    def _create_dev_keys(self):
        """Create development API keys for testing."""
        # Agent key for AGENT_001 (housekeeping)
        self.create_api_key(
            agent_id="AGENT_001",
            role="agent",
            groups=["housekeeping"],
            permissions=["view_own_status", "update_own_status"]
        )
        
        # Agent key for AGENT_002 (front_desk)
        self.create_api_key(
            agent_id="AGENT_002", 
            role="agent",
            groups=["front_desk"],
            permissions=["view_own_status", "update_own_status"]
        )
        
        # Manager key for housekeeping manager
        self.create_api_key(
            agent_id="manager_hk",
            role="manager",
            groups=["housekeeping"],
            permissions=["view_group_status", "assign_tasks"]
        )
        
        # External system key
        self.create_api_key(
            agent_id="external_dashboard",
            role="external",
            groups=["housekeeping", "front_desk"],
            permissions=["view_all_status", "view_metrics"]
        )
    
    def generate_api_key(self, agent_id: str, role: str) -> str:
        """
        Generate a new API key.
        
        Args:
            agent_id: Agent or system identifier
            role: Role of the key holder
            
        Returns:
            Generated API key
        """
        # Create a secure random token
        random_bytes = secrets.token_bytes(16)
        random_string = secrets.token_urlsafe(16)
        
        # Create a hash-based key for consistency
        timestamp = datetime.utcnow().strftime("%Y%m%d")
        unique_string = f"{agent_id}_{role}_{timestamp}_{random_string}"
        hash_value = hashlib.sha256(unique_string.encode()).hexdigest()[:8]
        
        return f"{self.key_prefix}{role[:1]}_{agent_id}_{hash_value}"
    
    def create_api_key(
        self,
        agent_id: str,
        role: str,
        groups: List[str],
        permissions: List[str],
        expires_in_days: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new API key.
        
        Args:
            agent_id: Agent or system identifier
            role: Role ('agent', 'manager', 'external')
            groups: Group memberships
            permissions: Permission list
            expires_in_days: Optional expiration in days
            metadata: Additional metadata
            
        Returns:
            Created API key
        """
        api_key = self.generate_api_key(agent_id, role)
        
        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
        
        key_info = APIKeyInfo(
            api_key=api_key,
            agent_id=agent_id,
            role=role,
            groups=groups,
            permissions=permissions,
            created_at=datetime.utcnow(),
            expires_at=expires_at,
            is_active=True,
            metadata=metadata or {}
        )
        
        self.api_keys[api_key] = key_info
        
        logger.info(f"Created API key for {agent_id} (role: {role})")
        return api_key
    
    def validate_api_key(self, api_key: str) -> Optional[APIKeyInfo]:
        """
        Validate an API key and return its information.
        
        Args:
            api_key: API key to validate
            
        Returns:
            API key information if valid, None otherwise
        """
        key_info = self.api_keys.get(api_key)
        
        if not key_info:
            logger.warning(f"Invalid API key: {api_key[:10]}...")
            return None
        
        # Check if key is active
        if not key_info.is_active:
            logger.warning(f"API key is inactive: {api_key[:10]}...")
            return None
        
        # Check expiration
        if key_info.expires_at and datetime.utcnow() > key_info.expires_at:
            logger.warning(f"API key has expired: {api_key[:10]}...")
            return None
        
        return key_info
    
    def check_permission(self, key_info: APIKeyInfo, permission: str) -> bool:
        """
        Check if an API key has a specific permission.
        
        Args:
            key_info: API key information
            permission: Permission to check
            
        Returns:
            True if permission is granted
        """
        return permission in key_info.permissions
    
    def check_group_access(self, key_info: APIKeyInfo, group_name: str) -> bool:
        """
        Check if an API key has access to a specific group.
        
        Args:
            key_info: API key information
            group_name: Group name to check
            
        Returns:
            True if group access is granted
        """
        return group_name in key_info.groups
    
    def check_agent_access(self, key_info: APIKeyInfo, agent_id: str) -> bool:
        """
        Check if an API key can access a specific agent's information.
        
        Args:
            key_info: API key information
            agent_id: Agent ID to check
            
        Returns:
            True if agent access is granted
        """
        # Agents can only access their own data
        if key_info.role == "agent":
            return key_info.agent_id == agent_id
        
        # Managers and external systems can access based on group membership
        if key_info.role in ["manager", "external"]:
            # For now, allow access to all agents
            # In production, implement proper group-based filtering
            return True
        
        return False
    
    def revoke_api_key(self, api_key: str) -> bool:
        """
        Revoke an API key.
        
        Args:
            api_key: API key to revoke
            
        Returns:
            True if revoked successfully
        """
        key_info = self.api_keys.get(api_key)
        if key_info:
            key_info.is_active = False
            logger.info(f"Revoked API key: {api_key[:10]}...")
            return True
        
        return False
    
    def get_api_keys_by_role(self, role: str) -> List[APIKeyInfo]:
        """
        Get all API keys for a specific role.
        
        Args:
            role: Role to filter by
            
        Returns:
            List of API key information
        """
        return [key for key in self.api_keys.values() if key.role == role and key.is_active]
    
    def get_api_keys_by_group(self, group_name: str) -> List[APIKeyInfo]:
        """
        Get all API keys that have access to a specific group.
        
        Args:
            group_name: Group name to filter by
            
        Returns:
            List of API key information
        """
        return [
            key for key in self.api_keys.values() 
            if group_name in key.groups and key.is_active
        ]
    
    def list_active_keys(self) -> List[Dict[str, Any]]:
        """
        List all active API keys (excluding the actual key values).
        
        Returns:
            List of API key information (without sensitive data)
        """
        active_keys = []
        for key_info in self.api_keys.values():
            if key_info.is_active:
                key_dict = asdict(key_info)
                # Remove the actual API key from the output
                key_dict['api_key'] = f"{key_info.api_key[:10]}..."
                active_keys.append(key_dict)
        
        return active_keys
    
    def cleanup_expired_keys(self) -> int:
        """
        Clean up expired API keys.
        
        Returns:
            Number of keys cleaned up
        """
        current_time = datetime.utcnow()
        expired_count = 0
        
        for api_key, key_info in list(self.api_keys.items()):
            if key_info.expires_at and current_time > key_info.expires_at:
                key_info.is_active = False
                expired_count += 1
        
        if expired_count > 0:
            logger.info(f"Cleaned up {expired_count} expired API keys")
        
        return expired_count


# Global API key manager instance
api_key_manager = APIKeyManager()