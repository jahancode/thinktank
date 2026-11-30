"""
Celery tasks for web crawling operations.
"""

import asyncio
from uuid import UUID
from typing import List, Dict
from celery import group

from app.tasks.celery import celery_app
from app.utils.logger import logger
from app.crawler.manager import CrawlerManager


def run_async(coro):
    """Helper to run async code in sync Celery tasks.

    Creates a fresh SQLAlchemy engine + session factory for the new event loop
    and patches the database module so that ``get_db()`` / ``AsyncSessionLocal``
    use this worker-local engine instead of the one created at import time
    (which is bound to the FastAPI server's loop).
    """
    import sys
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from sqlalchemy.pool import NullPool
    from app.config import settings
    import app.database as db_module

    # On Windows, ProactorEventLoop has issues with DNS resolution inside
    # Celery workers.  Use SelectorEventLoop instead.
    if sys.platform == "win32":
        loop = asyncio.SelectorEventLoop()
    else:
        loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Replace 'localhost' with '127.0.0.1' to avoid DNS resolution issues
    db_url = settings.database_url.replace("@localhost:", "@127.0.0.1:")

    # Create a fresh engine for this worker's event loop
    worker_engine = create_async_engine(
        db_url,
        echo=False,
        poolclass=NullPool,
    )
    worker_session_factory = async_sessionmaker(
        worker_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    # Temporarily replace the global session factory & engine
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


@celery_app.task(name="app.tasks.crawler.crawl_source", bind=True)
def crawl_source(self, source_id: str) -> Dict:
    """
    Crawl a specific source and save reports.

    Args:
        source_id: Source UUID as string

    Returns:
        Dict with crawl statistics
    """
    logger.info(f"Starting crawl task for source: {source_id}")

    try:
        source_uuid = UUID(source_id)
        stats = run_async(CrawlerManager.crawl_source(source_uuid))

        logger.info(f"Crawl task completed for source {source_id}: {stats}")
        return stats

    except Exception as e:
        error_msg = f"Crawl task failed for source {source_id}: {str(e)}"
        logger.error(error_msg, exc_info=True)

        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries), max_retries=3)


@celery_app.task(name="app.tasks.crawler.crawl_all_sources")
def crawl_all_sources() -> List[Dict]:
    """
    Crawl all active sources in parallel.

    Returns:
        List of crawl statistics for each source
    """
    from sqlalchemy import select
    from app.models.source import Source
    from app.database import get_db

    logger.info("Starting crawl all sources task")

    try:
        async def get_active_sources():
            async with get_db() as db:
                result = await db.execute(
                    select(Source.id).where(Source.is_active == True)
                )
                return [str(source_id) for source_id in result.scalars().all()]

        source_ids = run_async(get_active_sources())

        logger.info(f"Found {len(source_ids)} active sources to crawl")

        # Create parallel tasks for each source
        job = group([
            crawl_source.s(source_id) for source_id in source_ids
        ])

        result = job.apply_async()
        all_stats = result.get(timeout=7200)

        logger.info(f"Crawl all sources completed. Processed {len(all_stats)} sources")
        return all_stats

    except Exception as e:
        logger.error(f"Crawl all sources task failed: {e}", exc_info=True)
        return []


@celery_app.task(name="app.tasks.crawler.fetch_report_content", bind=True)
def fetch_report_content(self, report_id: str) -> Dict:
    """
    Fetch full content for a single report by re-crawling its detail page.

    Args:
        report_id: Report UUID as string

    Returns:
        Dict with fetch result status
    """
    logger.info(f"Starting content fetch for report: {report_id}")

    try:
        report_uuid = UUID(report_id)
        result = run_async(CrawlerManager.fetch_article_content(report_uuid))

        logger.info(f"Content fetch completed for report {report_id}: {result}")
        return result

    except Exception as e:
        error_msg = f"Content fetch failed for report {report_id}: {str(e)}"
        logger.error(error_msg, exc_info=True)

        raise self.retry(exc=e, countdown=30, max_retries=2)


@celery_app.task(name="app.tasks.crawler.crawl_source_by_slug")
def crawl_source_by_slug(slug: str) -> Dict:
    """
    Crawl a source by its slug.

    Args:
        slug: Source slug

    Returns:
        Crawl statistics
    """
    from sqlalchemy import select
    from app.models.source import Source
    from app.database import get_db

    logger.info(f"Starting crawl task for source slug: {slug}")

    try:
        async def get_source_id():
            async with get_db() as db:
                result = await db.execute(
                    select(Source.id).where(Source.slug == slug)
                )
                source_id = result.scalar_one_or_none()
                if not source_id:
                    raise ValueError(f"Source with slug '{slug}' not found")
                return source_id

        source_id = run_async(get_source_id())

        return crawl_source(str(source_id))

    except Exception as e:
        logger.error(f"Crawl by slug failed for {slug}: {e}", exc_info=True)
        raise


@celery_app.task(name="app.tasks.crawler.test_crawler")
def test_crawler(source_slug: str) -> Dict:
    """
    Test crawler for a specific source without saving results.

    Useful for debugging and testing new parsers.

    Args:
        source_slug: Source slug to test

    Returns:
        Crawl results for inspection
    """
    from sqlalchemy import select
    from app.models.source import Source
    from app.database import get_db

    logger.info(f"Testing crawler for source: {source_slug}")

    try:
        async def run_test():
            async with get_db() as db:
                result = await db.execute(
                    select(Source).where(Source.slug == source_slug)
                )
                source = result.scalar_one_or_none()

                if not source:
                    raise ValueError(f"Source '{source_slug}' not found")

                parser = CrawlerManager._get_parser(source)
                if not parser:
                    raise ValueError(f"No parser for source '{source_slug}'")

                results = await parser.run()

                return {
                    "source": source.name,
                    "slug": source.slug,
                    "total_results": len(results),
                    "sample_results": [
                        {
                            "title": r.title,
                            "url": r.url,
                            "authors": r.authors,
                            "published_at": r.published_at.isoformat() if r.published_at else None,
                            "has_content": bool(r.content),
                            "has_summary": bool(r.summary),
                        }
                        for r in results[:5]
                    ]
                }

        test_results = run_async(run_test())

        logger.info(f"Test crawler completed for {source_slug}")
        return test_results

    except Exception as e:
        logger.error(f"Test crawler failed for {source_slug}: {e}", exc_info=True)
        raise
