"""
Quota service for managing user quotas.
"""

from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy import update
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
        "reports_per_month": float("inf"),
        "pdfs_per_month": float("inf"),
        "alerts": 20,
    },
    SubscriptionTier.ENTERPRISE: {
        "reports_per_month": float("inf"),
        "pdfs_per_month": float("inf"),
        "alerts": float("inf"),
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
    stamp = datetime.now(timezone.utc)
    if (
        user.quota_reset_at
        and user.quota_reset_at.replace(tzinfo=timezone.utc) <= stamp
    ):
        user.reports_viewed_this_month = user.pdfs_downloaded_this_month = (
            user.api_calls_this_month
        ) = 0
        user.quota_reset_at = next_month(stamp)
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
    fields = {
        "reports_viewed": "reports_viewed_this_month",
        "pdfs_downloaded": "pdfs_downloaded_this_month",
        "api_calls": "api_calls_this_month",
    }
    if quota_type not in fields:
        raise ValueError("Unknown quota type")
    field = getattr(User, fields[quota_type])
    limit = QUOTA_LIMITS[user.subscription_tier].get(
        "reports_per_month" if quota_type == "reports_viewed" else "pdfs_per_month",
        float("inf"),
    )
    await db.flush()
    stmt = update(User).where(User.id == user.id)
    if limit != float("inf") and quota_type != "api_calls":
        stmt = stmt.where(field < limit)
    value = (
        await db.execute(stmt.values({field: field + 1}).returning(field))
    ).scalar_one_or_none()
    if value is None:
        raise HTTPException(429, "Monthly quota exceeded")
    await db.commit()


def next_month(stamp):
    return stamp.replace(
        year=stamp.year + (stamp.month == 12),
        month=stamp.month % 12 + 1,
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )


async def reset_quotas(db):
    stamp = datetime.now(timezone.utc)
    await db.execute(
        update(User)
        .where(User.quota_reset_at <= stamp)
        .values(
            reports_viewed_this_month=0,
            pdfs_downloaded_this_month=0,
            api_calls_this_month=0,
            quota_reset_at=next_month(stamp),
        )
    )
    await db.commit()
