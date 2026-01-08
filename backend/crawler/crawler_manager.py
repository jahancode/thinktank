"""
Crawler manager for orchestrating crawl operations.
"""

from typing import List, Optional, Dict
from uuid import UUID
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import Source
from app.models.report import Report, ReportStatus
from app.database import get_db
from app.services.source import update_source_crawl_status
from app.utils.logger import logger

from crawler.base_crawler import CrawlerResult
from crawler.parsers import brookings, rand, carnegie, csis, ecfr, chatham_house


class CrawlerManager:
    """
    Manager for crawling operations.

    Handles:
    - Loading source configuration
    - Instantiating appropriate parser
    - Saving crawl results to database
    - Updating source crawl status
    """

    # Parser registry - maps source slug to parser module
    PARSER_REGISTRY = {
        "brookings": brookings,
        "rand": rand,
        "carnegie": carnegie,
        "csis": csis,
        "ecfr": ecfr,
        "chatham-house": chatham_house,
    }

    @staticmethod
    async def crawl_source(source_id: UUID) -> Dict:
        """
        Crawl a specific source and save results.

        Args:
            source_id: Source UUID to crawl

        Returns:
            Dict with crawl statistics
        """
        stats = {
            "source_id": str(source_id),
            "success": False,
            "new_reports": 0,
            "duplicate_reports": 0,
            "failed_reports": 0,
            "error": None,
        }

        async with get_db() as db:
            try:
                # Get source
                result = await db.execute(
                    select(Source).where(Source.id == source_id)
                )
                source = result.scalar_one_or_none()

                if not source:
                    stats["error"] = "Source not found"
                    logger.error(f"Source {source_id} not found")
                    return stats

                if not source.is_active:
                    stats["error"] = "Source is inactive"
                    logger.warning(f"Source {source.name} is inactive")
                    return stats

                logger.info(f"Starting crawl for source: {source.name}")

                # Get parser for this source
                parser = CrawlerManager._get_parser(source)
                if not parser:
                    stats["error"] = f"No parser available for {source.slug}"
                    logger.error(stats["error"])
                    await update_source_crawl_status(
                        db, source_id, False, stats["error"]
                    )
                    return stats

                # Run crawler
                results = await parser.run()

                logger.info(
                    f"Crawler returned {len(results)} results for {source.name}"
                )

                # Save results to database
                for result in results:
                    try:
                        saved = await CrawlerManager._save_result(
                            db, source_id, result
                        )
                        if saved:
                            stats["new_reports"] += 1
                        else:
                            stats["duplicate_reports"] += 1
                    except Exception as e:
                        logger.error(f"Failed to save result: {e}")
                        stats["failed_reports"] += 1

                # Update source crawl status
                await update_source_crawl_status(db, source_id, True)

                stats["success"] = True
                logger.info(
                    f"Crawl completed for {source.name}. "
                    f"New: {stats['new_reports']}, "
                    f"Duplicates: {stats['duplicate_reports']}, "
                    f"Failed: {stats['failed_reports']}"
                )

                return stats

            except Exception as e:
                error_msg = f"Crawl failed: {str(e)}"
                stats["error"] = error_msg
                logger.error(error_msg, exc_info=True)

                # Update source crawl status
                await update_source_crawl_status(db, source_id, False, error_msg)

                return stats

    @staticmethod
    def _get_parser(source: Source):
        """
        Get appropriate parser for a source.

        Args:
            source: Source model instance

        Returns:
            Parser instance or None
        """
        # Check if we have a custom parser for this source
        parser_module = CrawlerManager.PARSER_REGISTRY.get(source.slug)

        if parser_module and hasattr(parser_module, "create_parser"):
            # Use custom parser
            return parser_module.create_parser(
                source.id,
                source.crawler_config
            )

        # TODO: Add fallback to generic parsers based on crawler_config.type
        logger.warning(f"No parser found for source: {source.slug}")
        return None

    @staticmethod
    def _calculate_word_count(text: Optional[str]) -> int:
        """
        Calculate word count from text.

        Args:
            text: Text to count words in

        Returns:
            Word count
        """
        if not text:
            return 0
        # Split on whitespace and filter empty strings
        words = [w for w in text.split() if w.strip()]
        return len(words)

    @staticmethod
    def _calculate_read_time(word_count: int) -> int:
        """
        Calculate estimated read time in minutes.

        Assumes average reading speed of 200 words per minute.

        Args:
            word_count: Number of words

        Returns:
            Read time in minutes (minimum 1)
        """
        if word_count <= 0:
            return 1
        return max(1, word_count // 200)

    @staticmethod
    async def _save_result(
        db: AsyncSession,
        source_id: UUID,
        result: CrawlerResult
    ) -> bool:
        """
        Save a crawler result to database.

        Args:
            db: Database session
            source_id: Source UUID
            result: CrawlerResult to save

        Returns:
            True if new report saved, False if duplicate
        """
        # Check if report already exists
        existing = await db.execute(
            select(Report).where(Report.original_url == result.url)
        )
        if existing.scalar_one_or_none():
            logger.debug(f"Duplicate report: {result.url}")
            return False

        # Calculate word count from content (or summary as fallback)
        text_for_count = result.content or result.summary or ""
        word_count = CrawlerManager._calculate_word_count(text_for_count)
        read_time = CrawlerManager._calculate_read_time(word_count)

        # Create new report
        report = Report(
            source_id=source_id,
            title_en=result.title,
            original_url=result.url,
            content_en=result.content,
            summary_en=result.summary,
            authors=result.authors,
            published_at=result.published_at,
            content_type=result.content_type,
            status=ReportStatus.PENDING,
            scraped_at=datetime.utcnow(),
            word_count=word_count,
            read_time_minutes=read_time,
        )

        db.add(report)
        await db.commit()

        logger.info(f"Saved new report: {result.title[:50]} ({word_count} words)")
        return True

    @staticmethod
    async def crawl_all_sources() -> List[Dict]:
        """
        Crawl all active sources.

        Returns:
            List of crawl statistics for each source
        """
        all_stats = []

        async with get_db() as db:
            # Get all active sources
            result = await db.execute(
                select(Source).where(Source.is_active == True)
            )
            sources = result.scalars().all()

            logger.info(f"Starting crawl for {len(sources)} active sources")

            for source in sources:
                logger.info(f"Crawling source: {source.name}")
                stats = await CrawlerManager.crawl_source(source.id)
                all_stats.append(stats)

                # Add delay between sources to be respectful
                import asyncio
                await asyncio.sleep(5)

        return all_stats
