"""
Admin endpoints: dashboard stats, user management, crawler control.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import require_admin
from app.models.user import User
from app.services import admin as admin_service


router = APIRouter()


@router.get("/stats")
async def get_dashboard_stats(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get admin dashboard statistics.

    Includes user metrics, content metrics, crawler health, costs, revenue.
    """
    return await admin_service.get_dashboard_stats(db)


@router.get("/users")
async def list_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    tier: str = None,
    role: str = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    List all users with filtering and pagination.
    """
    return await admin_service.list_users(db, page, per_page, tier, role)


@router.get("/crawler/status")
async def get_crawler_status(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get health status of all crawlers.
    """
    return await admin_service.get_crawler_status(db)


@router.post("/crawler/{source_id}/run")
async def trigger_crawler(
    source_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Manually trigger a crawler for a specific source.
    """
    return await admin_service.trigger_crawler(db, source_id)


@router.get("/costs")
async def get_ai_costs(
    period: str = Query("month", regex="^(day|week|month|year)$"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get AI translation cost breakdown by period.
    """
    return await admin_service.get_ai_costs(db, period)


@router.patch("/users/{user_id}/tier")
async def update_user_tier(
    user_id: str,
    tier: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Manually update user's subscription tier.
    """
    return await admin_service.update_user_tier(db, user_id, tier)


@router.post("/users/{user_id}/ban")
async def ban_user(
    user_id: str,
    reason: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Ban a user account.
    """
    return await admin_service.ban_user(db, user_id, reason)
