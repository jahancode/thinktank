"""
European Council on Foreign Relations (ECFR) parser.

ECFR provides multiple RSS feeds:
- Publications (long-form): ecfr.eu/feed/?post_type=publication
- Articles/Commentary (short-form): ecfr.eu/feed/?post_type=post
- All content: ecfr.eu/feed/
"""

from uuid import UUID
from typing import List
from crawler.base_crawler import CrawlerResult
from crawler.rss_crawler import RSSCrawler
from app.utils.logger import logger


class ECFRParser(RSSCrawler):
    """
    Parser for European Council on Foreign Relations.

    Crawls both publications (long-form research) and articles (commentary).
    """

    def __init__(self, source_id: UUID):
        """
        Initialize ECFR parser.

        Args:
            source_id: Source UUID
        """
        # Default configuration for ECFR
        # We'll crawl publications feed by default
        config = {
            "rss_url": "https://ecfr.eu/feed/?post_type=publication",
            "max_items": 50,
            "extract_full_content": True,
            "content_selector": "div.article-content, div.publication-content, article.post-content",
            "delay_seconds": 2,
            # Additional feeds to crawl
            "additional_feeds": [
                "https://ecfr.eu/feed/?post_type=post"  # Articles/Commentary
            ],
        }

        super().__init__(source_id, config)

    async def crawl(self) -> List[CrawlerResult]:
        """
        Crawl ECFR RSS feeds.

        Crawls both publications and articles feeds.

        Returns:
            List of CrawlerResult objects
        """
        logger.info("Crawling ECFR publications feed")

        # Crawl main feed (publications)
        results = await super().crawl()

        # Crawl additional feeds (articles/commentary)
        additional_feeds = self.get_config("additional_feeds", [])
        for feed_url in additional_feeds:
            logger.info(f"Crawling ECFR additional feed: {feed_url}")

            # Temporarily change RSS URL
            original_url = self.config["rss_url"]
            self.config["rss_url"] = feed_url

            # Crawl the feed
            additional_results = await super().crawl()
            results.extend(additional_results)

            # Restore original URL
            self.config["rss_url"] = original_url

            logger.info(f"Found {len(additional_results)} items in additional feed")

        logger.info(f"Total ECFR results: {len(results)}")
        return results


def create_parser(source_id: UUID, config: dict = None):
    """
    Create ECFR parser instance.

    Args:
        source_id: Source UUID
        config: Optional config override

    Returns:
        ECFRParser instance
    """
    parser = ECFRParser(source_id)

    if config:
        parser.config.update(config)

    return parser
