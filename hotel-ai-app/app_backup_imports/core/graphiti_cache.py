# hotel-ai-app/app/core/graphiti_cache.py
"""
Multi-level caching for Graphiti knowledge graph queries.
Provides memory and Redis caching for improved performance.
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class GraphitiCache:
    """Multi-level caching for knowledge graph queries"""
    
    def __init__(self):
        self.memory_cache: Dict[str, Any] = {}
        self.redis_cache: Optional[Any] = None
        self.cache_ttl = 3600  # 1 hour default
        self.max_memory_size = 1000  # Max items in memory cache
        
        # Try to initialize Redis if available
        self._init_redis()
    
    def _init_redis(self):
        """Initialize Redis cache if available"""
        try:
            import redis.asyncio as redis
            from app.core.config import settings
            
            self.redis_cache = redis.from_url(settings.REDIS_URL)
            logger.info("Redis cache initialized for Graphiti")
        except ImportError:
            logger.warning("Redis not available - using memory cache only")
        except Exception as e:
            logger.error(f"Redis initialization failed: {e}")
    
    async def get(self, cache_key: str) -> Optional[Any]:
        """Get cached result from memory or Redis"""
        # Check memory cache first
        if cache_key in self.memory_cache:
            cache_entry = self.memory_cache[cache_key]
            if not self._is_expired(cache_entry):
                logger.debug(f"Cache hit (memory): {cache_key}")
                return cache_entry["data"]
            else:
                # Remove expired entry
                del self.memory_cache[cache_key]
        
        # Check Redis cache
        if self.redis_cache:
            try:
                cached_data = await self.redis_cache.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit (Redis): {cache_key}")
                    return json.loads(cached_data)
            except Exception as e:
                logger.error(f"Redis cache get failed: {e}")
        
        return None
    
    async def set(self, cache_key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """Set cached result with TTL"""
        try:
            cache_ttl = ttl or self.cache_ttl
            cache_entry = {
                "data": data,
                "cached_at": datetime.utcnow(),
                "ttl": cache_ttl
            }
            
            # Store in memory cache
            if len(self.memory_cache) >= self.max_memory_size:
                # Remove oldest entry
                oldest_key = min(self.memory_cache.keys(), 
                               key=lambda k: self.memory_cache[k]["cached_at"])
                del self.memory_cache[oldest_key]
            
            self.memory_cache[cache_key] = cache_entry
            
            # Store in Redis if available
            if self.redis_cache:
                try:
                    await self.redis_cache.setex(
                        cache_key, 
                        cache_ttl, 
                        json.dumps(data, default=str)
                    )
                    logger.debug(f"Cache set (Redis): {cache_key}")
                except Exception as e:
                    logger.error(f"Redis cache set failed: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Cache set failed: {e}")
            return False
    
    async def invalidate(self, cache_key: str) -> bool:
        """Invalidate cache entry"""
        try:
            # Remove from memory cache
            if cache_key in self.memory_cache:
                del self.memory_cache[cache_key]
            
            # Remove from Redis cache
            if self.redis_cache:
                await self.redis_cache.delete(cache_key)
            
            logger.debug(f"Cache invalidated: {cache_key}")
            return True
            
        except Exception as e:
            logger.error(f"Cache invalidation failed: {e}")
            return False
    
    async def clear_all(self) -> bool:
        """Clear all cache entries"""
        try:
            # Clear memory cache
            self.memory_cache.clear()
            
            # Clear Redis cache
            if self.redis_cache:
                await self.redis_cache.flushdb()
            
            logger.info("All cache entries cleared")
            return True
            
        except Exception as e:
            logger.error(f"Cache clear failed: {e}")
            return False
    
    def _is_expired(self, cache_entry: Dict[str, Any]) -> bool:
        """Check if cache entry is expired"""
        if not cache_entry or "cached_at" not in cache_entry:
            return True
        
        age = datetime.utcnow() - cache_entry["cached_at"]
        return age.total_seconds() > cache_entry.get("ttl", self.cache_ttl)
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "memory_cache_size": len(self.memory_cache),
            "max_memory_size": self.max_memory_size,
            "redis_available": self.redis_cache is not None,
            "cache_ttl": self.cache_ttl
        }


# Global cache instance
graphiti_cache = GraphitiCache()