"""
Carnegie Endowment for International Peace parser.

Carnegie provides RSS feeds for publications.
RSS Feed: https://carnegieendowment.org/feed
"""

from uuid import UUID
from crawler.rss_crawler import RSSCrawler


class CarnegieParser(RSSCrawler):
    """
    Parser for Carnegie Endowment for International Peace.

    Uses RSS feed with content extraction.
    """

    def __init__(self, source_id: UUID):
        """
        Initialize Carnegie parser.

        Args:
            source_id: Source UUID
        """
        # Default configuration for Carnegie
        config = {
            "rss_url": "https://carnegieendowment.org/feed",
            "max_items": 50,
            "extract_full_content": True,
            "content_selector": "div.article-body",
            "delay_seconds": 2,
        }

        super().__init__(source_id, config)

    async def crawl(self):
        """
        Crawl Carnegie RSS feed.

        Returns:
            List of CrawlerResult objects
        """
        return await super().crawl()


def create_parser(source_id: UUID, config: dict = None):
    """
    Create Carnegie parser instance.

    Args:
        source_id: Source UUID
        config: Optional config override

    Returns:
        CarnegieParser instance
    """
    parser = CarnegieParser(source_id)

    if config:
        parser.config.update(config)

    return parser
