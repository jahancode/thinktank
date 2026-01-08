"""
Celery tasks for web crawling operations.
"""

from uuid import UUID
from typing import List, Dict
from celery import group

from app.tasks.celery import celery_app
from app.utils.logger import logger
from crawler.crawler_manager import CrawlerManager


@celery_app.task(name="app.tasks.crawler.crawl_source", bind=True)
def crawl_source(self, source_id: str) -> Dict:
    """
    Crawl a specific source and save reports.

    Args:
        source_id: Source UUID as string

    Returns:
        Dict with crawl statistics
    """
    import asyncio

    logger.info(f"Starting crawl task for source: {source_id}")

    try:
        # Convert to UUID
        source_uuid = UUID(source_id)

        # Run async crawl in sync context
        loop = asyncio.get_event_loop()
        stats = loop.run_until_complete(
            CrawlerManager.crawl_source(source_uuid)
        )

        logger.info(f"Crawl task completed for source {source_id}: {stats}")
        return stats

    except Exception as e:
        error_msg = f"Crawl task failed for source {source_id}: {str(e)}"
        logger.error(error_msg, exc_info=True)

        # Retry task with exponential backoff
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries), max_retries=3)


@celery_app.task(name="app.tasks.crawler.crawl_all_sources")
def crawl_all_sources() -> List[Dict]:
    """
    Crawl all active sources in parallel.

    Returns:
        List of crawl statistics for each source
    """
    import asyncio
    from sqlalchemy import select
    from app.models.source import Source
    from app.database import get_db

    logger.info("Starting crawl all sources task")

    try:
        # Get all active source IDs
        async def get_active_sources():
            async with get_db() as db:
                result = await db.execute(
                    select(Source.id).where(Source.is_active == True)
                )
                return [str(source_id) for source_id in result.scalars().all()]

        loop = asyncio.get_event_loop()
        source_ids = loop.run_until_complete(get_active_sources())

        logger.info(f"Found {len(source_ids)} active sources to crawl")

        # Create parallel tasks for each source
        job = group([
            crawl_source.s(source_id) for source_id in source_ids
        ])

        # Execute tasks in parallel
        result = job.apply_async()
        all_stats = result.get(timeout=7200)  # 2 hour timeout

        logger.info(f"Crawl all sources completed. Processed {len(all_stats)} sources")
        return all_stats

    except Exception as e:
        logger.error(f"Crawl all sources task failed: {e}", exc_info=True)
        return []


@celery_app.task(name="app.tasks.crawler.crawl_source_by_slug")
def crawl_source_by_slug(slug: str) -> Dict:
    """
    Crawl a source by its slug.

    Args:
        slug: Source slug

    Returns:
        Crawl statistics
    """
    import asyncio
    from sqlalchemy import select
    from app.models.source import Source
    from app.database import get_db

    logger.info(f"Starting crawl task for source slug: {slug}")

    try:
        # Get source by slug
        async def get_source_id():
            async with get_db() as db:
                result = await db.execute(
                    select(Source.id).where(Source.slug == slug)
                )
                source_id = result.scalar_one_or_none()
                if not source_id:
                    raise ValueError(f"Source with slug '{slug}' not found")
                return source_id

        loop = asyncio.get_event_loop()
        source_id = loop.run_until_complete(get_source_id())

        # Crawl the source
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
    import asyncio
    from sqlalchemy import select
    from app.models.source import Source
    from app.database import get_db
    from crawler.crawler_manager import CrawlerManager

    logger.info(f"Testing crawler for source: {source_slug}")

    try:
        async def run_test():
            async with get_db() as db:
                # Get source
                result = await db.execute(
                    select(Source).where(Source.slug == source_slug)
                )
                source = result.scalar_one_or_none()

                if not source:
                    raise ValueError(f"Source '{source_slug}' not found")

                # Get parser
                parser = CrawlerManager._get_parser(source)
                if not parser:
                    raise ValueError(f"No parser for source '{source_slug}'")

                # Run crawler (don't save results)
                results = await parser.run()

                # Return sample results for inspection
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
                        for r in results[:5]  # First 5 results
                    ]
                }

        loop = asyncio.get_event_loop()
        test_results = loop.run_until_complete(run_test())

        logger.info(f"Test crawler completed for {source_slug}")
        return test_results

    except Exception as e:
        logger.error(f"Test crawler failed for {source_slug}: {e}", exc_info=True)
        raise
