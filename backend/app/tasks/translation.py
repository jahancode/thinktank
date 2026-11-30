"""
Celery tasks for AI translation of reports.
"""

import asyncio
import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

import app.database as database
from app.config import settings
from app.models.report import Report, ReportStatus
from app.models.user import User, SubscriptionTier
from app.services.translation import get_translation_service, TranslationResult
from app.tasks.celery import celery_app

logger = logging.getLogger(__name__)


def run_async(coro):
    """Helper to run async code in sync Celery tasks.

    Creates a fresh SQLAlchemy engine for the new event loop so that
    AsyncSessionLocal works correctly outside of the FastAPI process.
    """
    import sys
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession as _AS
    from sqlalchemy.pool import NullPool
    import app.database as db_module

    if sys.platform == "win32":
        loop = asyncio.SelectorEventLoop()
    else:
        loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    db_url = settings.database_url.replace("@localhost:", "@127.0.0.1:")

    worker_engine = create_async_engine(
        db_url,
        echo=False,
        poolclass=NullPool,
    )
    worker_session_factory = async_sessionmaker(
        worker_engine,
        class_=_AS,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    original_engine = db_module.engine
    original_session = db_module.AsyncSessionLocal
    db_module.engine = worker_engine
    db_module.AsyncSessionLocal = worker_session_factory

    try:
        return loop.run_until_complete(coro)
    finally:
        loop.run_until_complete(worker_engine.dispose())
        db_module.engine = original_engine
        db_module.AsyncSessionLocal = original_session
        loop.close()


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=300,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=3600,
)
def translate_report_task(self, report_id: str, tier: str = "pro", model: str = None) -> dict:
    """
    Translate a single report from English to Persian.

    Args:
        report_id: UUID of the report to translate
        tier: Subscription tier for model selection
        model: Optional model override (e.g. "google/gemini-2.5-flash-lite")

    Returns:
        Dict with translation result and metadata
    """
    if not settings.ai_enabled:
        return {"status": "disabled", "report_id": report_id}
    logger.info(f"Starting translation for report {report_id}" + (f" with model {model}" if model else ""))

    try:
        result = run_async(_translate_report(report_id, tier, model))

        # Queue PDF generation AFTER run_async completes
        # (must be outside the async context to avoid event loop conflicts)
        if result.get("status") == "success":
            try:
                from app.tasks.pdf import generate_pdf_task
                generate_pdf_task.delay(report_id)
                logger.info(f"Queued PDF generation for report {report_id}")
            except Exception as e:
                logger.warning(f"Could not queue PDF generation for {report_id}: {e}")

        return result
    except Exception as e:
        logger.error(f"Translation task failed for report {report_id}: {e}")
        # Mark report as failed
        run_async(_mark_report_failed(report_id, str(e)))
        raise


async def _translate_report(report_id: str, tier: str, model_override: str = None) -> dict:
    """
    Internal async function to translate a report.
    """
    async with database.AsyncSessionLocal() as db:
        report = (await db.execute(select(Report).where(Report.id == UUID(report_id)).with_for_update())).scalar_one_or_none()
        if not report:
            raise ValueError('Report not found')
        if report.status == ReportStatus.TRANSLATED:
            return {'status':'already_translated','report_id':report_id}
        if report.status == ReportStatus.PROCESSING and report.processing_error != 'queued':
            return {'status':'already_processing','report_id':report_id}
        report.status = ReportStatus.PROCESSING
        report.processing_error = None
        await db.commit()

        # Perform translation
        translation_service = get_translation_service()
        translation_result = await translation_service.translate_report(
            title_en=report.title_en,
            content_en=report.content_en,
            summary_en=report.summary_en,
            tier=tier,
            model_override=model_override,
        )

        if not translation_result.success:
            report.status = ReportStatus.FAILED
            report.processing_error = translation_result.error
            report.retry_count += 1
            await db.commit()
            raise RuntimeError(f"Translation failed: {translation_result.error}")

        # Update report with translation
        report.title_fa = translation_result.title_fa
        report.content_fa = translation_result.content_fa
        report.summary_fa = translation_result.summary_fa
        report.translation_model = translation_result.model_used
        report.translation_cost = translation_result.cost_usd
        report.status = ReportStatus.TRANSLATED
        report.processing_error = None

        await db.commit()

        logger.info(
            f"Report {report_id} translated successfully. "
            f"Model: {translation_result.model_used}, "
            f"Cost: ${translation_result.cost_usd}"
        )

        return {
            "status": "success",
            "report_id": report_id,
            "model": translation_result.model_used,
            "cost_usd": str(translation_result.cost_usd),
            "input_tokens": translation_result.input_tokens,
            "output_tokens": translation_result.output_tokens,
        }


async def _mark_report_failed(report_id: str, error: str) -> None:
    """Mark a report as failed with error message."""
    async with database.AsyncSessionLocal() as db:
        from sqlalchemy import case
        await db.execute(
            update(Report)
            .where(Report.id == UUID(report_id))
            .values(
                status=ReportStatus.FAILED,
                processing_error=error,
                retry_count=case((Report.status == ReportStatus.FAILED, Report.retry_count), else_=Report.retry_count + 1),
            )
        )
        await db.commit()


@celery_app.task
def translate_pending_reports() -> dict:
    """
    Process all pending reports for translation.

    Called periodically by Celery Beat.
    """
    if not settings.ai_enabled:
        return {"status":"disabled", "count":0}
    logger.info("Starting batch translation of pending reports")
    result = run_async(_translate_pending_reports())
    return result


async def _translate_pending_reports() -> dict:
    """Internal async function to process pending reports."""
    async with database.AsyncSessionLocal() as db:
        # Get pending reports (limit to avoid overwhelming the system)
        result = await db.execute(
            select(Report)
            .where(Report.status == ReportStatus.PENDING)
            .where(Report.retry_count < 3)  # Don't retry too many times
            .order_by(Report.created_at.asc())
            .limit(10)
        )
        reports = result.scalars().all()

        if not reports:
            logger.info("No pending reports to translate")
            return {"status": "no_pending_reports", "count": 0}

        queued_count = 0
        for report in reports:
            # Queue translation task
            translate_report_task.delay(str(report.id), "pro")
            queued_count += 1
            logger.info(f"Queued translation for report {report.id}")

        return {
            "status": "queued",
            "count": queued_count,
            "report_ids": [str(r.id) for r in reports],
        }


@celery_app.task
def translate_report_for_user(report_id: str, user_id: str) -> dict:
    """
    Translate a report with user-specific tier settings.

    Args:
        report_id: UUID of the report
        user_id: UUID of the requesting user

    Returns:
        Dict with translation result
    """
    if not settings.ai_enabled:
        return {"status": "disabled", "report_id": report_id}
    result = run_async(_translate_report_for_user(report_id, user_id))
    return result


async def _translate_report_for_user(report_id: str, user_id: str) -> dict:
    """Internal async function for user-specific translation."""
    async with database.AsyncSessionLocal() as db:
        # Get user's subscription tier
        result = await db.execute(
            select(User).where(User.id == UUID(user_id))
        )
        user = result.scalar_one_or_none()

        tier = "free"
        if user:
            tier = user.subscription_tier.value if user.subscription_tier else "free"

        # Queue the actual translation
        translate_report_task.delay(report_id, tier)

        return {
            "status": "queued",
            "report_id": report_id,
            "tier": tier,
        }


@celery_app.task
def retry_failed_translations() -> dict:
    """
    Retry all failed translations with retry_count < max.

    Called manually or by maintenance schedule.
    """
    if not settings.ai_enabled:
        return {"status": "disabled", "count": 0}
    logger.info("Retrying failed translations")
    result = run_async(_retry_failed_translations())
    return result


async def _retry_failed_translations() -> dict:
    """Internal async function to retry failed translations."""
    async with database.AsyncSessionLocal() as db:
        # Get failed reports that haven't exceeded retry limit
        result = await db.execute(
            select(Report)
            .where(Report.status == ReportStatus.FAILED)
            .where(Report.retry_count < 3)
            .order_by(Report.updated_at.asc())
            .limit(5)
        )
        reports = result.scalars().all()

        if not reports:
            return {"status": "no_failed_reports", "count": 0}

        # Reset status to pending
        for report in reports:
            report.status = ReportStatus.PENDING
            report.processing_error = None

        await db.commit()

        # Queue for translation
        queued_count = 0
        for report in reports:
            translate_report_task.delay(str(report.id), "pro")
            queued_count += 1

        return {
            "status": "retrying",
            "count": queued_count,
            "report_ids": [str(r.id) for r in reports],
        }
