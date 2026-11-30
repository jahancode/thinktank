"""Persistent, user-scoped notification queries."""

from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import select, func, update
from fastapi import HTTPException
from app.models.notification import Notification


async def list_notifications(db, user_id, page, per_page, unread_only=False):
    query = select(Notification).where(Notification.user_id == user_id)
    if unread_only:
        query = query.where(Notification.is_read == False)
    total = (
        await db.execute(select(func.count()).select_from(query.subquery()))
    ).scalar_one()
    rows = (
        (
            await db.execute(
                query.order_by(Notification.created_at.desc())
                .offset((page - 1) * per_page)
                .limit(per_page)
            )
        )
        .scalars()
        .all()
    )
    return {
        "success": True,
        "data": [
            {c.name: getattr(r, c.name) for c in Notification.__table__.columns}
            for r in rows
        ],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": (total + per_page - 1) // per_page,
        },
    }


async def mark_as_read(db, notification_id, user_id):
    row = (
        await db.execute(
            update(Notification)
            .where(
                Notification.id == UUID(str(notification_id)),
                Notification.user_id == user_id,
            )
            .values(is_read=True, read_at=datetime.now(timezone.utc))
            .returning(Notification.id)
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(404, "Notification not found")
    await db.commit()
    return {"success": True}


async def mark_all_as_read(db, user_id):
    await db.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.is_read == False)
        .values(is_read=True, read_at=datetime.now(timezone.utc))
    )
    await db.commit()
