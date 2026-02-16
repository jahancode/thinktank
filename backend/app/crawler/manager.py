"""
Crawler manager: orchestrates crawling, parser registry, and result persistence.
"""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crawler.base import BaseCrawler, CrawlerResult
from app.database import get_db
from app.models.report import Report, ReportStatus
from app.models.source import Source

logger = logging.getLogger(__name__)

# Parser registry: source slug -> parser class
_PARSER_REGISTRY: dict[str, type[BaseCrawler]] = {}


def register_parser(slug: str):
    """Decorator to register a parser class for a source slug."""
    def wrapper(cls):
        _PARSER_REGISTRY[slug] = cls
        return cls
    return wrapper


def _load_parsers():
    """Import parser modules so they self-register via @register_parser."""
    try:
        import app.crawler.parsers.brookings  # noqa: F401
    except ImportError:
        pass
    try:
        import app.crawler.parsers.csis  # noqa: F401
    except ImportError:
        pass
    try:
        import app.crawler.parsers.rand  # noqa: F401
    except ImportError:
        pass


# Load parsers on module import
_load_parsers()


class CrawlerManager:
    """
    Manages crawler execution and result persistence.
    """

    @staticmethod
    def _get_parser(source: Source) -> Optional[BaseCrawler]:
        """Instantiate the parser for a given source."""
        parser_cls = _PARSER_REGISTRY.get(source.slug)
        if not parser_cls:
            logger.warning(f"No parser registered for source '{source.slug}'")
            return None
        return parser_cls(
            source_name=source.name,
            base_url=source.base_url,
            crawler_config=source.crawler_config or {},
        )

    @staticmethod
    async def crawl_source(source_id: UUID) -> dict:
        """
        Crawl a source: fetch, parse, deduplicate, and save new reports.

        Args:
            source_id: UUID of the source to crawl

        Returns:
            Dict with crawl statistics
        """
        async with get_db() as db:
            # Fetch source
            result = await db.execute(
                select(Source).where(Source.id == source_id)
            )
            source = result.scalar_one_or_none()

            if not source:
                raise ValueError(f"Source not found: {source_id}")

            if not source.is_active:
                logger.info(f"Source '{source.name}' is inactive, skipping")
                return {"status": "skipped", "reason": "inactive"}

            # Circuit breaker: skip if too many consecutive failures
            if source.consecutive_failures >= 5:
                logger.warning(
                    f"Source '{source.name}' disabled (circuit breaker: "
                    f"{source.consecutive_failures} consecutive failures)"
                )
                return {"status": "circuit_breaker", "failures": source.consecutive_failures}

            # Get parser
            parser = CrawlerManager._get_parser(source)
            if not parser:
                return {"status": "no_parser", "slug": source.slug}

            try:
                # Run crawler
                crawl_results = await parser.run()

                # Save results
                saved, skipped = await CrawlerManager._save_results(
                    db, source.id, crawl_results
                )

                # Update source metadata
                source.last_crawled_at = datetime.utcnow()
                source.last_success_at = datetime.utcnow()
                source.consecutive_failures = 0
                await db.commit()

                logger.info(
                    f"Crawl completed for '{source.name}': "
                    f"{saved} new, {skipped} duplicates"
                )

                return {
                    "status": "success",
                    "source": source.name,
                    "total_found": len(crawl_results),
                    "saved": saved,
                    "skipped": skipped,
                }

            except Exception as e:
                # Increment failure counter
                source.last_crawled_at = datetime.utcnow()
                source.consecutive_failures += 1
                await db.commit()

                logger.error(
                    f"Crawl failed for '{source.name}' "
                    f"(failure #{source.consecutive_failures}): {e}",
                    exc_info=True,
                )

                return {
                    "status": "error",
                    "source": source.name,
                    "error": str(e),
                    "consecutive_failures": source.consecutive_failures,
                }

    @staticmethod
    async def _save_results(
        db: AsyncSession,
        source_id: UUID,
        results: list[CrawlerResult],
    ) -> tuple[int, int]:
        """
        Save crawl results to the database, deduplicating by original_url.

        Returns:
            Tuple of (saved_count, skipped_count)
        """
        saved = 0
        skipped = 0

        for result in results:
            # Check for duplicate
            existing = await db.execute(
                select(Report.id).where(Report.original_url == result.url)
            )
            if existing.scalar_one_or_none():
                skipped += 1
                continue

            # Create new report
            from app.crawler.utils import calculate_word_count, calculate_read_time

            word_count = calculate_word_count(result.content) if result.content else None
            read_time = calculate_read_time(result.content) if result.content else None

            report = Report(
                source_id=source_id,
                original_url=result.url,
                title_en=result.title,
                content_en=result.content,
                summary_en=result.summary,
                authors=result.authors if result.authors else None,
                published_at=result.published_at,
                content_type=result.content_type,
                word_count=word_count,
                read_time_minutes=read_time,
                status=ReportStatus.PENDING,
            )
            db.add(report)
            saved += 1

        if saved > 0:
            await db.commit()

        return saved, skipped
