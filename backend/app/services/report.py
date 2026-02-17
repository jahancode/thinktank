"""
Report service for report management operations.
"""

from datetime import datetime, timedelta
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
    # Build base query
    query = select(Report).where(
        Report.status == ReportStatus.TRANSLATED
    )

    # Apply filters
    if filters.source_id:
        query = query.where(Report.source_id == UUID(filters.source_id))

    if filters.tag_slug:
        # TODO: Join with report_tags table when implemented
        pass

    if filters.date_from:
        date_from = datetime.fromisoformat(filters.date_from)
        query = query.where(Report.published_at >= date_from)

    if filters.date_to:
        date_to = datetime.fromisoformat(filters.date_to)
        query = query.where(Report.published_at <= date_to)

    # Apply sorting
    sort_field = filters.sort.lstrip('-')
    is_desc = filters.sort.startswith('-')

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
        }
    }


async def search_reports(
    db: AsyncSession,
    query: str,
    page: int,
    per_page: int,
    user_id: Optional[UUID] = None,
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
        }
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
        select(User).where(User.id == user_id)
    )
    user = user_result.scalar_one_or_none()

    if not user or not user.user_interests:
        # If no interests, return trending reports
        return await get_trending_reports(db, "week", limit)

    # TODO: Implement sophisticated recommendation algorithm
    # For now, find reports tagged with user's interests
    # This requires report_tags table to be implemented

    # Fallback: return recent reports
    query = (
        select(Report)
        .where(Report.status == ReportStatus.TRANSLATED)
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
        }
    }


async def get_report(
    db: AsyncSession,
    report_id: str,
    user_id: Optional[UUID] = None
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
        select(Report).where(Report.id == UUID(report_id)).options(selectinload(Report.source))
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    # Check quota if user is authenticated
    if user_id:
        user_result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = user_result.scalar_one_or_none()

        if user:
            # Check and increment report view quota
            await check_quota(user, "reports_viewed")
            await increment_quota(db, user, "reports_viewed")

            logger.info(f"User {user.email} viewed report {report_id}")

    # Increment view count
    report.view_count += 1
    await db.commit()
    await db.refresh(report)

    data = ReportResponse.model_validate(report)

    return {
        "success": True,
        "data": data,
    }


async def download_pdf(db: AsyncSession, report_id: str, user_id: UUID) -> dict:
    """
    Download report as PDF with quota enforcement.

    Args:
        db: Database session
        report_id: Report UUID
        user_id: User ID

    Returns:
        PDF download URL or path

    Raises:
        HTTPException: If PDF not found or quota exceeded
    """
    # Find report
    result = await db.execute(
        select(Report).where(Report.id == UUID(report_id))
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    # Generate PDF on-demand if not yet generated
    if not report.pdf_path:
        if report.status != ReportStatus.TRANSLATED or not report.title_fa:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not translated yet"
            )
        try:
            from app.models.source import Source as SourceModel
            source_name = None
            if report.source_id:
                src_result = await db.execute(
                    select(SourceModel.name).where(SourceModel.id == report.source_id)
                )
                source_name = src_result.scalar_one_or_none()

            from app.services.pdf_generator import get_pdf_service as _get_pdf
            pdf_svc = _get_pdf()
            pdf_bytes = pdf_svc.generate_report_pdf(
                title_en=report.title_en,
                title_fa=report.title_fa,
                content_fa=report.content_fa,
                summary_fa=report.summary_fa,
                authors=report.authors,
                source_name=source_name,
                original_url=report.original_url,
                published_at=report.published_at,
            )
            filename = f"{report.id}.pdf"
            report.pdf_path = pdf_svc.upload_to_minio(pdf_bytes, filename)
            report.pdf_generated_at = datetime.utcnow()
            await db.commit()
            logger.info(f"On-demand PDF generated for report {report_id}")
        except Exception as e:
            logger.error(f"On-demand PDF generation failed for report {report_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="PDF generation failed"
            )

    # Get user and check quota
    user_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Check and increment PDF download quota
    await check_quota(user, "pdfs_downloaded")
    await increment_quota(db, user, "pdfs_downloaded")

    logger.info(f"User {user.email} downloaded PDF for report {report_id}")

    # Download PDF bytes from MinIO and return them
    from app.services.pdf_generator import get_pdf_service as _get_pdf_svc
    pdf_svc = _get_pdf_svc()
    pdf_bytes = pdf_svc.download_object(report.pdf_path)

    return {
        "pdf_bytes": pdf_bytes,
        "filename": f"{report.title_fa or report.title_en}.pdf",
    }


async def save_report(
    db: AsyncSession,
    user_id: UUID,
    report_id: str,
    folder: str,
    notes: Optional[str],
) -> dict:
    """
    Save report to user's collection.

    TODO: Implement saved_reports table and logic

    Args:
        db: Database session
        user_id: User ID
        report_id: Report UUID
        folder: Folder name
        notes: Optional notes

    Returns:
        Success message
    """
    # Verify report exists
    result = await db.execute(
        select(Report).where(Report.id == UUID(report_id))
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    # Increment save count
    report.save_count += 1
    await db.commit()

    logger.info(f"User {user_id} saved report {report_id} to folder '{folder}'")

    return {
        "success": True,
        "message": "Report saved successfully"
    }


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
    result = await db.execute(
        select(Report).where(Report.id == UUID(report_id))
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    if not report.original_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report has no original URL to fetch from"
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


async def request_translation(
    db: AsyncSession, report_id: str, model: Optional[str] = None
) -> dict:
    """
    Queue a translation task for a report, optionally with a specific model.

    Args:
        db: Database session
        report_id: Report UUID
        model: Optional model override for translation

    Returns:
        Dict with queue status

    Raises:
        HTTPException: If report not found or has no English content
    """
    result = await db.execute(
        select(Report).where(Report.id == UUID(report_id))
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    if not report.title_en:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report has no English content to translate"
        )

    # Reset status to pending for re-translation
    report.status = ReportStatus.PENDING
    report.processing_error = None
    await db.commit()

    # Queue the translation task
    from app.tasks.translation import translate_report_task
    translate_report_task.delay(report_id, "pro", model)

    logger.info(
        f"Queued translation for report {report_id}"
        + (f" with model {model}" if model else "")
    )

    return {
        "success": True,
        "status": "queued",
        "message": "Translation has been queued",
        "model": model,
    }


async def unsave_report(db: AsyncSession, user_id: UUID, report_id: str) -> None:
    """
    Remove report from user's saved collection.

    TODO: Implement with saved_reports table

    Args:
        db: Database session
        user_id: User ID
        report_id: Report UUID
    """
    # Verify report exists
    result = await db.execute(
        select(Report).where(Report.id == UUID(report_id))
    )
    report = result.scalar_one_or_none()

    if report and report.save_count > 0:
        report.save_count -= 1
        await db.commit()

    logger.info(f"User {user_id} unsaved report {report_id}")
