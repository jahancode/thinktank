"""
Admin endpoints: dashboard stats, user management, crawler control, model management.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import require_admin
from app.models.user import User
from app.services import admin as admin_service


class AddModelRequest(BaseModel):
    """Request body for adding a translation model."""
    model_id: str
    display_name: Optional[str] = None
    pricing_prompt: float = 0
    pricing_completion: float = 0
    context_length: Optional[int] = None
    is_free: bool = False


class UpdateModelRequest(BaseModel):
    """Request body for updating a translation model."""
    display_name: Optional[str] = None
    is_enabled: Optional[bool] = None
    is_free: Optional[bool] = None
    pricing_prompt: Optional[float] = None
    pricing_completion: Optional[float] = None
    sort_order: Optional[int] = None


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


# ---------------------------------------------------------------------------
# Translation model management
# ---------------------------------------------------------------------------

@router.get("/models")
async def list_models(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """List all admin-managed translation models (enabled + disabled)."""
    return await admin_service.list_translation_models(db)


@router.get("/models/openrouter")
async def browse_openrouter_models(
    search: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
):
    """Fetch models from OpenRouter API, optionally filtered by search term."""
    return await admin_service.fetch_openrouter_models(search)


@router.post("/models")
async def add_model(
    body: AddModelRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """Add a translation model (or re-enable if it already exists)."""
    return await admin_service.add_translation_model(db, body.model_dump())


@router.patch("/models/{model_id}")
async def update_model(
    model_id: str,
    body: UpdateModelRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """Update a translation model's settings."""
    updates = body.model_dump(exclude_none=True)
    return await admin_service.update_translation_model(db, model_id, updates)


@router.delete("/models/{model_id}")
async def delete_model(
    model_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """Remove a translation model."""
    return await admin_service.delete_translation_model(db, model_id)
