"""
Main API router aggregating all v1 endpoints.
"""

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    users,
    reports,
    sources,
    tags,
    alerts,
    notifications,
    subscription,
    admin,
)


api_router = APIRouter()

# Include all routers with tags matching OpenAPI configuration
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(sources.router, prefix="/sources", tags=["sources"])
api_router.include_router(tags.router, prefix="/tags", tags=["tags"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
api_router.include_router(
    notifications.router, prefix="/notifications", tags=["notifications"]
)
api_router.include_router(
    subscription.router, prefix="/subscription", tags=["subscription"]
)
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
