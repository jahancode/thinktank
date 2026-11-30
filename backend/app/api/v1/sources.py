"""
Source (think tank) endpoints: list, details, preferences.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import get_current_user
from app.models.user import User
from app.services import source as source_service


router = APIRouter()


@router.get("")
async def list_sources(
    db: AsyncSession = Depends(get_db_session),
):
    """
    List all active think tank sources.
    """
    return await source_service.list_sources(db)


@router.get("/{source_id}")
async def get_source(
    source_id: str,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get details for a specific source.
    """
    return await source_service.get_source(db, source_id)


@router.get("/{source_id}/reports")
async def get_source_reports(
    source_id: str,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Get reports from a specific source with pagination.
    """
    return await source_service.get_source_reports(
        db, source_id, page, per_page
    )


@router.patch("/{source_id}/preference")
async def set_source_preference(
    source_id: str,
    is_favorite: bool = False,
    is_muted: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Set user's preference for a source (favorite/muted).
    """
    return await source_service.set_user_source_preference(
        db, current_user.id, source_id, is_favorite, is_muted
    )
