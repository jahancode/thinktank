"""
Report endpoints: list, retrieve, search, save, download PDF,
fetch full content, translate with model selection.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db_session
from app.dependencies import get_current_user, get_optional_user
from app.models.user import User
from app.models.translation_model import TranslationModel
from app.schemas.report import ReportResponse, ReportListResponse, ReportDetailResponse
from app.schemas.common import SearchFilters
from app.services import report as report_service


router = APIRouter()


class TranslateRequest(BaseModel):
    """Request body for translation endpoint."""
    model: Optional[str] = None


@router.get("", response_model=ReportListResponse)
async def list_reports(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    source_id: Optional[str] = None,
    tag_slug: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    sort: str = "-published_at",
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    List reports with filtering and pagination.

    Personalized if user is authenticated.
    """
    filters = SearchFilters(
        source_id=source_id,
        tag_slug=tag_slug,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
    )

    return await report_service.list_reports(
        db,
        page=page,
        per_page=per_page,
        filters=filters,
        user_id=current_user.id if current_user else None,
    )


@router.get("/search", response_model=ReportListResponse)
async def search_reports(
    query: str = Query(..., min_length=2),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Full-text search for reports.
    """
    return await report_service.search_reports(
        db,
        query=query,
        page=page,
        per_page=per_page,
        user_id=current_user.id if current_user else None,
    )


@router.get("/trending", response_model=ReportListResponse)
async def get_trending_reports(
    period: str = Query("week", regex="^(day|week|month)$"),
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get trending reports by view count.
    """
    return await report_service.get_trending_reports(db, period, limit)


@router.get("/recommended", response_model=ReportListResponse)
async def get_recommended_reports(
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get personalized report recommendations based on user interests.
    """
    return await report_service.get_recommended_reports(
        db, current_user.id, limit
    )


@router.get("/available-models")
async def get_available_models(
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get list of available translation models from DB.
    No authentication required. Returns same shape as before for frontend compat.
    """
    result = await db.execute(
        select(TranslationModel)
        .where(TranslationModel.is_enabled == True)
        .order_by(TranslationModel.sort_order)
    )
    models = result.scalars().all()

    # If DB is empty (migration not run yet), fall back to config
    if not models:
        return {
            "success": True,
            "data": settings.available_translation_models,
        }

    data = [
        {"id": m.model_id, "name": m.display_name, "free": m.is_free}
        for m in models
    ]
    return {"success": True, "data": data}


@router.post("/{report_id}/fetch-content")
async def fetch_report_content(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Trigger re-crawl of a report's detail page to fetch full content.
    Returns immediately with queued status.
    """
    return await report_service.fetch_full_content(db, report_id)


@router.post("/{report_id}/translate")
async def translate_report(
    report_id: str,
    body: TranslateRequest = TranslateRequest(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Queue translation of a report, optionally with a specific model.
    Returns immediately with queued status.
    """
    return await report_service.request_translation(db, report_id, body.model)


@router.get("/{report_id}", response_model=ReportDetailResponse)
async def get_report(
    report_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Get single report by ID.

    Enforces quota if user is authenticated.
    """
    return await report_service.get_report(
        db,
        report_id,
        user_id=current_user.id if current_user else None,
    )


@router.get("/{report_id}/pdf")
async def download_report_pdf(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Download report as PDF.

    Enforces PDF quota based on subscription tier.
    """
    result = await report_service.download_pdf(
        db, report_id, current_user.id
    )
    return Response(
        content=result["pdf_bytes"],
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{report_id}.pdf"',
        },
    )


@router.post("/{report_id}/save")
async def save_report(
    report_id: str,
    folder: str = "default",
    notes: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Save report to user's collection.
    """
    return await report_service.save_report(
        db, current_user.id, report_id, folder, notes
    )


@router.delete("/{report_id}/save")
async def unsave_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Remove report from user's saved collection.
    """
    await report_service.unsave_report(db, current_user.id, report_id)
    return {"message": "Report unsaved successfully"}
