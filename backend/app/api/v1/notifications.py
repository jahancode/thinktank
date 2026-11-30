from uuid import UUID
"""
Notification endpoints: list, mark as read.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import get_current_user
from app.models.user import User
from app.services import notification as notification_service


router = APIRouter()


@router.get("")
async def list_notifications(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    List notifications for current user.
    """
    return await notification_service.list_notifications(
        db, current_user.id, page, per_page, unread_only
    )


@router.patch("/{notification_id}/read")
async def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Mark a notification as read.
    """
    return await notification_service.mark_as_read(
        db, notification_id, current_user.id
    )


@router.post("/read-all")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Mark all notifications as read for current user.
    """
    await notification_service.mark_all_as_read(db, current_user.id)
    return {"message": "All notifications marked as read"}
