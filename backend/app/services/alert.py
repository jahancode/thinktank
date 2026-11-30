"""User-scoped alert persistence with serialized tier quotas."""

from uuid import UUID
from sqlalchemy import select, func, delete
from fastapi import HTTPException
from app.models.alert import UserAlert
from app.models.user import User
from app.services.quota import QUOTA_LIMITS


async def list_user_alerts(db, user_id):
    return (
        (
            await db.execute(
                select(UserAlert)
                .where(UserAlert.user_id == user_id)
                .order_by(UserAlert.created_at.desc())
            )
        )
        .scalars()
        .all()
    )


async def create_alert(db, user_id, alert_data):
    user = (
        await db.execute(select(User).where(User.id == user_id).with_for_update())
    ).scalar_one()
    count = (
        await db.execute(
            select(func.count())
            .select_from(UserAlert)
            .where(UserAlert.user_id == user_id)
        )
    ).scalar_one()
    if count >= QUOTA_LIMITS[user.subscription_tier]["alerts"]:
        raise HTTPException(429, "Alert limit reached")
    row = UserAlert(user_id=user_id, **alert_data.model_dump())
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def update_alert(db, alert_id, user_id, alert_update):
    row = (
        await db.execute(
            select(UserAlert).where(
                UserAlert.id == UUID(str(alert_id)), UserAlert.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(404, "Alert not found")
    for k, v in alert_update.model_dump(exclude_unset=True).items():
        if v is None and k in ("keyword", "notification_channels", "is_active"):
            raise HTTPException(422, f"{k} cannot be null")
        setattr(row, k, v)
    await db.commit()
    await db.refresh(row)
    return row


async def delete_alert(db, alert_id, user_id):
    removed = (
        await db.execute(
            delete(UserAlert)
            .where(UserAlert.id == UUID(str(alert_id)), UserAlert.user_id == user_id)
            .returning(UserAlert.id)
        )
    ).scalar_one_or_none()
    if not removed:
        raise HTTPException(404, "Alert not found")
    await db.commit()
