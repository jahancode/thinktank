"""
Rate limiting middleware using Redis sliding window.

Tier-based limits: free=60/min, pro=200/min, enterprise=1000/min, anon=30/min.
"""

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from app.config import settings

logger = logging.getLogger(__name__)

# Rate limits per minute by tier
TIER_LIMITS = {
    "free": 60,
    "pro": 200,
    "enterprise": 1000,
    "anonymous": 30,
}

# Paths exempt from rate limiting
EXEMPT_PATHS = {
    "/health",
    "/ready",
    "/api/v1/subscription/webhook",
    "/api/v1/auth/logout",
    "/",
    "/api/docs",
    "/api/redoc",
    "/api/openapi.json",
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Redis-backed sliding window rate limiter.

    Extracts user tier from JWT payload or falls back to IP-based limiting.
    Returns 429 with Retry-After header when limit exceeded.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip rate limiting for CORS preflight requests
        if request.method == "OPTIONS":
            return await call_next(request)

        # Skip rate limiting for exempt paths
        path = request.url.path
        if path in EXEMPT_PATHS:
            return await call_next(request)

        # Determine identity and tier
        identity, tier = self._extract_identity(request)
        limit = TIER_LIMITS.get(tier, TIER_LIMITS["anonymous"])

        # Try Redis rate check
        if path.startswith("/api/v1/auth/"):
            limit = min(limit, 10)
        identity = (
            f"{identity}:{path.split('/')[3] if path.startswith('/api/v1/') else path}"
        )
        try:
            allowed, remaining, retry_after = await self._check_rate(identity, limit)
        except RuntimeError:
            return JSONResponse(
                status_code=503,
                content={"detail": "Request protection temporarily unavailable"},
                headers={"Retry-After": "5"},
            )

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please slow down.",
                    "retry_after": retry_after,
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + retry_after),
                },
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)

        return response

    def _extract_identity(self, request: Request) -> tuple[str, str]:
        """
        Extract user identity and tier from request.

        Returns (identity_key, tier).
        """
        # Try to extract from JWT
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                from app.services.auth import verify_access_token

                token = auth_header[7:]
                payload = verify_access_token(token)
                if payload:
                    user_id = payload.get("sub", "")
                    tier = payload.get("tier", "free")
                    return f"user:{user_id}", tier
            except Exception:
                pass

        # Fallback to IP
        client_ip = request.client.host if request.client else "unknown"
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded and client_ip in settings.trusted_proxy_ips:
            client_ip = forwarded.split(",")[0].strip()

        return f"ip:{client_ip}", "anonymous"

    async def _check_rate(self, identity: str, limit: int) -> tuple[bool, int, int]:
        """
        Check rate limit using Redis sliding window.

        Returns (allowed, remaining, retry_after_seconds).
        """
        try:
            from app.utils.redis_client import redis_client

            if not redis_client._available:
                await redis_client.connect()
            if not redis_client._available:
                raise RuntimeError("Rate limit store unavailable")

            now = int(time.time())
            window_start = now - 60  # 1-minute window
            key = f"ratelimit:{identity}"

            pipe = redis_client.redis.pipeline()
            # Remove entries outside the window
            pipe.zremrangebyscore(key, 0, window_start)
            # Count current entries
            pipe.zcard(key)
            # Add current request
            pipe.zadd(key, {f"{now}:{uuid.uuid4()}": now})
            # Set expiry
            pipe.expire(key, 70)  # 60s window + 10s buffer
            results = await pipe.execute()

            current_count = results[1]

            if current_count >= limit:
                return False, 0, 60
            else:
                remaining = max(0, limit - current_count - 1)
                return True, remaining, 0

        except Exception as e:
            # If Redis is down, allow the request (fail open)
            logger.warning("Rate limit store unavailable")
            raise RuntimeError("Rate limit store unavailable") from e
