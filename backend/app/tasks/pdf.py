"""
Celery tasks for PDF generation and MinIO upload.
"""

import asyncio
import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import select

import app.database as database
from app.models.report import Report, ReportStatus
from app.models.source import Source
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
    from app.config import settings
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
    default_retry_delay=120,
)
def generate_pdf_task(self, report_id: str) -> dict:
    """
    Generate PDF for a single report and upload to MinIO.

    Args:
        report_id: UUID of the report

    Returns:
        Dict with PDF path and status
    """
    logger.info(f"Starting PDF generation for report {report_id}")

    try:
        result = run_async(_generate_pdf(report_id))
        return result
    except Exception as e:
        logger.error(f"PDF generation failed for report {report_id}: {e}")
        raise self.retry(exc=e, countdown=120 * (2 ** self.request.retries))


async def _generate_pdf(report_id: str) -> dict:
    """Internal async function for PDF generation."""
    async with database.AsyncSessionLocal() as db:
        # Fetch report with source
        result = await db.execute(
            select(Report).where(Report.id == UUID(report_id))
        )
        report = result.scalar_one_or_none()

        if not report:
            raise ValueError(f"Report not found: {report_id}")

        if not report.title_fa:
            raise ValueError(f"Report {report_id} has no Persian translation")

        # Fetch source name
        source_name = None
        if report.source_id:
            source_result = await db.execute(
                select(Source.name).where(Source.id == report.source_id)
            )
            source_name = source_result.scalar_one_or_none()

        # Generate PDF (lazy import to avoid WeasyPrint crash on startup)
        from app.services.pdf_generator import get_pdf_service
        pdf_service = get_pdf_service()
        pdf_bytes = pdf_service.generate_report_pdf(
            title_en=report.title_en,
            title_fa=report.title_fa,
            content_fa=report.content_fa,
            summary_fa=report.summary_fa,
            authors=report.authors,
            source_name=source_name,
            original_url=report.original_url,
            published_at=report.published_at,
        )

        # Upload to MinIO
        filename = f"{report.id}.pdf"
        pdf_path = pdf_service.upload_to_minio(pdf_bytes, filename)

        # Update report
        report.pdf_path = pdf_path
        report.pdf_generated_at = datetime.utcnow()
        await db.commit()

        logger.info(f"PDF generated and uploaded for report {report_id}: {pdf_path}")

        return {
            "status": "success",
            "report_id": report_id,
            "pdf_path": pdf_path,
            "size_bytes": len(pdf_bytes),
        }


@celery_app.task
def generate_pending_pdfs() -> dict:
    """
    Generate PDFs for all translated reports that don't have one yet.

    Called periodically by Celery Beat.
    """
    logger.info("Starting batch PDF generation for pending reports")
    result = run_async(_generate_pending_pdfs())
    return result


async def _generate_pending_pdfs() -> dict:
    """Internal async function for batch PDF generation."""
    async with database.AsyncSessionLocal() as db:
        result = await db.execute(
            select(Report)
            .where(Report.status == ReportStatus.TRANSLATED)
            .where(Report.title_fa.isnot(None))
            .where(Report.pdf_path.is_(None))
            .order_by(Report.created_at.asc())
            .limit(10)
        )
        reports = result.scalars().all()

        if not reports:
            logger.info("No pending PDFs to generate")
            return {"status": "no_pending", "count": 0}

        queued = 0
        for report in reports:
            generate_pdf_task.delay(str(report.id))
            queued += 1

        return {
            "status": "queued",
            "count": queued,
            "report_ids": [str(r.id) for r in reports],
        }
