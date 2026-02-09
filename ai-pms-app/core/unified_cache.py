# core/unified_cache.py
"""
Unified Cache Manager - Placeholder for gradual migration.
Consolidates multiple caching patterns into single interface.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from ..shared.base_manager import BaseManager

logger = logging.getLogger(__name__)


class UnifiedCacheManager(BaseManager):
    """
    Unified cache manager with automatic backend selection.
    Provides intelligent routing between Redis and memory-based caching.
    """
    
    def __init__(self):
        super().__init__()
        self.redis_available = False
        self.memory_cache = {}
        self._redis_client = None
        
    async def initialize(self) -> bool:
        """Initialize with Redis + memory fallback"""
        # Try Redis first
        try:
            import aioredis
            from ..config import settings
            self._redis_client = await aioredis.from_url(settings.REDIS_URL)
            self.redis_available = True
            self.logger.info("Cache initialized with Redis backend")
            self._initialized = True
            self._available = True
            return True
        except ImportError:
            self.logger.warning("Redis not available, using memory cache only")
            self.redis_available = False
            self._initialized = True
            self._available = True  # Memory cache is always available
            return True
    
    async def health_check(self) -> Dict[str, Any]:
        """Check cache health and backend availability"""
        return {
            "redis_available": self.redis_available,
            "memory_cache_size": len(self.memory_cache),
            "initialized": self._initialized,
            "available": self._available,
            "active_backend": "redis" if self.redis_available else "memory"
        }
    
    async def shutdown(self) -> None:
        """Gracefully shutdown cache connections"""
        try:
            if self._redis_client:
                await self._redis_client.close()
        except Exception as e:
            self.logger.error(f"Error shutting down Redis: {e}")
        
        self._initialized = False
        self._available = False
        self.logger.info("Cache manager shutdown")
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value with automatic backend selection"""
        if self.redis_available and self._redis_client:
            try:
                value = await self._redis_client.get(key)
                if value:
                    return value.decode()
                return None
            except Exception as e:
                self.logger.warning(f"Redis get failed, using memory: {e}")
        
        return self.memory_cache.get(key)
    
    async def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Set value with automatic backend selection"""
        # Try Redis first
        if self.redis_available and self._redis_client:
            try:
                if isinstance(value, str):
                    await self._redis_client.setex(key, ttl, value)
                else:
                    import json
                    await self._redis_client.setex(key, ttl, json.dumps(value))
                self.memory_cache[key] = {
                    "value": value,
                    "expires_at": datetime.utcnow().timestamp() + ttl,
                    "timestamp": datetime.utcnow().isoformat()
                }
                self.logger.info(f"Cached key {key} in Redis")
                return
            except Exception as e:
                self.logger.warning(f"Redis set failed, using memory: {e}")
        
        # Fallback to memory cache
        self.memory_cache[key] = {
            "value": value,
            "expires_at": datetime.utcnow().timestamp() + ttl,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.logger.info(f"Cached key {key} in memory")
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            if self.redis_available and self._redis_client:
                await self._redis_client.delete(key)
                self.memory_cache.pop(key, None)
                self.logger.info(f"Deleted key {key} from Redis and memory")
                return True
        except Exception as e:
            self.logger.warning(f"Redis delete failed, memory only: {e}")
        
        self.memory_cache.pop(key, None)
        self.logger.info(f"Deleted key {key} from memory")
        return True
    
    async def clear_all(self) -> bool:
        """Clear all cache data"""
        try:
            if self.redis_available and self._redis_client:
                # Clear Redis cache
                keys = await self._redis_client.keys("*")
                if keys:
                    await self._redis_client.delete(*keys)
                self.logger.info(f"Cleared {len(keys)} keys from Redis")
        except Exception as e:
            self.logger.warning(f"Redis clear failed: {e}")
        
        # Clear memory cache
        self.memory_cache.clear()
        self.logger.info("Cleared memory cache")
        return True


# Global instance
unified_cache_manager = UnifiedCacheManager()