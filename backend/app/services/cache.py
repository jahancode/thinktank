"""
Cache service providing Redis-backed caching with JSON serialization.

Wraps the RedisClient with higher-level caching patterns,
graceful fallback on failures, and cache key management.
"""

import json
import logging
from typing import Any, Optional

from app.utils.redis_client import redis_client

logger = logging.getLogger(__name__)


# Cache TTL constants (seconds)
CACHE_TTL = {
    "reports:list": 300,        # 5 min
    "reports:detail": 3600,     # 1 hour
    "reports:trending": 1800,   # 30 min
    "sources:list": 86400,      # 24 hours
    "tags:list": 86400,         # 24 hours
    "users:session": 900,       # 15 min
    "admin:stats": 300,         # 5 min
    "search:results": 600,      # 10 min
}


class CacheService:
    """
    High-level cache service with graceful degradation.

    All operations catch exceptions and log warnings rather than
    propagating errors, so cache failures don't break the application.
    """

    async def get(self, key: str) -> Optional[str]:
        """Get a raw string value from cache."""
        try:
            return await redis_client.get(key)
        except Exception as e:
            logger.warning(f"Cache GET failed for key '{key}': {e}")
            return None

    async def get_json(self, key: str) -> Optional[Any]:
        """Get a JSON-deserialized value from cache."""
        try:
            value = await redis_client.get(key)
            if value is not None:
                return json.loads(value)
            return None
        except json.JSONDecodeError as e:
            logger.warning(f"Cache JSON decode failed for key '{key}': {e}")
            return None
        except Exception as e:
            logger.warning(f"Cache GET_JSON failed for key '{key}': {e}")
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Set a value in cache with optional TTL.

        Non-string values are JSON-serialized automatically.
        """
        try:
            if not isinstance(value, str):
                value = json.dumps(value, default=str)
            return await redis_client.set(key, value, ttl=ttl)
        except Exception as e:
            logger.warning(f"Cache SET failed for key '{key}': {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete a specific key from cache."""
        try:
            result = await redis_client.delete(key)
            return result > 0
        except Exception as e:
            logger.warning(f"Cache DELETE failed for key '{key}': {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a glob pattern.

        Example: delete_pattern("reports:list:*")
        """
        try:
            if not redis_client.redis:
                await redis_client.connect()
            cursor = 0
            deleted = 0
            while True:
                cursor, keys = await redis_client.redis.scan(
                    cursor=cursor, match=pattern, count=100
                )
                if keys:
                    deleted += await redis_client.redis.delete(*keys)
                if cursor == 0:
                    break
            if deleted > 0:
                logger.debug(f"Cache DELETE_PATTERN '{pattern}': removed {deleted} keys")
            return deleted
        except Exception as e:
            logger.warning(f"Cache DELETE_PATTERN failed for '{pattern}': {e}")
            return 0

    async def exists(self, key: str) -> bool:
        """Check whether a key exists in cache."""
        try:
            return await redis_client.exists(key)
        except Exception as e:
            logger.warning(f"Cache EXISTS failed for key '{key}': {e}")
            return False

    async def incr(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment a numeric key, returning the new value."""
        try:
            if not redis_client.redis:
                await redis_client.connect()
            return await redis_client.redis.incrby(key, amount)
        except Exception as e:
            logger.warning(f"Cache INCR failed for key '{key}': {e}")
            return None

    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration on an existing key."""
        try:
            return await redis_client.expire(key, ttl)
        except Exception as e:
            logger.warning(f"Cache EXPIRE failed for key '{key}': {e}")
            return False

    # ---- Convenience helpers ----

    async def get_or_set(
        self,
        key: str,
        factory,
        ttl: Optional[int] = None,
    ) -> Any:
        """
        Get cached value or compute it via factory function.

        Args:
            key: Cache key
            factory: Async callable returning the value to cache
            ttl: Time-to-live in seconds
        """
        cached = await self.get_json(key)
        if cached is not None:
            return cached

        value = await factory()
        await self.set(key, value, ttl=ttl)
        return value

    async def invalidate_reports(self, report_id: Optional[str] = None) -> None:
        """Invalidate report-related caches."""
        await self.delete_pattern("reports:list:*")
        await self.delete_pattern("reports:trending:*")
        if report_id:
            await self.delete(f"reports:detail:{report_id}")

    async def invalidate_sources(self) -> None:
        """Invalidate source-related caches."""
        await self.delete_pattern("sources:*")

    async def invalidate_tags(self) -> None:
        """Invalidate tag-related caches."""
        await self.delete_pattern("tags:*")


# Singleton instance
_cache_service: Optional[CacheService] = None


def get_cache_service() -> CacheService:
    """Get the singleton cache service instance."""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service
