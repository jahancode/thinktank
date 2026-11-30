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
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.csis  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.rand  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.heritage  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.cfr  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.atlantic_council  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.cnas  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.carnegie  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.fdd  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.americanprogress  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.piie  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.wilson  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.aei  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.stimson  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.hudson  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.cato  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.crisisgroup  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.chatham_house  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.carnegie_europe  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.iiss  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.ecfr  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.mitvim  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.jiss  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.jcpa  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.icfr  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")
    try:
        import app.crawler.parsers.ict  # noqa: F401
    except ImportError:
        logger.exception("Crawler parser import failed")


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

                if not crawl_results:
                    raise RuntimeError("No publications extracted; check access and parser selectors")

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
    async def fetch_article_content(report_id: UUID) -> dict:
        """
        Re-fetch a single report's detail page to extract full content.

        Given an existing report, fetches its original_url, parses the detail
        page using the appropriate source parser, and updates content_en.

        Args:
            report_id: UUID of the report to re-fetch

        Returns:
            Dict with fetch result status
        """
        async with get_db() as db:
            # Fetch report with source
            from sqlalchemy.orm import selectinload

            result = await db.execute(
                select(Report)
                .where(Report.id == report_id)
                .options(selectinload(Report.source))
            )
            report = result.scalar_one_or_none()

            if not report:
                raise ValueError(f"Report not found: {report_id}")

            if not report.original_url:
                raise ValueError(f"Report {report_id} has no original_url")

            source = report.source
            if not source:
                raise ValueError(f"Report {report_id} has no associated source")

            # Get parser for this source
            parser = CrawlerManager._get_parser(source)
            if not parser:
                raise ValueError(f"No parser registered for source '{source.slug}'")

            try:
                # Fetch the detail page
                async with parser._get_client() as client:
                    html = await parser._fetch_page(client, report.original_url)

                if not html:
                    return {
                        "status": "error",
                        "error": f"Failed to fetch page: {report.original_url}",
                    }

                # Parse the detail page
                parsed = parser.parse_detail_page(html, report.original_url)
                if not parsed:
                    return {
                        "status": "error",
                        "error": "Parser returned no result for detail page",
                    }

                if not parsed.content or len(parsed.content) < 100:
                    return {
                        "status": "error",
                        "error": "Parsed content too short or empty",
                    }

                # Update report with full content
                from app.crawler.utils import calculate_word_count, calculate_read_time

                new_word_count = calculate_word_count(parsed.content)

                # Only accept if we got substantially more content
                if new_word_count and new_word_count <= (report.word_count or 0):
                    return {
                        "status": "no_improvement",
                        "error": f"Re-crawl got {new_word_count} words, not better than existing {report.word_count}",
                    }

                report.content_en = parsed.content
                report.content_type = parsed.content_type or (
                    "full" if new_word_count and new_word_count > 200 else "summary"
                )
                report.word_count = new_word_count
                report.read_time_minutes = calculate_read_time(parsed.content)

                # Also update summary if we got a better one
                if parsed.summary and (not report.summary_en or len(parsed.summary) > len(report.summary_en)):
                    report.summary_en = parsed.summary

                # Reset status to pending so it can be re-translated
                report.status = ReportStatus.PENDING
                report.processing_error = None

                await db.commit()

                logger.info(
                    f"Fetched full content for report {report_id}: "
                    f"{report.word_count} words"
                )

                # Auto-trigger translation
                try:
                    from app.tasks.translation import translate_report_task
                    from app.config import settings
                    if settings.ai_enabled:
                        translate_report_task.delay(str(report_id), "pro")
                    logger.info(f"Auto-queued translation for report {report_id}")
                except Exception as e:
                    logger.warning(f"Could not auto-queue translation for {report_id}: {e}")

                return {
                    "status": "success",
                    "report_id": str(report_id),
                    "word_count": report.word_count,
                    "content_type": report.content_type,
                }

            except Exception as e:
                logger.error(
                    f"Failed to fetch content for report {report_id}: {e}",
                    exc_info=True,
                )
                return {"status": "error", "error": str(e)}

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
                article_type=result.article_type,
                word_count=word_count,
                read_time_minutes=read_time,
                status=ReportStatus.PENDING,
            )
            db.add(report)
            saved += 1

        if saved > 0:
            await db.commit()

        return saved, skipped
