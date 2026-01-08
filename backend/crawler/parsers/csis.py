"""
Center for Strategic and International Studies (CSIS) parser.

CSIS publications can be scraped from their publications page.
"""

from uuid import UUID
from crawler.html_crawler import HTMLCrawler


class CSISParser(HTMLCrawler):
    """
    Parser for Center for Strategic and International Studies.

    Uses HTML scraping for publications listing.
    """

    def __init__(self, source_id: UUID):
        """
        Initialize CSIS parser.

        Args:
            source_id: Source UUID
        """
        # Default configuration for CSIS
        config = {
            "start_url": "https://www.csis.org/analysis",
            "list_selector": "div.publication-item, article.article-teaser",
            "title_selector": "h3.title a, h2 a",
            "summary_selector": "div.summary, p.teaser",
            "author_selector": "span.author, div.authors a",
            "date_selector": "span.date, time",
            "date_format": "%B %d, %Y",
            "content_selector": "div.article-body, div.body-content",
            "extract_full_content": True,
            "max_pages": 5,
            "delay_seconds": 3,
            "pagination": {
                "type": "url",
                "url_pattern": "?page={page}"
            }
        }

        super().__init__(source_id, config)

    async def crawl(self):
        """
        Crawl CSIS publications.

        Returns:
            List of CrawlerResult objects
        """
        return await super().crawl()


def create_parser(source_id: UUID, config: dict = None):
    """
    Create CSIS parser instance.

    Args:
        source_id: Source UUID
        config: Optional config override

    Returns:
        CSISParser instance
    """
    parser = CSISParser(source_id)

    if config:
        parser.config.update(config)

    return parser
