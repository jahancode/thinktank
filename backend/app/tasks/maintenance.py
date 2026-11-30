"""Periodic quota reset and bounded cleanup; uncertain AI charges are retained."""

from datetime import datetime, timezone, timedelta
from sqlalchemy import delete, update
from app.tasks.celery import celery_app
from app.tasks.runtime import run
from app.models.release import AuthSession
from app.models.report import Report, ReportStatus


@celery_app.task
def reset_monthly_quotas():
    from app.services.quota import reset_quotas

    return run(reset_quotas)


@celery_app.task
def cleanup_old_data():
    async def cleanup(db):
        now = datetime.now(timezone.utc)
        await db.execute(
            delete(AuthSession).where(AuthSession.expires_at < now - timedelta(days=7))
        )
        recovered = await db.execute(
            update(Report)
            .where(
                Report.status == ReportStatus.PROCESSING,
                Report.updated_at < now - timedelta(hours=2),
            )
            .values(
                status=ReportStatus.FAILED,
                processing_error="Worker did not complete; review before retrying",
                retry_count=Report.retry_count + 1,
            )
        )
        return {"recovered_jobs": recovered.rowcount}

    return run(cleanup)
