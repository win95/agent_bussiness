"""
Hotel AI Vault Integration
Provides secure secret management integration with HashiCorp Vault
"""

import os
import json
import logging
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
import hvac
from hvac.exceptions import VaultError

logger = logging.getLogger(__name__)

class HotelAIVaultClient:
    """
    Vault client for Hotel AI application with caching and retry logic
    """
    
    def __init__(
        self,
        vault_url: str = "http://localhost:8200",
        token: Optional[str] = None,
        role_id: Optional[str] = None,
        secret_id: Optional[str] = None,
        mount_point: str = "pms-agent",
        cache_ttl: int = 300  # 5 minutes cache
    ):
        self.vault_url = vault_url
        self.token = token
        self.role_id = role_id
        self.secret_id = secret_id
        self.mount_point = mount_point
        self.cache_ttl = cache_ttl
        
        self.client = None
        self.cache = {}
        self.cache_timestamps = {}
        
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Vault client and authenticate"""
        try:
            self.client = hvac.Client(url=self.vault_url)
            
            # Authenticate with token if provided
            if self.token:
                self.client.token = self.token
                logger.info("Vault client initialized with token")
            
            # Authenticate with AppRole if credentials provided
            elif self.role_id and self.secret_id:
                self._authenticate_with_approle()
                logger.info("Vault client initialized with AppRole")
            
            # Try to use token from environment
            elif os.getenv('VAULT_TOKEN'):
                self.client.token = os.getenv('VAULT_TOKEN')
                logger.info("Vault client initialized with environment token")
            
            else:
                raise ValueError("No authentication method provided for Vault")
            
            # Verify authentication
            if not self.client.is_authenticated():
                raise VaultError("Vault authentication failed")
                
        except Exception as e:
            logger.error(f"Failed to initialize Vault client: {e}")
            raise
    
    def _authenticate_with_approle(self):
        """Authenticate using AppRole method"""
        try:
            auth_response = self.client.auth.approle.login(
                role_id=self.role_id,
                secret_id=self.secret_id
            )
            self.client.token = auth_response['auth']['client_token']
            logger.info("AppRole authentication successful")
        except Exception as e:
            logger.error(f"AppRole authentication failed: {e}")
            raise
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cached data is still valid"""
        if key not in self.cache:
            return False
        
        timestamp = self.cache_timestamps.get(key, 0)
        now = datetime.now(timezone.utc).timestamp()
        return (now - timestamp) < self.cache_ttl
    
    def _update_cache(self, key: str, data: Any):
        """Update cache with new data"""
        self.cache[key] = data
        self.cache_timestamps[key] = datetime.now(timezone.utc).timestamp()
    
    async def get_secret(
        self,
        path: str,
        cache_key: Optional[str] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Retrieve secret from Vault with caching
        
        Args:
            path: Secret path in Vault
            cache_key: Custom cache key
            use_cache: Whether to use cached data
        
        Returns:
            Secret data dictionary
        """
        cache_key = cache_key or f"{self.mount_point}/{path}"
        
        # Return cached data if valid
        if use_cache and self._is_cache_valid(cache_key):
            logger.debug(f"Returning cached secret for {cache_key}")
            return self.cache[cache_key]
        
        try:
            # Read secret from Vault
            full_path = f"{self.mount_point}/data/{path}"
            response = self.client.secrets.kv.v2.read_secret_version(path=path, mount_point=self.mount_point)
            
            if response is None or 'data' not in response or 'data' not in response['data']:
                raise VaultError(f"Invalid response from Vault for {full_path}")
            
            secret_data = response['data']['data']
            
            # Update cache
            self._update_cache(cache_key, secret_data)
            
            logger.info(f"Successfully retrieved secret: {cache_key}")
            return secret_data
            
        except VaultError as e:
            logger.error(f"Vault error retrieving secret {path}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error retrieving secret {path}: {e}")
            raise
    
    async def write_secret(
        self,
        path: str,
        data: Dict[str, Any],
        ttl: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Write secret to Vault
        
        Args:
            path: Secret path in Vault
            data: Secret data dictionary
            ttl: Time-to-live for secret
        
        Returns:
            Vault response
        """
        try:
            # Add TTL if provided
            if ttl:
                data['ttl'] = ttl
            
            response = self.client.secrets.kv.v2.create_or_update_secret(
                path=path,
                secret=data,
                mount_point=self.mount_point
            )
            
            # Clear cache for this path
            cache_key = f"{self.mount_point}/{path}"
            if cache_key in self.cache:
                del self.cache[cache_key]
                del self.cache_timestamps[cache_key]
            
            logger.info(f"Successfully wrote secret: {path}")
            return response
            
        except VaultError as e:
            logger.error(f"Vault error writing secret {path}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error writing secret {path}: {e}")
            raise
    
    async def delete_secret(self, path: str) -> bool:
        """
        Delete secret from Vault
        
        Args:
            path: Secret path in Vault
        
        Returns:
            True if successful
        """
        try:
            response = self.client.secrets.kv.v2.delete_metadata_and_all_versions(
                path=path,
                mount_point=self.mount_point
            )
            
            # Clear cache
            cache_key = f"{self.mount_point}/{path}"
            if cache_key in self.cache:
                del self.cache[cache_key]
                del self.cache_timestamps[cache_key]
            
            logger.info(f"Successfully deleted secret: {path}")
            return True
            
        except VaultError as e:
            logger.error(f"Vault error deleting secret {path}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error deleting secret {path}: {e}")
            return False
    
    async def list_secrets(self, path: str = "") -> List[str]:
        """
        List secrets in Vault
        
        Args:
            path: Base path to list
        
        Returns:
            List of secret paths
        """
        try:
            response = self.client.secrets.kv.v2.list_secrets(
                path=path,
                mount_point=self.mount_point
            )
            
            if response and 'data' in response and 'keys' in response['data']:
                return response['data']['keys']
            
            return []
            
        except VaultError as e:
            logger.error(f"Vault error listing secrets in {path}: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error listing secrets in {path}: {e}")
            return []
    
    async def create_dynamic_secret(
        self,
        secret_type: str,
        params: Dict[str, Any],
        ttl: str = "1h"
    ) -> Dict[str, Any]:
        """
        Create dynamic secret (for databases, etc.)
        
        Args:
            secret_type: Type of dynamic secret
            params: Parameters for secret creation
            ttl: Time-to-live for secret
        
        Returns:
            Generated secret data
        """
        try:
            # Example for database credentials
            if secret_type == "database":
                engine = self.client.secrets.database
                response = engine.generate_credentials(
                    name=params['role'],
                    mount_point='database',
                    ttl=ttl
                )
                return response['data']
            
            else:
                raise ValueError(f"Unsupported dynamic secret type: {secret_type}")
                
        except VaultError as e:
            logger.error(f"Vault error creating dynamic secret {secret_type}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error creating dynamic secret {secret_type}: {e}")
            raise
    
    async def rotate_secret(self, path: str) -> bool:
        """
        Rotate secret by generating new value
        
        Args:
            path: Secret path to rotate
        
        Returns:
            True if successful
        """
        try:
            current_secret = await self.get_secret(path, use_cache=False)
            
            # Generate new secret based on type
            if 'password' in current_secret:
                # Generate new password
                import secrets
                new_password = secrets.token_urlsafe(16)
                current_secret['password'] = new_password
            
            elif 'api_key' in current_secret:
                # Generate new API key
                import secrets
                new_key = f"sk-{secrets.token_urlsafe(32)}"
                current_secret['api_key'] = new_key
            
            else:
                logger.warning(f"Cannot auto-rotate secret at {path} - unsupported format")
                return False
            
            # Write new secret
            await self.write_secret(path, current_secret)
            
            logger.info(f"Successfully rotated secret: {path}")
            return True
            
        except Exception as e:
            logger.error(f"Error rotating secret {path}: {e}")
            return False
    
    async def revoke_secret(self, lease_id: str) -> bool:
        """
        Revoke a secret lease
        
        Args:
            lease_id: Lease ID to revoke
        
        Returns:
            True if successful
        """
        try:
            self.client.sys.revoke_lease(lease_id)
            logger.info(f"Successfully revoked lease: {lease_id}")
            return True
        except Exception as e:
            logger.error(f"Error revoking lease {lease_id}: {e}")
            return False
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get Vault health status"""
        try:
            health = self.client.sys.read_health_status()
            return {
                "initialized": health['initialized'],
                "sealed": health['sealed'],
                "standby": health['standby'],
                "performance_standby": health['performance_standby'],
                "replication_performance_mode": health['replication_performance_mode'],
                "replication_dr_mode": health['replication_dr_mode'],
                "server_time_utc": health['server_time_utc'],
                "version": health['version'],
                "cluster_name": health.get('cluster_name', 'unknown'),
                "cluster_id": health.get('cluster_id', 'unknown')
            }
        except Exception as e:
            logger.error(f"Error getting Vault health status: {e}")
            return {"error": str(e)}
    
    async def audit_secret_access(
        self,
        path: str,
        action: str,
        user_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Log secret access for audit purposes
        
        Args:
            path: Secret path accessed
            action: Action performed (read/write/delete)
            user_id: User who performed the action
            metadata: Additional metadata
        """
        audit_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "vault_path": f"{self.mount_point}/{path}",
            "action": action,
            "user_id": user_id,
            "metadata": metadata or {},
            "source": "pms-agent-vault-client"
        }
        
        # Log to audit file
        audit_log_path = "logs/vault-access.log"
        os.makedirs(os.path.dirname(audit_log_path), exist_ok=True)
        
        try:
            with open(audit_log_path, 'a') as f:
                f.write(json.dumps(audit_entry) + '\n')
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")

# Global vault client instance
_vault_client = None

def get_vault_client() -> HotelAIVaultClient:
    """Get or create global Vault client instance"""
    global _vault_client
    
    if _vault_client is None:
        vault_url = os.getenv("VAULT_URL", "http://localhost:8200")
        vault_token = os.getenv("VAULT_TOKEN")
        role_id = os.getenv("VAULT_ROLE_ID")
        secret_id = os.getenv("VAULT_SECRET_ID")
        
        _vault_client = HotelAIVaultClient(
            vault_url=vault_url,
            token=vault_token,
            role_id=role_id,
            secret_id=secret_id
        )
    
    return _vault_client

# Convenience functions for common operations
async def get_database_credentials() -> Dict[str, Any]:
    """Get database credentials from Vault"""
    vault_client = get_vault_client()
    return await vault_client.get_secret("database/neoprod")

async def get_api_keys() -> Dict[str, Any]:
    """Get API keys from Vault"""
    vault_client = get_vault_client()
    return await vault_client.get_secret("api/openai")

async def get_encryption_key() -> Dict[str, Any]:
    """Get encryption key from Vault"""
    vault_client = get_vault_client()
    return await vault_client.get_secret("encryption/app")