"""
Redis client utility for caching and token management.
Gracefully degrades when Redis is unavailable.
"""

import asyncio
import logging
import time
from typing import Optional, Any
import json

from app.config import settings

logger = logging.getLogger(__name__)


class RedisClient:
    """Async Redis client wrapper with graceful degradation."""

    def __init__(self):
        self.redis = None
        self._available: Optional[bool] = None
        self._retry_at = 0.0

    async def connect(self):
        """Connect to Redis."""
        if self._available is False and time.monotonic() < self._retry_at:
            return
        try:
            import redis.asyncio as aioredis
            self.redis = aioredis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=1,
                socket_timeout=1,
            )
            await self.redis.ping()
            self._available = True
            logger.info("Redis connected successfully")
        except Exception as e:
            logger.warning(f"Redis unavailable: {e}")
            if self.redis:
                try:
                    await self.redis.close()
                except Exception:
                    pass
            self.redis = None
            self._available = False
            self._retry_at = time.monotonic() + 5

    async def close(self):
        """Close Redis connection."""
        if self.redis:
            await self.redis.close()

    async def get(self, key: str) -> Optional[str]:
        """Get value from Redis."""
        if not self._available:
            return None
        try:
            return await self.redis.get(key)
        except Exception:
            self._available = False
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set value in Redis."""
        if not self._available:
            return False
        try:
            if not isinstance(value, str):
                value = json.dumps(value)
            if ttl:
                return await self.redis.setex(key, ttl, value)
            else:
                return await self.redis.set(key, value)
        except Exception:
            self._available = False
            return False

    async def delete(self, key: str) -> int:
        """Delete key from Redis."""
        if not self._available:
            return 0
        try:
            return await self.redis.delete(key)
        except Exception:
            self._available = False
            return 0

    async def exists(self, key: str) -> bool:
        """Check if key exists in Redis."""
        if not self._available:
            return False
        try:
            return await self.redis.exists(key) > 0
        except Exception:
            self._available = False
            return False

    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration time for key."""
        if not self._available:
            return False
        try:
            return await self.redis.expire(key, ttl)
        except Exception:
            self._available = False
            return False

    async def get_json(self, key: str) -> Optional[dict]:
        """Get JSON value from Redis."""
        value = await self.get(key)
        if value:
            return json.loads(value)
        return None

    async def set_json(
        self,
        key: str,
        value: dict,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set JSON value in Redis."""
        return await self.set(key, json.dumps(value), ttl)


# Global Redis client instance
redis_client = RedisClient()

async def get_redis() -> RedisClient:
    """Get Redis client instance."""
    if not redis_client._available:
        await redis_client.connect()
    return redis_client
