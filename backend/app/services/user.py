"""
User service for user management operations.
"""

from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.user import User
from app.schemas.user import UserUpdate


async def get_user_by_id(db: AsyncSession, user_id: UUID) -> Optional[User]:
    """
    Get user by ID.
    
    Args:
        db: Database session
        user_id: User UUID
        
    Returns:
        User object if found, None otherwise
    """
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    """
    Get user by email.
    
    Args:
        db: Database session
        email: User email
        
    Returns:
        User object if found, None otherwise
    """
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def update_user(db: AsyncSession, user_id: UUID, user_update: UserUpdate) -> User:
    """
    Update user profile.
    
    Args:
        db: Database session
        user_id: User UUID
        user_update: Update data
        
    Returns:
        Updated user object
        
    Raises:
        HTTPException: If user not found
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update fields
    update_data = user_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    await db.commit()
    await db.refresh(user)
    return user


async def get_user_interests(db: AsyncSession, user_id: UUID) -> list:
    """
    Get user's research interests (tag slugs).

    Args:
        db: Database session
        user_id: User UUID

    Returns:
        List of tag slugs representing user's interests
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user.user_interests or []


async def set_user_interests(db: AsyncSession, user_id: UUID, tag_slugs: list[str]) -> dict:
    """
    Set user's research interests.

    Args:
        db: Database session
        user_id: User UUID
        tag_slugs: List of tag slugs to set as interests

    Returns:
        Success message with updated interests

    Raises:
        HTTPException: If user not found
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Validate tag_slugs length (max 20 interests)
    if len(tag_slugs) > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 20 interests allowed"
        )

    # TODO: Validate that tags exist in database

    # Update user interests
    user.user_interests = tag_slugs
    await db.commit()
    await db.refresh(user)

    return {
        "success": True,
        "message": "Interests updated successfully",
        "data": {"interests": tag_slugs}
    }


async def get_saved_reports(db: AsyncSession, user_id: UUID, page: int, per_page: int) -> dict:
    """
    Get user's saved reports.

    TODO: Implement with saved_reports join table
    For now, returns empty list

    Args:
        db: Database session
        user_id: User UUID
        page: Page number (1-indexed)
        per_page: Items per page

    Returns:
        Paginated saved reports list
    """
    # Verify user exists
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # TODO: Query saved_reports table when implemented
    # For now, return empty result
    return {
        "success": True,
        "data": [],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": 0,
            "total_pages": 0
        }
    }


async def get_reading_history(db: AsyncSession, user_id: UUID, page: int, per_page: int) -> dict:
    """
    Get user's reading history.

    TODO: Implement with reading_history table
    For now, returns empty list

    Args:
        db: Database session
        user_id: User UUID
        page: Page number (1-indexed)
        per_page: Items per page

    Returns:
        Paginated reading history
    """
    # Verify user exists
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # TODO: Query reading_history table when implemented
    # For now, return empty result
    return {
        "success": True,
        "data": [],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": 0,
            "total_pages": 0
        }
    }


async def delete_user(db: AsyncSession, user_id: UUID) -> None:
    """
    Delete user account (soft delete by marking as inactive).

    Args:
        db: Database session
        user_id: User UUID

    Raises:
        HTTPException: If user not found
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Soft delete by marking as inactive
    user.is_active = False
    await db.commit()


async def get_user_stats(db: AsyncSession, user_id: UUID) -> dict:
    """
    Get user statistics (quota usage, reading stats, etc.).

    Args:
        db: Database session
        user_id: User UUID

    Returns:
        User statistics

    Raises:
        HTTPException: If user not found
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    from app.services.quota import QUOTA_LIMITS

    # Get quota limits for user's tier
    tier_limits = QUOTA_LIMITS.get(user.subscription_tier, {})

    return {
        "success": True,
        "data": {
            "subscription_tier": user.subscription_tier.value,
            "subscription_status": user.subscription_status.value,
            "quota": {
                "reports_viewed": user.reports_viewed_this_month,
                "reports_limit": tier_limits.get("reports_per_month", 0),
                "pdfs_downloaded": user.pdfs_downloaded_this_month,
                "pdfs_limit": tier_limits.get("pdfs_per_month", 0),
                "quota_reset_at": user.quota_reset_at.isoformat() if user.quota_reset_at else None,
            },
            "stats": {
                "saved_reports_count": 0,  # TODO: Query from saved_reports table
                "reading_history_count": 0,  # TODO: Query from reading_history table
                "interests_count": len(user.user_interests) if user.user_interests else 0,
            }
        }
    }
