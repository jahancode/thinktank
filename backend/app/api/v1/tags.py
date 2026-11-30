"""
Tag endpoints: list tags, get reports by tag.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.services import tag as tag_service


router = APIRouter()


@router.get("")
async def list_tags(
    category: str = Query(None, pattern="^(region|topic|policy_area)$"),
    db: AsyncSession = Depends(get_db_session),
):
    """
    List all tags, optionally filtered by category.
    """
    return await tag_service.list_tags(db, category)


@router.get("/{tag_slug}/reports")
async def get_reports_by_tag(
    tag_slug: str,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get reports tagged with a specific tag.
    """
    return await tag_service.get_reports_by_tag(
        db, tag_slug, page, per_page
    )
