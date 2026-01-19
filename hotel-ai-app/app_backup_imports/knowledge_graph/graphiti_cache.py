"""
Graphiti Cache Manager
Redis and in-memory caching for Graphiti knowledge graph operations
"""
import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
import logging

logger = logging.getLogger(__name__)


class GraphitiCacheManager:
    """
    Multi-level caching system for Graphiti operations
    Uses in-memory cache for fast access and Redis for persistence
    """
    
    def __init__(self, config):
        self.config = config
        self.memory_cache = {}  # Simple in-memory cache
        self.cache_stats = {
            "hits": 0,
            "misses": 0,
            "memory_hits": 0,
            "redis_hits": 0,
            "sets": 0
        }
        self._redis_client = None
        self._redis_available = False
    
    async def initialize(self):
        """Initialize Redis connection if available"""
        try:
            import redis
            from redis.asyncio import Redis as AsyncRedis
            
            # Parse Redis URL
            redis_url = self.config.redis_url
            if redis_url.startswith("redis://"):
                self._redis_client = AsyncRedis.from_url(redis_url, decode_responses=True)
                await self._redis_client.ping()
                self._redis_available = True
                logger.info("Redis cache initialized successfully")
            else:
                logger.warning("Invalid Redis URL format, using memory cache only")
        except Exception as e:
            logger.warning(f"Redis not available, using memory cache only: {e}")
            self._redis_available = False
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        ttl: int = 3600,
        use_redis: bool = True
    ):
        """Set a value in cache with optional TTL"""
        try:
            # Set in memory cache
            cache_item = {
                "value": value,
                "expires_at": time.time() + ttl if ttl > 0 else None
            }
            self.memory_cache[key] = cache_item
            self.cache_stats["sets"] += 1
            
            # Set in Redis if available and requested
            if use_redis and self._redis_available:
                redis_data = {
                    "value": value,
                    "expires_at": time.time() + ttl if ttl > 0 else None
                }
                await self._redis_client.setex(
                    f"graphiti:{key}", 
                    ttl, 
                    json.dumps(redis_data, default=str)
                )
            
            logger.debug(f"Cached key: {key}")
            
        except Exception as e:
            logger.error(f"Failed to cache key {key}: {e}")
    
    async def get(
        self, 
        key: str, 
        use_redis: bool = True
    ) -> Optional[Any]:
        """Get a value from cache, trying memory first then Redis"""
        try:
            # Try memory cache first
            if key in self.memory_cache:
                cache_item = self.memory_cache[key]
                
                # Check expiration
                if cache_item.get("expires_at") and cache_item["expires_at"] < time.time():
                    del self.memory_cache[key]
                else:
                    self.cache_stats["hits"] += 1
                    self.cache_stats["memory_hits"] += 1
                    logger.debug(f"Memory cache hit: {key}")
                    return cache_item["value"]
            
            # Try Redis cache
            if use_redis and self._redis_available:
                redis_data = await self._redis_client.get(f"graphiti:{key}")
                if redis_data:
                    try:
                        data = json.loads(redis_data)
                        cache_item = json.loads(redis_data)
                        
                        # Check expiration
                        if cache_item.get("expires_at") and cache_item["expires_at"] < time.time():
                            await self._redis_client.delete(f"graphiti:{key}")
                        else:
                            # Update memory cache
                            self.memory_cache[key] = cache_item
                            self.cache_stats["hits"] += 1
                            self.cache_stats["redis_hits"] += 1
                            logger.debug(f"Redis cache hit: {key}")
                            return cache_item["value"]
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON in Redis cache for key: {key}")
                        await self._redis_client.delete(f"graphiti:{key}")
            
            # Cache miss
            self.cache_stats["misses"] += 1
            logger.debug(f"Cache miss: {key}")
            return None
            
        except Exception as e:
            logger.error(f"Failed to get cache key {key}: {e}")
            self.cache_stats["misses"] += 1
            return None
    
    async def delete(self, key: str, use_redis: bool = True):
        """Delete a key from cache"""
        try:
            # Delete from memory cache
            if key in self.memory_cache:
                del self.memory_cache[key]
            
            # Delete from Redis
            if use_redis and self._redis_available:
                await self._redis_client.delete(f"graphiti:{key}")
            
            logger.debug(f"Deleted cache key: {key}")
            
        except Exception as e:
            logger.error(f"Failed to delete cache key {key}: {e}")
    
    async def clear_memory_cache(self):
        """Clear all memory cache"""
        self.memory_cache.clear()
        logger.info("Memory cache cleared")
    
    async def clear_all_cache(self):
        """Clear all cache (memory and Redis)"""
        try:
            # Clear memory cache
            self.memory_cache.clear()
            
            # Clear Redis cache
            if self._redis_available:
                # Delete all keys with graphiti: prefix
                keys = await self._redis_client.keys("graphiti:*")
                if keys:
                    await self._redis_client.delete(*keys)
            
            logger.info("All cache cleared")
            
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
    
    async def track_hit(self, cache_type: str = "memory"):
        """Track a cache hit for statistics"""
        self.cache_stats["hits"] += 1
        if cache_type == "memory":
            self.cache_stats["memory_hits"] += 1
        elif cache_type == "redis":
            self.cache_stats["redis_hits"] += 1
    
    async def track_miss(self):
        """Track a cache miss for statistics"""
        self.cache_stats["misses"] += 1
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.cache_stats["hits"] + self.cache_stats["misses"]
        hit_rate = (self.cache_stats["hits"] / total_requests * 100) if total_requests > 0 else 0
        
        stats = self.cache_stats.copy()
        stats.update({
            "hit_rate_percent": round(hit_rate, 2),
            "memory_cache_size": len(self.memory_cache),
            "redis_available": self._redis_available,
            "last_updated": datetime.utcnow().isoformat()
        })
        
        return stats
    
    async def get_memory_cache_info(self) -> Dict[str, Any]:
        """Get information about memory cache"""
        cache_info = {
            "size": len(self.memory_cache),
            "keys": list(self.memory_cache.keys())
        }
        
        # Calculate memory usage (rough estimate)
        total_size = 0
        for key, item in self.memory_cache.items():
            # Rough size calculation
            total_size += len(key) + len(str(item.get("value", "")))
        
        cache_info["estimated_memory_usage_bytes"] = total_size
        cache_info["estimated_memory_usage_mb"] = round(total_size / (1024 * 1024), 2)
        
        return cache_info
    
    async def get_redis_info(self) -> Optional[Dict[str, Any]]:
        """Get Redis information if available"""
        if not self._redis_available:
            return None
        
        try:
            info = await self._redis_client.info()
            keyspace = await self._redis_client.keys("graphiti:*")
            
            redis_info = {
                "connected": True,
                "total_keys": len(keyspace),
                "graphiti_keys": len(keyspace),
                "redis_version": info.get("redis_version"),
                "used_memory": info.get("used_memory_human"),
                "uptime_seconds": info.get("uptime_in_seconds")
            }
            
            return redis_info
            
        except Exception as e:
            logger.error(f"Failed to get Redis info: {e}")
            return {"connected": False, "error": str(e)}
    
    async def cleanup_expired(self):
        """Clean up expired items from memory cache"""
        current_time = time.time()
        expired_keys = []
        
        for key, item in self.memory_cache.items():
            if item.get("expires_at") and item["expires_at"] < current_time:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.memory_cache[key]
        
        if expired_keys:
            logger.debug(f"Cleaned up {len(expired_keys)} expired cache items")
    
    async def cache_search_results(
        self,
        query: str,
        search_type: str,
        results: List[Dict[str, Any]],
        ttl: int = 1800  # 30 minutes
    ):
        """Cache search results with a composite key"""
        cache_key = f"search:{search_type}:{hash(query)}"
        await self.set(cache_key, results, ttl=ttl)
    
    async def get_cached_search_results(
        self,
        query: str,
        search_type: str
    ) -> Optional[List[Dict[str, Any]]]:
        """Get cached search results"""
        cache_key = f"search:{search_type}:{hash(query)}"
        return await self.get(cache_key)
    
    async def cache_entity_data(
        self,
        entity_id: str,
        entity_data: Dict[str, Any],
        ttl: int = 3600  # 1 hour
    ):
        """Cache entity data"""
        cache_key = f"entity:{entity_id}"
        await self.set(cache_key, entity_data, ttl=ttl)
    
    async def get_cached_entity_data(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get cached entity data"""
        cache_key = f"entity:{entity_id}"
        return await self.get(cache_key)
    
    async def invalidate_entity_cache(self, entity_id: str):
        """Invalidate cache for a specific entity"""
        cache_key = f"entity:{entity_id}"
        await self.delete(cache_key)
    
    async def close(self):
        """Close cache connections"""
        if self._redis_client:
            await self._redis_client.close()
        logger.info("Cache manager closed")