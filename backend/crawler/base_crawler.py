"""
Base crawler class for all think tank crawlers.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import datetime
from uuid import UUID

from app.utils.logger import logger


class CrawlerResult:
    """Container for crawled report data."""

    def __init__(
        self,
        title: str,
        url: str,
        content: Optional[str] = None,
        summary: Optional[str] = None,
        authors: Optional[List[str]] = None,
        published_at: Optional[datetime] = None,
        content_type: str = "full",
    ):
        self.title = title
        self.url = url
        self.content = content
        self.summary = summary
        self.authors = authors or []
        self.published_at = published_at
        self.content_type = content_type

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "title_en": self.title,
            "original_url": self.url,
            "content_en": self.content,
            "summary_en": self.summary,
            "authors": self.authors,
            "published_at": self.published_at,
            "content_type": self.content_type,
        }

    def __repr__(self) -> str:
        return f"<CrawlerResult: {self.title[:50]}>"


class BaseCrawler(ABC):
    """
    Abstract base class for all crawlers.

    Each think tank should have its own crawler implementation
    that inherits from this base class.
    """

    def __init__(self, source_id: UUID, config: dict):
        """
        Initialize crawler.

        Args:
            source_id: UUID of the source being crawled
            config: Crawler configuration from source.crawler_config
        """
        self.source_id = source_id
        self.config = config
        self.results: List[CrawlerResult] = []

    @abstractmethod
    async def crawl(self) -> List[CrawlerResult]:
        """
        Main crawl method to be implemented by subclasses.

        Returns:
            List of CrawlerResult objects
        """
        pass

    async def extract_content(self, url: str) -> Optional[str]:
        """
        Extract full content from a report URL.

        Args:
            url: Report URL

        Returns:
            Extracted content text
        """
        # Default implementation - override in subclasses
        return None

    def validate_result(self, result: CrawlerResult) -> bool:
        """
        Validate a crawl result before adding to results.

        Args:
            result: CrawlerResult to validate

        Returns:
            True if valid, False otherwise
        """
        # Must have title and URL
        if not result.title or not result.url:
            logger.warning("Invalid result: missing title or URL")
            return False

        # URL must be valid
        if not result.url.startswith("http"):
            logger.warning(f"Invalid URL: {result.url}")
            return False

        # Title should not be too short
        if len(result.title.strip()) < 5:
            logger.warning(f"Title too short: {result.title}")
            return False

        return True

    def add_result(self, result: CrawlerResult) -> None:
        """
        Add a validated result to the results list.

        Args:
            result: CrawlerResult to add
        """
        if self.validate_result(result):
            self.results.append(result)
            logger.debug(f"Added result: {result.title[:50]}")

    def get_config(self, key: str, default=None):
        """
        Get configuration value.

        Args:
            key: Configuration key
            default: Default value if key not found

        Returns:
            Configuration value
        """
        return self.config.get(key, default)

    async def run(self) -> List[CrawlerResult]:
        """
        Run the crawler and return results.

        Returns:
            List of CrawlerResult objects
        """
        logger.info(f"Starting crawler for source {self.source_id}")

        try:
            results = await self.crawl()
            logger.info(f"Crawl completed. Found {len(results)} reports")
            return results
        except Exception as e:
            logger.error(f"Crawler failed: {e}", exc_info=True)
            raise

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} source={self.source_id}>"
