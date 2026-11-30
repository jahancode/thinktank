"""Durable keyword notifications, digests and retryable email delivery."""

from datetime import datetime, timezone, timedelta
from sqlalchemy import select, text
from app.tasks.celery import celery_app
from app.tasks.runtime import run
from app.models.user import User
from app.models.alert import UserAlert, NotificationType
from app.models.notification import Notification
from app.models.report import Report, ReportStatus
from app.models.tag import ReportTag


@celery_app.task
def match_alerts():
    async def match(db):
        await db.execute(text("SELECT pg_advisory_xact_lock(814638202)"))
        rows = (
            (
                await db.execute(
                    select(Report)
                    .where(
                        Report.status == ReportStatus.TRANSLATED,
                        Report.updated_at
                        >= datetime.now(timezone.utc) - timedelta(days=2),
                    )
                    .limit(500)
                )
            )
            .scalars()
            .all()
        )
        alerts = (
            await db.execute(
                select(UserAlert, User)
                .join(User, User.id == UserAlert.user_id)
                .where(UserAlert.is_active == True, User.is_active == True)
            )
        ).all()
        count = 0
        for report in rows:
            body = " ".join(
                [
                    report.title_en or "",
                    report.content_en or "",
                    report.title_fa or "",
                    report.content_fa or "",
                ]
            ).casefold()
            for alert, user in alerts:
                if (
                    user.notification_preferences.get("alerts") is False
                    or report.created_at < alert.created_at
                ):
                    continue
                if alert.source_ids and report.source_id not in alert.source_ids:
                    continue
                if not any(
                    k and k.casefold() in body
                    for k in (alert.keyword, alert.keyword_fa)
                ):
                    continue
                if (
                    alert.tag_ids
                    and not (
                        await db.execute(
                            select(ReportTag.report_id).where(
                                ReportTag.report_id == report.id,
                                ReportTag.tag_id.in_(alert.tag_ids),
                            )
                        )
                    ).first()
                ):
                    continue
                key = f"alert:{alert.id}:{report.id}"
                exists = (
                    await db.execute(
                        select(Notification.id).where(
                            Notification.user_id == user.id,
                            Notification.data["key"].astext == key,
                        )
                    )
                ).first()
                if exists:
                    continue
                for channel in set(alert.notification_channels) & {"email", "in_app"}:
                    if channel == "email" and (
                        not user.is_verified
                        or user.notification_preferences.get("email") is False
                    ):
                        continue
                    db.add(
                        Notification(
                            user_id=user.id,
                            type=NotificationType(channel),
                            title=report.title_fa or report.title_en,
                            body=report.summary_fa or report.summary_en,
                            report_id=report.id,
                            data={"key": key},
                        )
                    )
                alert.last_triggered_at = datetime.now(timezone.utc)
                alert.trigger_count += 1
                count += 1
        return {"matches": count}

    return run(match)


def digest(frequency, days):
    async def enqueue(db):
        await db.execute(text("SELECT pg_advisory_xact_lock(814638203)"))
        stamp = datetime.now(timezone.utc)
        reports = (
            (
                await db.execute(
                    select(Report)
                    .where(
                        Report.status == ReportStatus.TRANSLATED,
                        Report.created_at >= stamp - timedelta(days=days),
                    )
                    .order_by(Report.published_at.desc())
                    .limit(10)
                )
            )
            .scalars()
            .all()
        )
        if not reports:
            return {"queued": 0}
        users = (
            (
                await db.execute(
                    select(User).where(
                        User.is_active == True,
                        User.is_verified == True,
                        User.digest_frequency == frequency,
                    )
                )
            )
            .scalars()
            .all()
        )
        count = 0
        for user in users:
            if user.notification_preferences.get("email") is False:
                continue
            key = f"digest:{frequency}:{stamp.date()}"
            if (
                await db.execute(
                    select(Notification.id).where(
                        Notification.user_id == user.id,
                        Notification.data["key"].astext == key,
                    )
                )
            ).first():
                continue
            db.add(
                Notification(
                    user_id=user.id,
                    type=NotificationType.EMAIL,
                    title=f"{frequency.title()} research digest",
                    body="\n".join(r.title_fa or r.title_en for r in reports),
                    data={"key": key},
                )
            )
            count += 1
        return {"queued": count}

    return run(enqueue)


@celery_app.task
def send_daily_digests():
    return digest("daily", 1)


@celery_app.task
def send_weekly_digests():
    return digest("weekly", 7)


@celery_app.task
def deliver_pending_emails():
    from app.services.email import send_email

    async def deliver(db):
        rows = (
            (
                await db.execute(
                    select(Notification)
                    .where(
                        Notification.type == NotificationType.EMAIL,
                        Notification.sent_at.is_(None),
                    )
                    .order_by(Notification.created_at)
                    .limit(20)
                    .with_for_update(skip_locked=True)
                )
            )
            .scalars()
            .all()
        )
        for row in rows:
            user = await db.get(User, row.user_id)
            if (
                user
                and user.is_active
                and user.is_verified
                and user.notification_preferences.get("email") is not False
            ):
                await send_email(
                    user.email,
                    row.title,
                    "notification",
                    {"body": row.body or "", "idempotency_key": str(row.id)},
                )
            row.sent_at = datetime.now(timezone.utc)
        return {"processed": len(rows)}

    return run(deliver)
