"""
Redis client utility for caching and token management.
"""

import redis.asyncio as redis
from typing import Optional, Any
import json
from datetime import timedelta

from app.config import settings


class RedisClient:
    """Async Redis client wrapper."""

    def __init__(self):
        self.redis: Optional[redis.Redis] = None

    async def connect(self):
        """Connect to Redis."""
        if not self.redis:
            self.redis = await redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )

    async def close(self):
        """Close Redis connection."""
        if self.redis:
            await self.redis.close()

    async def get(self, key: str) -> Optional[str]:
        """Get value from Redis."""
        if not self.redis:
            await self.connect()
        return await self.redis.get(key)

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Set value in Redis.

        Args:
            key: Redis key
            value: Value to store (will be JSON serialized if not a string)
            ttl: Time to live in seconds

        Returns:
            True if successful
        """
        if not self.redis:
            await self.connect()

        # Serialize value if not a string
        if not isinstance(value, str):
            value = json.dumps(value)

        if ttl:
            return await self.redis.setex(key, ttl, value)
        else:
            return await self.redis.set(key, value)

    async def delete(self, key: str) -> int:
        """Delete key from Redis."""
        if not self.redis:
            await self.connect()
        return await self.redis.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if key exists in Redis."""
        if not self.redis:
            await self.connect()
        return await self.redis.exists(key) > 0

    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration time for key."""
        if not self.redis:
            await self.connect()
        return await self.redis.expire(key, ttl)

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
    if not redis_client.redis:
        await redis_client.connect()
    return redis_client
