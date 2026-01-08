"""
Quota service for managing user quotas.
"""

from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, SubscriptionTier


# Quota limits by tier
QUOTA_LIMITS = {
    SubscriptionTier.FREE: {
        "reports_per_month": 10,
        "pdfs_per_month": 5,
        "alerts": 3,
    },
    SubscriptionTier.PRO: {
        "reports_per_month": float('inf'),
        "pdfs_per_month": float('inf'),
        "alerts": 20,
    },
    SubscriptionTier.ENTERPRISE: {
        "reports_per_month": float('inf'),
        "pdfs_per_month": float('inf'),
        "alerts": float('inf'),
    },
}


async def check_quota(user: User, quota_type: str) -> None:
    """
    Check if user has remaining quota.
    
    Args:
        user: User object
        quota_type: Type of quota to check ('reports_viewed', 'pdfs_downloaded')
        
    Raises:
        HTTPException: 429 if quota exceeded
    """
    limits = QUOTA_LIMITS[user.subscription_tier]
    
    if quota_type == "reports_viewed":
        limit = limits["reports_per_month"]
        current = user.reports_viewed_this_month
    elif quota_type == "pdfs_downloaded":
        limit = limits["pdfs_per_month"]
        current = user.pdfs_downloaded_this_month
    else:
        return  # Unknown quota type, allow
    
    if current >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Monthly {quota_type} quota exceeded. Upgrade your plan for unlimited access.",
        )


async def increment_quota(db: AsyncSession, user: User, quota_type: str) -> None:
    """
    Increment user's quota usage.
    
    Args:
        db: Database session
        user: User object
        quota_type: Type of quota to increment
    """
    if quota_type == "reports_viewed":
        user.reports_viewed_this_month += 1
    elif quota_type == "pdfs_downloaded":
        user.pdfs_downloaded_this_month += 1
    elif quota_type == "api_calls":
        user.api_calls_this_month += 1
    
    await db.commit()


async def reset_quotas(db: AsyncSession) -> None:
    """
    Reset all users' monthly quotas.
    
    Called by Celery Beat monthly on quota_reset_at date.
    
    TODO: Implement monthly quota reset
    """
    pass
