"""
Admin endpoints: dashboard stats, user management, crawler control, model management.
"""

import asyncio
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import require_admin
from app.models.user import User
from app.services import admin as admin_service


class AddModelRequest(BaseModel):
    """Request body for adding a translation model."""

    model_id: str
    display_name: Optional[str] = None
    pricing_prompt: float = Field(0, ge=0)
    pricing_completion: float = Field(0, ge=0)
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


@router.get('/spending')
async def spending_overview(current_user: User = Depends(require_admin), db: AsyncSession = Depends(get_db_session)):
    from datetime import datetime, timezone
    from sqlalchemy import func
    from app.models.release import AISpend
    from app.config import settings
    stamp=datetime.now(timezone.utc).replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    rows=(await db.execute(select(AISpend).where(AISpend.created_at>=stamp).order_by(AISpend.created_at.desc()).limit(50))).scalars().all()
    total=(await db.execute(select(func.coalesce(func.sum(func.coalesce(AISpend.charged_usd,AISpend.reserved_usd)),0)).where(AISpend.created_at>=stamp))).scalar_one()
    return {'enabled':settings.ai_enabled,'hard_limit_usd':settings.ai_budget_hard_limit_usd,
        'max_call_usd':settings.ai_max_call_usd,'month_committed_usd':float(total),
        'remaining_usd':max(0,settings.ai_budget_hard_limit_usd-float(total)),
        'calls':[{'id':str(r.id),'model':r.model,'reserved_usd':float(r.reserved_usd),
            'charged_usd':float(r.charged_usd) if r.charged_usd is not None else None,
            'status':r.status,'created_at':r.created_at} for r in rows]}

from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from app.models.source import Source


class UserStatusRequest(BaseModel):
    is_active: bool
    reason: str = Field(min_length=3, max_length=500)


@router.patch("/users/{user_id}/status")
async def set_user_status(
    user_id: UUID,
    body: UserStatusRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(404, "User not found")
    if target.id == current_user.id or (
        target.role.value != "user" and current_user.role.value != "super_admin"
    ):
        raise HTTPException(403, "You cannot change this account status")
    target.is_active = body.is_active
    target.auth_version += 1
    await db.commit()
    return {"success": True}


class SourceControlsRequest(BaseModel):
    is_active: bool
    reset_failures: bool = False
    delay_seconds: float = Field(2, ge=0.5, le=60)
    max_pages: int = Field(3, ge=1, le=10)


@router.get("/sources/{source_id}")
async def source_controls(
    source_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    source = await db.get(Source, source_id)
    if not source:
        raise HTTPException(404, "Source not found")
    return {
        "id": str(source.id),
        "name": source.name,
        "is_active": source.is_active,
        "crawler_config": source.crawler_config,
        "consecutive_failures": source.consecutive_failures,
    }


@router.patch("/sources/{source_id}")
async def update_source_controls(
    source_id: UUID,
    body: SourceControlsRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    source = await db.get(Source, source_id)
    if not source:
        raise HTTPException(404, "Source not found")
    source.is_active = body.is_active
    source.crawler_config = {
        **source.crawler_config,
        "delay_seconds": body.delay_seconds,
        "pagination": {
            **source.crawler_config.get("pagination", {}),
            "max_pages": body.max_pages,
        },
    }
    if body.reset_failures:
        source.consecutive_failures = 0
    await db.commit()
    return {"success": True}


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


@router.get("/crawler/task/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: User = Depends(require_admin),
):
    """Get Celery task status by task ID."""
    from app.tasks.celery import celery_app as _celery

    result = _celery.AsyncResult(task_id)
    response = {
        "task_id": task_id,
        "state": result.state,  # PENDING, STARTED, SUCCESS, FAILURE, RETRY
    }

    if result.state == "SUCCESS":
        response["result"] = result.result
    elif result.state == "FAILURE":
        response["error"] = str(result.result) if result.result else "Unknown error"
    elif result.state == "RETRY":
        response["error"] = str(result.result) if result.result else None

    return response


@router.get("/costs")
async def get_ai_costs(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get AI translation cost breakdown by period.
    """
    return await admin_service.get_ai_costs(db, period)


@router.patch("/users/{user_id}/tier")
async def update_user_tier(
    user_id: UUID,
    tier: str = Query(..., pattern="^(free|pro|enterprise)$"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Manually update user's subscription tier.
    """
    return await admin_service.update_user_tier(db, user_id, tier)


@router.post("/users/{user_id}/ban")
async def ban_user(
    user_id: UUID,
    reason: str = Query(..., min_length=3, max_length=500),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Ban a user account.
    """
    return await set_user_status(
        UUID(str(user_id)),
        UserStatusRequest(is_active=False, reason=reason),
        current_user,
        db,
    )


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


# ---------------------------------------------------------------------------
# Translation management
# ---------------------------------------------------------------------------


@router.get("/translations")
async def list_translations(
    status: Optional[str] = Query(None),
    source_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """List reports with status filtering for translation management."""
    return await admin_service.list_translations(db, status, source_id, page, per_page)


@router.get("/translations/stats")
async def get_translation_stats(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """Get translation queue statistics."""
    return await admin_service.get_translation_queue_stats(db)


@router.post("/translations/{report_id}/translate")
async def translate_single_report(
    report_id: str,
    model: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """Translate a single report directly (without Celery)."""
    from app.services.report import request_translation

    return await request_translation(db, report_id, model, current_user)


class BatchTranslateRequest(BaseModel):
    """Request body for batch translation."""

    source_id: Optional[str] = None
    model: Optional[str] = None
    limit: int = Field(10, ge=1, le=100)


@router.post("/translations/translate-batch")
async def translate_batch(
    body: BatchTranslateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
):
    """Queue batch translation of pending reports as background tasks."""
    from uuid import UUID as _UUID
    from sqlalchemy import select as _select
    from app.models.report import Report as _Report, ReportStatus as _RS

    query = _select(_Report).where(_Report.status == _RS.PENDING)
    if body.source_id:
        query = query.where(_Report.source_id == _UUID(body.source_id))
    query = query.order_by(_Report.created_at.asc()).limit(body.limit)

    result = await db.execute(query)
    reports = result.scalars().all()

    if not reports:
        return {
            "success": True,
            "message": "No pending reports to translate",
            "queued": 0,
        }

    from app.services.report import request_translation
    from fastapi import HTTPException

    queued = []
    skipped = []
    for report in reports:
        try:
            await request_translation(db, str(report.id), body.model, current_user)
            queued.append(str(report.id))
        except HTTPException as exc:
            await db.rollback()
            skipped.append({"id": str(report.id), "detail": exc.detail})
    return {
        "success": True,
        "queued": len(queued),
        "report_ids": queued,
        "skipped": skipped,
    }
