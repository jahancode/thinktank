"""
Report service for report management operations.
"""

from datetime import datetime, timedelta
import asyncio

_pdf_slots = asyncio.Semaphore(2)
from typing import Optional
from uuid import UUID
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models.report import Report, ReportStatus
from app.models.user import User
from app.models.source import Source
from app.schemas.common import SearchFilters, PaginationMeta
from app.schemas.report import ReportResponse
from app.services.quota import check_quota, increment_quota
from app.utils.logger import logger


async def list_reports(
    db: AsyncSession,
    page: int,
    per_page: int,
    filters: SearchFilters,
    user_id: Optional[UUID] = None,
) -> dict:
    """
    List reports with filtering and pagination.

    Args:
        db: Database session
        page: Page number (1-indexed)
        per_page: Items per page
        filters: Search/filter parameters
        user_id: Optional user ID for personalization

    Returns:
        Paginated report list with metadata
    """
    # Build base query - show translated and pending reports
    query = select(Report).where(
        Report.status.in_(
            [ReportStatus.TRANSLATED, ReportStatus.PENDING, ReportStatus.PROCESSING]
        )
    )

    # Apply filters
    if filters.source_id:
        query = query.where(Report.source_id == UUID(filters.source_id))

    if filters.tag_slug:
        from app.models.tag import ReportTag, Tag

        query = (
            query.join(ReportTag, ReportTag.report_id == Report.id)
            .join(Tag, Tag.id == ReportTag.tag_id)
            .where(Tag.slug == filters.tag_slug)
        )

    if filters.date_from:
        date_from = datetime.fromisoformat(filters.date_from)
        query = query.where(Report.published_at >= date_from)

    if filters.date_to:
        date_to = datetime.fromisoformat(filters.date_to)
        query = query.where(Report.published_at <= date_to)

    # Apply sorting
    sort_field = filters.sort.lstrip("-")
    is_desc = filters.sort.startswith("-")

    if sort_field == "published_at":
        order_col = Report.published_at
    elif sort_field == "view_count":
        order_col = Report.view_count
    elif sort_field == "created_at":
        order_col = Report.created_at
    else:
        order_col = Report.published_at

    query = query.order_by(desc(order_col) if is_desc else asc(order_col))

    # Count total before pagination
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)

    # Eagerly load source relationship
    query = query.options(selectinload(Report.source))

    # Execute query
    result = await db.execute(query)
    reports = result.scalars().all()

    # Convert to response schema
    data = [ReportResponse.model_validate(report) for report in reports]

    # Calculate pagination metadata
    total_pages = (total + per_page - 1) // per_page

    return {
        "success": True,
        "data": data,
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    }


async def search_reports(
    db: AsyncSession,
    query: str,
    page: int,
    per_page: int,
    user_id: Optional[UUID] = None,
    **filters,
) -> dict:
    """
    Full-text search for reports using SearchService.

    Delegates to SearchService which handles English (PostgreSQL FTS)
    and Persian (ILIKE) queries automatically.
    """
    from app.services.search import SearchService

    return await SearchService.search_reports(
        db,
        query=query,
        page=page,
        per_page=per_page,
        **filters,
    )


async def get_trending_reports(db: AsyncSession, period: str, limit: int) -> dict:
    """
    Get trending reports by view count within a time period.

    Args:
        db: Database session
        period: Time period ('day', 'week', 'month')
        limit: Maximum number of reports to return

    Returns:
        List of trending reports
    """
    # Calculate time threshold based on period
    now = datetime.utcnow()
    if period == "day":
        threshold = now - timedelta(days=1)
    elif period == "week":
        threshold = now - timedelta(days=7)
    elif period == "month":
        threshold = now - timedelta(days=30)
    else:
        threshold = now - timedelta(days=7)  # Default to week

    # Query for trending reports
    query = (
        select(Report)
        .where(
            and_(
                Report.status == ReportStatus.TRANSLATED,
                Report.published_at >= threshold,
            )
        )
        .order_by(desc(Report.view_count), desc(Report.published_at))
        .limit(limit)
    )

    result = await db.execute(query)
    reports = result.scalars().all()

    data = [ReportResponse.model_validate(report) for report in reports]

    return {
        "success": True,
        "data": data,
        "meta": {
            "page": 1,
            "per_page": limit,
            "total": len(data),
            "total_pages": 1,
        },
    }


async def get_recommended_reports(db: AsyncSession, user_id: UUID, limit: int) -> dict:
    """
    Get personalized recommendations based on user interests.

    Args:
        db: Database session
        user_id: User ID
        limit: Maximum number of recommendations

    Returns:
        List of recommended reports
    """
    # Get user interests
    user_result = await db.execute(
        select(User).where(User.id == user_id).with_for_update()
    )
    user = user_result.scalar_one_or_none()

    if not user or not user.user_interests:
        # If no interests, return trending reports
        return await get_trending_reports(db, "week", limit)

    from app.models.tag import ReportTag, Tag

    query = (
        select(Report)
        .join(ReportTag, ReportTag.report_id == Report.id)
        .join(Tag, Tag.id == ReportTag.tag_id)
        .where(
            Report.status == ReportStatus.TRANSLATED, Tag.slug.in_(user.user_interests)
        )
        .distinct()
        .options(selectinload(Report.source))
        .order_by(desc(Report.published_at))
        .limit(limit)
    )

    result = await db.execute(query)
    reports = result.scalars().all()

    data = [ReportResponse.model_validate(report) for report in reports]

    logger.info(f"Generated {len(data)} recommendations for user {user_id}")

    return {
        "success": True,
        "data": data,
        "meta": {
            "page": 1,
            "per_page": limit,
            "total": len(data),
            "total_pages": 1,
        },
    }


async def get_report(
    db: AsyncSession, report_id: str, user_id: Optional[UUID] = None
) -> dict:
    """
    Get single report by ID with quota enforcement.

    Args:
        db: Database session
        report_id: Report UUID
        user_id: Optional user ID (for quota enforcement)

    Returns:
        Report data

    Raises:
        HTTPException: If report not found or quota exceeded
    """
    # Find report with source eagerly loaded
    result = await db.execute(
        select(Report)
        .where(Report.id == UUID(str(report_id)))
        .options(selectinload(Report.source))
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )

    can_read_full = False
    # Check quota if user is authenticated
    if user_id:
        user_result = await db.execute(
            select(User).where(User.id == user_id).with_for_update()
        )
        user = user_result.scalar_one_or_none()

        if user:
            can_read_full = (
                not report.is_paid
                or user.subscription_tier.value != "free"
                or user.role.value in ("admin", "super_admin")
            )
        if user and can_read_full:
            from app.models.release import ReportRead

            period = datetime.utcnow().strftime("%Y-%m")
            read = (
                await db.execute(
                    select(ReportRead.id).where(
                        ReportRead.user_id == user.id,
                        ReportRead.report_id == report.id,
                        ReportRead.period == period,
                    )
                )
            ).scalar_one_or_none()
            if not read:
                await check_quota(user, "reports_viewed")
                db.add(ReportRead(user_id=user.id, report_id=report.id, period=period))
                await increment_quota(db, user, "reports_viewed")

    # Increment view count
    report.view_count += 1
    await db.commit()
    await db.refresh(report)
    await db.refresh(report, attribute_names=["source"])

    data = ReportResponse.model_validate(report)
    if not can_read_full:
        data.content_en = None
        data.content_fa = None
        data.pdf_path = None

    return {
        "success": True,
        "data": data,
    }


async def download_pdf(db: AsyncSession, report_id: str, user_id: UUID) -> dict:
    """
    Download report as PDF with quota enforcement.

    Generates PDF on-the-fly with optional MinIO caching.
    Falls back to on-the-fly generation if MinIO is unavailable.
    """
    # Find report with source
    result = await db.execute(select(Report).where(Report.id == UUID(str(report_id))))
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )

    if report.status != ReportStatus.TRANSLATED or not report.title_fa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not translated yet"
        )

    # Get user and check quota first (before expensive PDF generation)
    user_result = await db.execute(
        select(User).where(User.id == user_id).with_for_update()
    )
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    await check_quota(user, "pdfs_downloaded")
    if (
        report.is_paid
        and user.subscription_tier.value == "free"
        and user.role.value == "user"
    ):
        raise HTTPException(403, "This report requires a paid plan")

    # Try to fetch cached PDF from MinIO
    pdf_bytes = None
    if report.pdf_path:
        try:
            from app.services.pdf_generator import get_pdf_service as _get_pdf

            pdf_bytes = await asyncio.to_thread(
                _get_pdf().download_object, report.pdf_path
            )
        except Exception as e:
            logger.warning(
                f"MinIO download failed for {report_id}, will regenerate: {e}"
            )

    # Generate on-the-fly if no cached version
    if not pdf_bytes:
        pdf_bytes = await _generate_pdf_bytes(db, report)

        # Try to cache in MinIO (non-blocking, don't fail if unavailable)
        try:
            from app.services.pdf_generator import get_pdf_service as _get_pdf

            pdf_svc = _get_pdf()
            filename = f"{report.id}.pdf"
            report.pdf_path = await asyncio.to_thread(
                pdf_svc.upload_to_minio, pdf_bytes, filename
            )
            report.pdf_generated_at = datetime.utcnow()
            await db.commit()
        except Exception as e:
            logger.warning(
                f"MinIO upload failed for {report_id}, PDF served without caching: {e}"
            )

    # Increment quota after successful generation
    await increment_quota(db, user, "pdfs_downloaded")
    logger.info(f"User {user.email} downloaded PDF for report {report_id}")

    return {
        "pdf_bytes": pdf_bytes,
        "filename": f"{report.title_fa or report.title_en}.pdf",
    }


async def _generate_pdf_bytes(db: AsyncSession, report: Report) -> bytes:
    """Generate PDF bytes for a report on-the-fly."""
    from app.models.source import Source as SourceModel

    source_name = None
    if report.source_id:
        src_result = await db.execute(
            select(SourceModel.name).where(SourceModel.id == report.source_id)
        )
        source_name = src_result.scalar_one_or_none()

    try:
        from app.services.pdf_generator import get_pdf_service as _get_pdf

        def render():
            return _get_pdf().generate_report_pdf(
                title_en=report.title_en,
                title_fa=report.title_fa,
                content_fa=report.content_fa,
                summary_fa=report.summary_fa,
                authors=report.authors,
                source_name=source_name,
                original_url=report.original_url,
                published_at=report.published_at,
            )

        async with _pdf_slots:
            return await asyncio.to_thread(render)

    except Exception as e:
        logger.error(f"PDF generation failed for report {report.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="PDF generation failed",
        )


async def save_report(db, user_id, report_id, folder, notes):
    from app.models.saved_report import UserSavedReport
    from sqlalchemy.dialects.postgresql import insert

    if not (
        await db.execute(select(Report.id).where(Report.id == UUID(str(report_id))))
    ).scalar_one_or_none():
        raise HTTPException(404, "Report not found")
    stmt = insert(UserSavedReport).values(
        user_id=user_id,
        report_id=UUID(str(report_id)),
        folder=folder[:100],
        notes=notes,
    )
    inserted = (
        await db.execute(
            stmt.on_conflict_do_nothing(
                index_elements=["user_id", "report_id"]
            ).returning(UserSavedReport.id)
        )
    ).scalar_one_or_none()
    if inserted:
        from sqlalchemy import update

        await db.execute(
            update(Report)
            .where(Report.id == UUID(str(report_id)))
            .values(save_count=Report.save_count + 1)
        )
    await db.commit()
    return {"success": True, "message": "Report saved successfully"}


async def fetch_full_content(db: AsyncSession, report_id: str) -> dict:
    """
    Queue a task to re-crawl a report's detail page for full content.

    Args:
        db: Database session
        report_id: Report UUID

    Returns:
        Dict with queue status

    Raises:
        HTTPException: If report not found or already has full content
    """
    result = await db.execute(select(Report).where(Report.id == UUID(str(report_id))))
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )

    if not report.original_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report has no original URL to fetch from",
        )

    # Queue the fetch task
    from app.tasks.crawler import fetch_report_content

    fetch_report_content.delay(report_id)

    logger.info(f"Queued content fetch for report {report_id}")

    return {
        "success": True,
        "status": "queued",
        "message": "Content fetch has been queued",
    }


async def request_translation(db, report_id, model=None, user=None):
    from app.config import settings
    from app.models.translation_model import TranslationModel
    from app.tasks.translation import translate_report_task
    from sqlalchemy import update

    if not settings.ai_enabled:
        raise HTTPException(503, "AI processing is disabled")
    if user is None:
        raise HTTPException(403, "Authenticated translation request required")
    admin = user.role.value in ("admin", "super_admin")
    chosen = model or settings.translation_model_budget
    tm = (
        await db.execute(
            select(TranslationModel).where(
                TranslationModel.model_id == chosen, TranslationModel.is_enabled == True
            )
        )
    ).scalar_one_or_none()
    if not tm or (
        not admin and user.subscription_tier.value == "free" and not tm.is_free
    ):
        raise HTTPException(403, "This model is unavailable for your plan")
    if not (tm.pricing_prompt or tm.pricing_completion) and not chosen.endswith(
        ":free"
    ):
        raise HTTPException(422, "Model pricing must be configured before use")
    user = (
        await db.execute(select(User).where(User.id == user.id).with_for_update())
    ).scalar_one()
    await check_quota(user, "api_calls")
    report = (
        await db.execute(
            select(Report).where(Report.id == UUID(str(report_id))).with_for_update()
        )
    ).scalar_one_or_none()
    if not report:
        raise HTTPException(404, "Report not found")
    if report.status == ReportStatus.PROCESSING:
        raise HTTPException(409, "A translation is already queued or processing")
    if report.status == ReportStatus.TRANSLATED and not admin:
        raise HTTPException(409, "This report is already translated")
    if not report.content_en:
        raise HTTPException(422, "Fetch article content before requesting translation")
    limit = 20 if user.subscription_tier.value == "free" else 200
    claimed = (
        await db.execute(
            update(User)
            .where(User.id == user.id, User.api_calls_this_month < limit)
            .values(api_calls_this_month=User.api_calls_this_month + 1)
            .returning(User.id)
        )
    ).scalar_one_or_none()
    if not claimed and not admin:
        raise HTTPException(429, "Monthly translation request limit reached")
    report.status = ReportStatus.PROCESSING
    report.processing_error = "queued"
    await db.commit()
    try:
        task = translate_report_task.delay(
            str(report.id), user.subscription_tier.value, chosen
        )
    except Exception:
        report.status = ReportStatus.PENDING
        report.processing_error = None
        if claimed:
            await db.execute(
                update(User)
                .where(User.id == user.id)
                .values(
                    api_calls_this_month=func.greatest(User.api_calls_this_month - 1, 0)
                )
            )
        await db.commit()
        raise HTTPException(503, "Translation queue temporarily unavailable")
    return {"success": True, "status": "queued", "task_id": task.id, "model": chosen}


async def unsave_report(db, user_id, report_id):
    from app.models.saved_report import UserSavedReport
    from sqlalchemy import delete, update

    removed = (
        await db.execute(
            delete(UserSavedReport)
            .where(
                UserSavedReport.user_id == user_id,
                UserSavedReport.report_id == UUID(str(report_id)),
            )
            .returning(UserSavedReport.id)
        )
    ).scalar_one_or_none()
    if removed:
        await db.execute(
            update(Report)
            .where(Report.id == UUID(str(report_id)))
            .values(save_count=func.greatest(Report.save_count - 1, 0))
        )
    await db.commit()
