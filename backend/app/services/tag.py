"""
Tag service for tag management.
"""

from typing import Optional
from uuid import UUID
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.tag import Tag, ReportTag
from app.models.report import Report, ReportStatus
from app.schemas.report import ReportListItem as ReportResponse


async def list_tags(db: AsyncSession, category: Optional[str] = None) -> list:
    """
    List all tags, optionally filtered by category.

    Args:
        db: Database session
        category: Optional category filter ('region', 'topic', 'policy_area')

    Returns:
        List of tags with bilingual names
    """
    query = select(Tag).order_by(Tag.name_en)

    if category:
        query = query.where(Tag.category == category)

    result = await db.execute(query)
    tags = result.scalars().all()

    return [
        {
            "id": str(tag.id),
            "name_en": tag.name_en,
            "name_fa": tag.name_fa,
            "slug": tag.slug,
            "category": tag.category,
            "usage_count": tag.usage_count,
        }
        for tag in tags
    ]


async def get_tag_by_slug(db: AsyncSession, slug: str) -> Optional[Tag]:
    """
    Get tag by slug.

    Args:
        db: Database session
        slug: Tag slug

    Returns:
        Tag object if found, None otherwise
    """
    result = await db.execute(
        select(Tag).where(Tag.slug == slug)
    )
    return result.scalar_one_or_none()


async def get_reports_by_tag(
    db: AsyncSession,
    tag_slug: str,
    page: int,
    per_page: int
) -> dict:
    """
    Get reports tagged with a specific tag.

    Args:
        db: Database session
        tag_slug: Tag slug
        page: Page number (1-indexed)
        per_page: Items per page

    Returns:
        Paginated list of reports with the specified tag

    Raises:
        HTTPException: If tag not found
    """
    # Find tag
    tag = await get_tag_by_slug(db, tag_slug)
    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tag '{tag_slug}' not found"
        )

    # Query reports with this tag
    # Join Report with ReportTag to filter by tag
    query = (
        select(Report)
        .join(ReportTag, Report.id == ReportTag.report_id)
        .where(
            ReportTag.tag_id == tag.id,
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
            "tag": {
                "slug": tag.slug,
                "name_en": tag.name_en,
                "name_fa": tag.name_fa,
                "category": tag.category,
            }
        }
    }


async def get_popular_tags(db: AsyncSession, limit: int = 20) -> list:
    """
    Get most popular tags by usage count.

    Args:
        db: Database session
        limit: Maximum number of tags to return

    Returns:
        List of popular tags
    """
    query = (
        select(Tag)
        .where(Tag.usage_count > 0)
        .order_by(desc(Tag.usage_count))
        .limit(limit)
    )

    result = await db.execute(query)
    tags = result.scalars().all()

    return [
        {
            "id": str(tag.id),
            "name_en": tag.name_en,
            "name_fa": tag.name_fa,
            "slug": tag.slug,
            "category": tag.category,
            "usage_count": tag.usage_count,
        }
        for tag in tags
    ]


async def get_tags_by_category(db: AsyncSession) -> dict:
    """
    Get tags grouped by category.

    Returns:
        Dictionary of tags organized by category
    """
    result = await db.execute(
        select(Tag).order_by(Tag.category, Tag.name_en)
    )
    all_tags = result.scalars().all()

    # Group by category
    grouped = {
        "region": [],
        "topic": [],
        "policy_area": [],
        "other": [],
    }

    for tag in all_tags:
        category = tag.category if tag.category in grouped else "other"
        grouped[category].append({
            "id": str(tag.id),
            "name_en": tag.name_en,
            "name_fa": tag.name_fa,
            "slug": tag.slug,
            "usage_count": tag.usage_count,
        })

    return {
        "success": True,
        "data": grouped
    }


async def add_tag_to_report(
    db: AsyncSession,
    report_id: UUID,
    tag_id: UUID,
    confidence: float = 1.0,
    is_manual: bool = False
) -> None:
    """
    Add a tag to a report.

    Args:
        db: Database session
        report_id: Report UUID
        tag_id: Tag UUID
        confidence: AI confidence score (0.0-1.0)
        is_manual: Whether tag was manually assigned

    Raises:
        HTTPException: If report or tag not found
    """
    # Verify report and tag exist
    report_result = await db.execute(
        select(Report).where(Report.id == report_id)
    )
    report = report_result.scalar_one_or_none()

    tag_result = await db.execute(
        select(Tag).where(Tag.id == tag_id)
    )
    tag = tag_result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found"
        )

    # Check if relationship already exists
    existing_result = await db.execute(
        select(ReportTag).where(
            ReportTag.report_id == report_id,
            ReportTag.tag_id == tag_id
        )
    )
    existing = existing_result.scalar_one_or_none()

    if existing:
        # Update existing relationship
        existing.confidence = confidence
        existing.is_manual = is_manual
    else:
        # Create new relationship
        report_tag = ReportTag(
            report_id=report_id,
            tag_id=tag_id,
            confidence=confidence,
            is_manual=is_manual
        )
        db.add(report_tag)

        # Increment tag usage count
        tag.usage_count += 1

    await db.commit()


async def remove_tag_from_report(
    db: AsyncSession,
    report_id: UUID,
    tag_id: UUID
) -> None:
    """
    Remove a tag from a report.

    Args:
        db: Database session
        report_id: Report UUID
        tag_id: Tag UUID
    """
    # Find and delete the relationship
    result = await db.execute(
        select(ReportTag).where(
            ReportTag.report_id == report_id,
            ReportTag.tag_id == tag_id
        )
    )
    report_tag = result.scalar_one_or_none()

    if report_tag:
        await db.delete(report_tag)

        # Decrement tag usage count
        tag_result = await db.execute(
            select(Tag).where(Tag.id == tag_id)
        )
        tag = tag_result.scalar_one_or_none()
        if tag and tag.usage_count > 0:
            tag.usage_count -= 1

        await db.commit()


async def get_report_tags(db: AsyncSession, report_id: UUID) -> list:
    """
    Get all tags for a specific report.

    Args:
        db: Database session
        report_id: Report UUID

    Returns:
        List of tags with confidence scores
    """
    query = (
        select(Tag, ReportTag.confidence, ReportTag.is_manual)
        .join(ReportTag, Tag.id == ReportTag.tag_id)
        .where(ReportTag.report_id == report_id)
        .order_by(desc(ReportTag.confidence))
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        {
            "id": str(row[0].id),
            "name_en": row[0].name_en,
            "name_fa": row[0].name_fa,
            "slug": row[0].slug,
            "category": row[0].category,
            "confidence": row[1],
            "is_manual": row[2],
        }
        for row in rows
    ]
