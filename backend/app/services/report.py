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
    Full-text search for reports using PostgreSQL FTS.

    Args:
        db: Database session
        query: Search query string
        page: Page number (1-indexed)
        per_page: Items per page
        user_id: Optional user ID

    Returns:
        Paginated search results
    """
    # Build search query using PostgreSQL full-text search
    # Search in both English and Persian content
    search_query = select(Report).where(
        and_(
            Report.status == ReportStatus.TRANSLATED,
            or_(
                Report.title_en.ilike(f"%{query}%"),
                Report.title_fa.ilike(f"%{query}%"),
                Report.summary_en.ilike(f"%{query}%"),
                Report.summary_fa.ilike(f"%{query}%"),
            )
        )
    )

    # TODO: Upgrade to proper ts_vector search when search_vector is populated
    # search_query = select(Report).where(
    #     and_(
    #         Report.status == ReportStatus.TRANSLATED,
    #         func.to_tsvector('english', Report.search_vector).match(
    #             func.plainto_tsquery('english', query)
    #         )
    #     )
    # )

    # Order by relevance (for now, by published date)
    search_query = search_query.order_by(desc(Report.published_at))

    # Count total
    count_query = select(func.count()).select_from(search_query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    offset = (page - 1) * per_page
    search_query = search_query.offset(offset).limit(per_page)

    # Execute
    result = await db.execute(search_query)
    reports = result.scalars().all()

    # Convert to response
    data = [ReportResponse.model_validate(report) for report in reports]

    total_pages = (total + per_page - 1) // per_page

    logger.info(f"Search query '{query}' returned {total} results")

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

    # Check quota if user is authenticated
    if user_id:
        user_result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = user_result.scalar_one_or_none()

        if user:
            # Check and increment report view quota
            await check_quota(user, "reports_per_month")
            await increment_quota(db, user, "reports_viewed_this_month")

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

    # Check if PDF exists
    if not report.pdf_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF not generated yet"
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
    await check_quota(user, "pdfs_per_month")
    await increment_quota(db, user, "pdfs_downloaded_this_month")

    logger.info(f"User {user.email} downloaded PDF for report {report_id}")

    return {
        "success": True,
        "data": {
            "pdf_url": report.pdf_path,
            "generated_at": report.pdf_generated_at,
        }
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
