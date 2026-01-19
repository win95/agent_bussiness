# app/core/redis_manager_simple.py
"""
Simple Redis manager fallback for when aioredis has dependency issues.
Provides basic Redis functionality without complex dependencies.
"""

import logging
from typing import Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


class SimpleRedisManager:
    """
    Simple Redis manager for basic operations.
    Used as fallback when aioredis has compatibility issues.
    """
    
    def __init__(self):
        self.connected = False
        logger.warning("Using Simple Redis Manager - limited functionality")
    
    async def connect(self):
        """Mock connection - would connect to Redis in real implementation"""
        self.connected = True
        logger.info("Simple Redis Manager connected (mock)")
    
    async def disconnect(self):
        """Mock disconnection"""
        self.connected = False
        logger.info("Simple Redis Manager disconnected (mock)")
    
    async def publish(self, channel: str, message: Dict[str, Any]):
        """Mock publish - would publish to Redis channel in real implementation"""
        if self.connected:
            logger.debug(f"Mock publishing to {channel}: {message}")
    
    async def subscribe(self, channel: str, callback):
        """Mock subscribe - would subscribe to Redis channel in real implementation"""
        if self.connected:
            logger.debug(f"Mock subscribing to {channel}")
    
    async def get(self, key: str) -> Optional[str]:
        """Mock get - would get value from Redis in real implementation"""
        if self.connected:
            logger.debug(f"Mock getting key: {key}")
            return None
        return None
    
    async def set(self, key: str, value: str, expire: int = None):
        """Mock set - would set value in Redis in real implementation"""
        if self.connected:
            logger.debug(f"Mock setting key {key}: {value}")


# Global instance
simple_redis_manager = SimpleRedisManager()