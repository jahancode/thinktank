"""
Brookings Institution parser.

Brookings provides RSS feeds for their research publications.
RSS Feed: https://www.brookings.edu/feed/
"""

from uuid import UUID
from crawler.rss_crawler import RSSCrawler


class BrookingsParser(RSSCrawler):
    """
    Parser for Brookings Institution.

    Uses RSS feed with optional full content extraction.
    """

    def __init__(self, source_id: UUID):
        """
        Initialize Brookings parser.

        Args:
            source_id: Source UUID
        """
        # Default configuration for Brookings
        config = {
            "rss_url": "https://www.brookings.edu/feed/",
            "max_items": 50,
            "extract_full_content": True,
            "content_selector": "div.post-body",
            "delay_seconds": 2,
        }

        super().__init__(source_id, config)

    async def crawl(self):
        """
        Crawl Brookings RSS feed.

        Returns:
            List of CrawlerResult objects
        """
        # Use parent RSS crawler implementation
        return await super().crawl()


# Factory function for easier instantiation
def create_parser(source_id: UUID, config: dict = None):
    """
    Create Brookings parser instance.

    Args:
        source_id: Source UUID
        config: Optional config override

    Returns:
        BrookingsParser instance
    """
    parser = BrookingsParser(source_id)

    # Override config if provided
    if config:
        parser.config.update(config)

    return parser
