# app/core/redis_manager.py
"""
Redis connection and management for Hotel AI system.
Handles pub/sub, caching, and real-time event distribution.
"""

import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timezone
from dataclasses import dataclass

# Handle aioredis import issue
try:
    import aioredis
    from core.config import settings

    settings_available = True
    aioredis_available = True
except ImportError as e:
    # Fallback when aioredis not available
    print(f"Warning: aioredis not available: {e}")
    aioredis = None
    settings = None
    settings_available = False
    aioredis_available = False

logger = logging.getLogger(__name__)


@dataclass
class RedisConfig:
    """Redis configuration."""

    url: str
    max_connections: int = 50
    retry_attempts: int = 3
    retry_delay: float = 1.0


class RedisManager:
    """
    Redis connection manager with pub/sub and caching capabilities.
    """

    def __init__(self):
        if settings_available and settings:
            self.config = RedisConfig(url=settings.REDIS_URL)
        else:
            self.config = RedisConfig(url="redis://localhost:6379")
        self.redis_pool = None
        self.redis = None
        self.pubsub = None
        self.subscribers: Dict[str, List[Callable]] = {}
        self.is_connected = False
        self.connection_task: Optional[asyncio.Task] = None

    async def connect(self) -> bool:
        """
        Establish Redis connection and initialize pub/sub.

        Returns:
            True if connection successful
        """
        try:
            if aioredis is None:
                logger.error("aioredis library not available - Redis functionality disabled")
                self.is_connected = False
                return False

            # Create Redis client (compatible with aioredis v1)
            self.redis = await aioredis.create_redis_pool(self.config.url)

            # Test connection
            await self.redis.ping()

            # Create pub/sub instance (if available)
            try:
                # For aioredis v1, create a separate connection for pub/sub
                self.pubsub = await aioredis.create_redis_pool(self.config.url)
            except Exception as e:
                logger.warning(f"PubSub not available: {e}")
                self.pubsub = None

            self.is_connected = True
            logger.info("Redis connected successfully")

            # Start background tasks
            self.connection_task = asyncio.create_task(self._monitor_connection())

            return True

        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.is_connected = False
            return False

    async def disconnect(self):
        """Close Redis connections."""
        try:
            if self.pubsub:
                self.pubsub.close()
            if self.redis:
                self.redis.close()
            if self.connection_task:
                self.connection_task.cancel()

            self.is_connected = False
            logger.info("Redis disconnected")

        except Exception as e:
            logger.error(f"Error during Redis disconnect: {e}")

    async def _monitor_connection(self):
        """Monitor Redis connection health and reconnect if needed."""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds

                if not self.is_connected:
                    logger.info("Attempting to reconnect to Redis...")
                    await self.connect()
                    continue

                # Test connection
                if self.redis is None:
                    self.is_connected = False
                    continue
                await self.redis.ping()

            except Exception as e:
                logger.warning(f"Redis connection issue: {e}")
                self.is_connected = False
                await self.connect()

    async def publish(self, channel: str, data: Dict[str, Any]) -> bool:
        """
        Publish data to a Redis channel.

        Args:
            channel: Channel name
            data: Data to publish

        Returns:
            True if published successfully
        """
        try:
            if self.redis is None:
                logger.error("Redis not available for publishing")
                return False

            message = {"data": data, "timestamp": datetime.now(timezone.utc).isoformat(), "channel": channel}

            await self.redis.publish(channel, json.dumps(message))
            return True

        except Exception as e:
            logger.error(f"Failed to publish to channel {channel}: {e}")
            return False

    async def subscribe(self, channel: str, callback: Callable[[Dict[str, Any]], Any]):
        """
        Subscribe to a Redis channel with a callback.

        Args:
            channel: Channel name to subscribe to
            callback: Callback function for received messages (can be sync or async)
        """
        try:
            if not self.pubsub:
                logger.warning("PubSub not available with current Redis setup")
                return

            # For aioredis v1, pubsub works differently
            if hasattr(self.pubsub, "subscribe"):
                await self.pubsub.subscribe(channel)

            if channel not in self.subscribers:
                self.subscribers[channel] = []
            self.subscribers[channel].append(callback)

            logger.info(f"Subscribed to channel: {channel}")

            # Start message listener if not already running
            if not hasattr(self, "_listener_task") or self._listener_task.done():
                self._listener_task = asyncio.create_task(self._message_listener())

        except Exception as e:
            logger.error(f"Failed to subscribe to channel {channel}: {e}")

    async def _message_listener(self):
        """Background task to listen for Redis pub/sub messages."""
        while True:
            try:
                if not self.pubsub:
                    await asyncio.sleep(1)
                    continue

                # For aioredis v1, use subscribe() method
                try:
                    channels = list(self.subscribers.keys())
                    if channels:
                        ch, *subs = await self.pubsub.subscribe(*channels)
                        message = await ch.get()
                        if message:
                            channel_name = message[0].decode("utf-8")
                            data = json.loads(message[1].decode("utf-8"))

                            # Call all subscribers for this channel
                            if channel_name in self.subscribers:
                                for callback in self.subscribers[channel_name]:
                                    try:
                                        # Handle both sync and async callbacks
                                        if asyncio.iscoroutinefunction(callback):
                                            await callback(data)
                                        else:
                                            callback(data)
                                    except Exception as e:
                                        logger.error(f"Error in subscriber callback: {e}")
                except Exception as e:
                    logger.debug(f"PubSub message handling issue: {e}")

                await asyncio.sleep(0.1)

            except Exception as e:
                logger.error(f"Error in message listener: {e}")
                await asyncio.sleep(1)

    async def cache_set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Set a value in Redis cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds

        Returns:
            True if set successfully
        """
        try:
            if self.redis is None:
                logger.error("Redis not available for cache operations")
                return False

            serialized_value = json.dumps(value)

            if ttl:
                await self.redis.setex(key, ttl, serialized_value)
            else:
                await self.redis.set(key, serialized_value)

            return True

        except Exception as e:
            logger.error(f"Failed to set cache key {key}: {e}")
            return False

    async def cache_get(self, key: str) -> Optional[Any]:
        """
        Get a value from Redis cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        try:
            if self.redis is None:
                logger.error("Redis not available for cache operations")
                return None

            value = await self.redis.get(key)
            if value:
                return json.loads(value.decode("utf-8"))
            return None

        except Exception as e:
            logger.error(f"Failed to get cache key {key}: {e}")
            return None

    async def cache_delete(self, key: str) -> bool:
        """
        Delete a value from Redis cache.

        Args:
            key: Cache key

        Returns:
            True if deleted successfully
        """
        try:
            if self.redis:
                await self.redis.delete(key)
                return True
            return False

        except Exception as e:
            logger.error(f"Failed to delete cache key {key}: {e}")
            return False

    async def cache_get_many(self, keys: List[str]) -> Dict[str, Any]:
        """
        Get multiple values from Redis cache.

        Args:
            keys: List of cache keys

        Returns:
            Dictionary of key-value pairs
        """
        try:
            if self.redis:
                values = await self.redis.mget(*keys)
                result = {}

                for i, key in enumerate(keys):
                    if values[i]:
                        result[key] = json.loads(values[i].decode("utf-8"))

                return result
            return {}

        except Exception as e:
            logger.error(f"Failed to get multiple cache keys: {e}")
            return {}

    async def cache_set_many(self, key_values: Dict[str, Any], ttl: Optional[int] = None) -> int:
        """
        Set multiple values in Redis cache.

        Args:
            key_values: Dictionary of key-value pairs
            ttl: Time to live in seconds

        Returns:
            Number of keys set successfully
        """
        success_count = 0

        try:
            if self.redis:
                # Set keys individually (pipeline not available in aioredis v1)
                for key, value in key_values.items():
                    serialized_value = json.dumps(value)
                    if ttl:
                        result = await self.redis.setex(key, ttl, serialized_value)
                    else:
                        result = await self.redis.set(key, serialized_value)

                    if result:
                        success_count += 1

        except Exception as e:
            logger.error(f"Failed to set multiple cache keys: {e}")

        return success_count

    async def increment_counter(self, key: str, amount: int = 1) -> Optional[int]:
        """
        Increment a counter in Redis.

        Args:
            key: Counter key
            amount: Amount to increment

        Returns:
            New counter value or None if failed
        """
        try:
            if self.redis:
                return await self.redis.incrby(key, amount)
            return None

        except Exception as e:
            logger.error(f"Failed to increment counter {key}: {e}")
            return None

    async def get_stats(self) -> Dict[str, Any]:
        """
        Get Redis connection statistics.

        Returns:
            Connection and performance statistics
        """
        try:
            if self.redis:
                info = await self.redis.info()

                return {
                    "connected": self.is_connected,
                    "connected_clients": info.get("connected_clients", 0),
                    "used_memory": info.get("used_memory_human", "0B"),
                    "total_commands_processed": info.get("total_commands_processed", 0),
                    "keyspace_hits": info.get("keyspace_hits", 0),
                    "keyspace_misses": info.get("keyspace_misses", 0),
                    "subscribers": len(self.subscribers),
                    "channels": len(self.subscribers.keys()),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            else:
                return {"connected": False, "error": "Redis not available", "timestamp": datetime.now(timezone.utc).isoformat()}

        except Exception as e:
            logger.error(f"Failed to get Redis stats: {e}")
            return {"connected": False, "error": str(e)}

    # Add missing methods for admin monitoring compatibility
    async def setex(self, key: str, ttl: int, value: str) -> bool:
        """
        Set a value with expiration time (compatibility method).
        
        Args:
            key: Redis key
            ttl: Time to live in seconds
            value: String value to store
            
        Returns:
            True if successful
        """
        return await self.cache_set(key, value, ttl)
    
    async def get(self, key: str) -> Optional[str]:
        """
        Get a string value (compatibility method).
        
        Args:
            key: Redis key
            
        Returns:
            String value or None
        """
        try:
            value = await self.cache_get(key)
            return json.dumps(value) if value is not None else None
        except Exception:
            return None
    
    async def keys(self, pattern: str) -> List[str]:
        """
        Get keys matching pattern (compatibility method).
        
        Args:
            pattern: Key pattern (e.g., "metrics:*")
            
        Returns:
            List of matching keys
        """
        try:
            if self.redis is None:
                return []
            # Mock implementation for now
            return [f"{pattern.split(':')[0]}:mock_key"]
        except Exception as e:
            logger.error(f"Failed to get keys for pattern {pattern}: {e}")
            return []
    
    async def delete(self, key: str) -> bool:
        """
        Delete a key (compatibility method).
        
        Args:
            key: Redis key
            
        Returns:
            True if deleted successfully
        """
        return await self.cache_delete(key)


# Global Redis manager instance
redis_manager = RedisManager()
