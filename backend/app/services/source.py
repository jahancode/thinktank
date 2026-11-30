"""
Source service for think tank source management.
"""

from typing import Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.source import Source, SourceCategory
from app.models.report import Report, ReportStatus
from app.models.user import User
from app.schemas.report import ReportListItem as ReportResponse
from app.utils.logger import logger


async def list_sources(
    db: AsyncSession,
    category: Optional[str] = None,
    active_only: bool = True
) -> list:
    """
    List all sources, optionally filtered by category and active status.

    Args:
        db: Database session
        category: Optional category filter
        active_only: Filter for active sources only

    Returns:
        List of sources
    """
    query = select(Source).order_by(Source.name)

    if active_only:
        query = query.where(Source.is_active == True)

    if category:
        try:
            cat_enum = SourceCategory(category)
            query = query.where(Source.category == cat_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category: {category}"
            )

    result = await db.execute(query)
    sources = result.scalars().all()

    data = [
        {
            "id": str(source.id),
            "name": source.name,
            "slug": source.slug,
            "base_url": source.base_url,
            "logo_url": source.logo_url,
            "description": source.description,
            "category": source.category.value if source.category else None,
            "country": source.country,
            "is_active": source.is_active,
            "last_crawled_at": source.last_crawled_at.isoformat() if source.last_crawled_at else None,
            "created_at": source.created_at.isoformat(),
        }
        for source in sources
    ]

    return {
        "success": True,
        "data": data,
        "meta": {
            "page": 1,
            "per_page": len(data),
            "total": len(data),
            "total_pages": 1,
        }
    }


async def get_source_by_id(db: AsyncSession, source_id: UUID) -> Optional[Source]:
    """
    Get source by ID.

    Args:
        db: Database session
        source_id: Source UUID

    Returns:
        Source object if found, None otherwise
    """
    result = await db.execute(
        select(Source).where(Source.id == source_id)
    )
    return result.scalar_one_or_none()


async def get_source_by_slug(db: AsyncSession, slug: str) -> Optional[Source]:
    """
    Get source by slug.

    Args:
        db: Database session
        slug: Source slug

    Returns:
        Source object if found, None otherwise
    """
    result = await db.execute(
        select(Source).where(Source.slug == slug)
    )
    return result.scalar_one_or_none()


async def get_source(db: AsyncSession, source_id: str) -> dict:
    """
    Get source details by ID or slug.

    Args:
        db: Database session
        source_id: Source UUID or slug

    Returns:
        Source details

    Raises:
        HTTPException: If source not found
    """
    # Try to parse as UUID first
    try:
        uuid_id = UUID(source_id)
        source = await get_source_by_id(db, uuid_id)
    except ValueError:
        # Not a valid UUID, try as slug
        source = await get_source_by_slug(db, source_id)

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source not found"
        )

    # Count reports from this source
    count_query = select(func.count()).select_from(Report).where(
        Report.source_id == source.id,
        Report.status == ReportStatus.TRANSLATED
    )
    count_result = await db.execute(count_query)
    report_count = count_result.scalar() or 0

    return {
        "success": True,
        "data": {
            "id": str(source.id),
            "name": source.name,
            "slug": source.slug,
            "base_url": source.base_url,
            "rss_url": source.rss_url,
            "logo_url": source.logo_url,
            "description": source.description,
            "category": source.category.value if source.category else None,
            "country": source.country,
            "is_active": source.is_active,
            "last_crawled_at": source.last_crawled_at.isoformat() if source.last_crawled_at else None,
            "last_success_at": source.last_success_at.isoformat() if source.last_success_at else None,
            "consecutive_failures": source.consecutive_failures,
            "report_count": report_count,
            "created_at": source.created_at.isoformat(),
        }
    }


async def get_source_reports(
    db: AsyncSession,
    source_id: str,
    page: int,
    per_page: int
) -> dict:
    """
    Get reports from a specific source with pagination.

    Args:
        db: Database session
        source_id: Source UUID or slug
        page: Page number (1-indexed)
        per_page: Items per page

    Returns:
        Paginated list of reports from the source

    Raises:
        HTTPException: If source not found
    """
    # Find source
    try:
        uuid_id = UUID(source_id)
        source = await get_source_by_id(db, uuid_id)
    except ValueError:
        source = await get_source_by_slug(db, source_id)

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source not found"
        )

    # Query reports from this source
    query = (
        select(Report)
        .where(
            Report.source_id == source.id,
            Report.status == ReportStatus.TRANSLATED
        )
        .order_by(desc(Report.published_at))
    )

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)

    # Execute
    result = await db.execute(query)
    reports = result.scalars().all()

    # Convert to response
    data = [ReportResponse.model_validate(report) for report in reports]

    total_pages = (total + per_page - 1) // per_page

    return {
        "success": True,
        "data": data,
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
            "source": {
                "id": str(source.id),
                "name": source.name,
                "slug": source.slug,
                "category": source.category.value if source.category else None,
            }
        }
    }


async def set_user_source_preference(
    db: AsyncSession,
    user_id: UUID,
    source_id: UUID,
    is_favorite: Optional[bool] = None,
    is_muted: Optional[bool] = None,
) -> dict:
    """
    Set user's preference for a source (favorite/mute).

    TODO: Implement user_source_preferences table
    For now, returns success message

    Args:
        db: Database session
        user_id: User UUID
        source_id: Source UUID
        is_favorite: Whether to favorite the source
        is_muted: Whether to mute the source

    Returns:
        Success message

    Raises:
        HTTPException: If user or source not found
    """
    # Verify user exists
    user_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Verify source exists
    source = await get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source not found"
        )

    user.source_preferences = {**(user.source_preferences or {}), str(source_id): {"is_favorite": is_favorite, "is_muted": is_muted}}
    await db.commit()
    logger.info(
        f"User {user_id} set preference for source {source.name}: "
        f"favorite={is_favorite}, muted={is_muted}"
    )

    return {
        "success": True,
        "message": "Source preference updated",
        "data": {
            "source_id": str(source_id),
            "is_favorite": is_favorite,
            "is_muted": is_muted,
        }
    }


async def get_sources_by_category(db: AsyncSession) -> dict:
    """
    Get sources grouped by category.

    Returns:
        Dictionary of sources organized by category
    """
    result = await db.execute(
        select(Source)
        .where(Source.is_active == True)
        .order_by(Source.category, Source.name)
    )
    all_sources = result.scalars().all()

    # Group by category
    grouped = {
        "us_domestic": [],
        "us_foreign_policy": [],
        "european": [],
        "israeli": [],
        "other": [],
    }

    for source in all_sources:
        category = source.category.value if source.category else "other"
        grouped[category].append({
            "id": str(source.id),
            "name": source.name,
            "slug": source.slug,
            "logo_url": source.logo_url,
            "description": source.description,
            "country": source.country,
        })

    return {
        "success": True,
        "data": grouped
    }


async def get_source_stats(db: AsyncSession, source_id: UUID) -> dict:
    """
    Get statistics for a specific source.

    Args:
        db: Database session
        source_id: Source UUID

    Returns:
        Source statistics

    Raises:
        HTTPException: If source not found
    """
    source = await get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source not found"
        )

    # Count total reports
    total_count = await db.execute(
        select(func.count()).select_from(Report).where(Report.source_id == source_id)
    )
    total = total_count.scalar() or 0

    # Count translated reports
    translated_count = await db.execute(
        select(func.count()).select_from(Report).where(
            Report.source_id == source_id,
            Report.status == ReportStatus.TRANSLATED
        )
    )
    translated = translated_count.scalar() or 0

    # Get most recent report date
    latest_report = await db.execute(
        select(Report.published_at)
        .where(Report.source_id == source_id)
        .order_by(desc(Report.published_at))
        .limit(1)
    )
    latest_date = latest_report.scalar_one_or_none()

    return {
        "success": True,
        "data": {
            "source_id": str(source_id),
            "source_name": source.name,
            "total_reports": total,
            "translated_reports": translated,
            "pending_reports": total - translated,
            "last_crawled_at": source.last_crawled_at.isoformat() if source.last_crawled_at else None,
            "last_success_at": source.last_success_at.isoformat() if source.last_success_at else None,
            "latest_report_date": latest_date.isoformat() if latest_date else None,
            "consecutive_failures": source.consecutive_failures,
            "is_active": source.is_active,
        }
    }


async def update_source_crawl_status(
    db: AsyncSession,
    source_id: UUID,
    success: bool,
    error_message: Optional[str] = None
) -> None:
    """
    Update source crawl status after a crawl attempt.

    Args:
        db: Database session
        source_id: Source UUID
        success: Whether the crawl was successful
        error_message: Optional error message if crawl failed
    """
    source = await get_source_by_id(db, source_id)
    if not source:
        return

    source.last_crawled_at = datetime.utcnow()

    if success:
        source.last_success_at = datetime.utcnow()
        source.consecutive_failures = 0
    else:
        source.consecutive_failures += 1
        logger.warning(
            f"Crawl failed for source {source.name}: {error_message}. "
            f"Consecutive failures: {source.consecutive_failures}"
        )

        # Deactivate source after 10 consecutive failures
        if source.consecutive_failures >= 10:
            source.is_active = False
            logger.error(
                f"Source {source.name} deactivated after {source.consecutive_failures} "
                "consecutive failures"
            )

    await db.commit()
