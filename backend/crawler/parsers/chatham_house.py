"""
Chatham House (Royal Institute of International Affairs) parser.

Chatham House provides RSS feed for their research and analysis.
RSS Feed: https://www.chathamhouse.org/path/83/feed.xml
"""

from uuid import UUID
from crawler.rss_crawler import RSSCrawler


class ChathamHouseParser(RSSCrawler):
    """
    Parser for Chatham House (UK).

    Uses RSS feed with content extraction.
    """

    def __init__(self, source_id: UUID):
        """
        Initialize Chatham House parser.

        Args:
            source_id: Source UUID
        """
        # Default configuration for Chatham House
        config = {
            "rss_url": "https://www.chathamhouse.org/path/83/feed.xml",
            "max_items": 50,
            "extract_full_content": True,
            "content_selector": "div.article-content, div.field--name-body, div.content-body",
            "delay_seconds": 2,
        }

        super().__init__(source_id, config)

    async def crawl(self):
        """
        Crawl Chatham House RSS feed.

        Returns:
            List of CrawlerResult objects
        """
        return await super().crawl()


def create_parser(source_id: UUID, config: dict = None):
    """
    Create Chatham House parser instance.

    Args:
        source_id: Source UUID
        config: Optional config override

    Returns:
        ChathamHouseParser instance
    """
    parser = ChathamHouseParser(source_id)

    if config:
        parser.config.update(config)

    return parser
