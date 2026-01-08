"""
Rate limiting middleware.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware for rate limiting API requests.

    For now, this is a pass-through middleware.
    Full implementation would track requests per user/IP using Redis.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # TODO: Implement rate limiting logic
        # - Extract user ID from JWT or use IP address
        # - Check request count in Redis
        # - Return 429 if limit exceeded
        # - Increment counter if allowed

        response = await call_next(request)
        return response
