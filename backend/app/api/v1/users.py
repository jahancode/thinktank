"""
User management endpoints: profile, interests, quotas, history.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate
from app.schemas.common import PaginatedResponse
from app.services import user as user_service


router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
):
    """
    Get current user profile.
    """
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Update current user profile.
    """
    return await user_service.update_user(db, current_user.id, user_update)


@router.get("/me/interests")
async def get_user_interests(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get user's research interests (tags with weights).
    """
    return await user_service.get_user_interests(db, current_user.id)


@router.put("/me/interests")
async def set_user_interests(
    tag_ids: list[str],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Set user's research interests.
    """
    return await user_service.set_user_interests(db, current_user.id, tag_ids)


@router.get("/me/saved")
async def get_saved_reports(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get user's saved reports with pagination.
    """
    return await user_service.get_saved_reports(
        db, current_user.id, page, per_page
    )


@router.get("/me/history")
async def get_reading_history(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get user's reading history with pagination.
    """
    return await user_service.get_reading_history(
        db, current_user.id, page, per_page
    )


@router.get("/me/usage")
async def get_quota_usage(
    current_user: User = Depends(get_current_user),
):
    """
    Get current quota usage for the user.
    """
    return {
        "tier": current_user.subscription_tier,
        "reports_viewed": current_user.reports_viewed_this_month,
        "pdfs_downloaded": current_user.pdfs_downloaded_this_month,
        "api_calls": current_user.api_calls_this_month,
        "quota_reset_at": current_user.quota_reset_at,
    }
