"""
Notification service for notification management.
"""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession


async def list_notifications(
    db: AsyncSession,
    user_id: UUID,
    page: int,
    per_page: int,
    unread_only: bool = False,
) -> dict:
    """
    List notifications for a user.
    
    TODO: Implement notification listing
    """
    return {
        "data": [],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": 0,
            "total_pages": 0,
        }
    }


async def mark_as_read(db: AsyncSession, notification_id: str, user_id: UUID) -> dict:
    """
    Mark a notification as read.
    
    TODO: Implement mark as read
    """
    return {"message": "Notification marked as read"}


async def mark_all_as_read(db: AsyncSession, user_id: UUID) -> None:
    """
    Mark all notifications as read for a user.
    
    TODO: Implement mark all as read
    """
    pass
