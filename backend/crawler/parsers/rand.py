"""
RAND Corporation parser.

RAND uses HTML-based listing pages since their RSS feed is no longer active.
Publications page: https://www.rand.org/pubs.html

RAND's website structure (as of 2026):
- List items: li elements containing links to publications
- Title: h3 heading inside each item
- Summary: paragraph after the heading
- Date: paragraph with date format "Jan 7, 2026"
- Content: main article or .body-text
"""

from uuid import UUID
from typing import List, Optional
from datetime import datetime
import asyncio
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from crawler.base_crawler import BaseCrawler, CrawlerResult
from app.utils.logger import logger


class RANDParser(BaseCrawler):
    """
    Parser for RAND Corporation.

    Uses HTML scraping of their publications page.
    RAND publishes research reports, commentaries, and policy briefs.
    """

    DEFAULT_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Referer": "https://www.rand.org/",
    }

    def __init__(self, source_id: UUID):
        """
        Initialize RAND parser.

        Args:
            source_id: Source UUID
        """
        # Configuration for RAND Corporation
        config = {
            # Start URL for publications
            "start_url": "https://www.rand.org/pubs.html",

            # Max items to process per crawl
            "max_items": 30,

            # Max pages to crawl
            "max_pages": 3,

            # Content selector for full article extraction
            "content_selector": "main article, div.body-text, article.product-page, div.product-main",

            # Delay between requests (seconds) - be respectful
            "delay_seconds": 3,
        }

        super().__init__(source_id, config)

    async def crawl(self) -> List[CrawlerResult]:
        """
        Crawl RAND publications page.

        Returns:
            List of CrawlerResult objects
        """
        start_url = self.get_config("start_url")
        max_items = self.get_config("max_items", 30)
        max_pages = self.get_config("max_pages", 3)
        delay_seconds = self.get_config("delay_seconds", 3)

        logger.info(f"Starting RAND crawl from: {start_url}")

        try:
            async with httpx.AsyncClient(
                timeout=30.0,
                headers=self.DEFAULT_HEADERS,
                follow_redirects=True
            ) as client:
                # Crawl publication listing pages
                for page_num in range(max_pages):
                    if len(self.results) >= max_items:
                        logger.info(f"Reached max items limit ({max_items})")
                        break

                    if page_num == 0:
                        page_url = start_url
                    else:
                        # RAND uses start parameter for pagination
                        page_url = f"{start_url}?start={page_num * 12}"

                    logger.info(f"Crawling page {page_num + 1}: {page_url}")

                    items_found = await self.crawl_list_page(client, page_url, max_items - len(self.results))

                    if items_found == 0:
                        logger.info("No more items found, stopping pagination")
                        break

                    if page_num < max_pages - 1:
                        await asyncio.sleep(delay_seconds)

            logger.info(f"Crawl completed. Found {len(self.results)} reports")
            return self.results

        except Exception as e:
            logger.error(f"Crawl failed: {e}", exc_info=True)
            return []

    async def crawl_list_page(
        self,
        client: httpx.AsyncClient,
        url: str,
        remaining_limit: int
    ) -> int:
        """
        Crawl a single listing page and extract publications.

        Args:
            client: HTTP client
            url: Page URL
            remaining_limit: Max items to extract

        Returns:
            Number of items found
        """
        delay_seconds = self.get_config("delay_seconds", 3)

        try:
            response = await client.get(url)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Find publication items
            # RAND uses a list structure with links containing the full card info
            items = soup.select("ul li a[href*='/pubs/']")

            if not items:
                # Alternative selector for different page layouts
                items = soup.select("div.pub-listing a, li.publication-item a")

            logger.info(f"Found {len(items)} items on page")

            items_processed = 0
            for item in items[:remaining_limit]:
                try:
                    result = await self.parse_item(item, url, client, delay_seconds)
                    if result:
                        self.add_result(result)
                        items_processed += 1
                except Exception as e:
                    logger.warning(f"Failed to parse item: {e}")
                    continue

            return items_processed

        except Exception as e:
            logger.error(f"Failed to crawl list page {url}: {e}")
            return 0

    async def parse_item(
        self,
        item,
        base_url: str,
        client: httpx.AsyncClient,
        delay_seconds: int
    ) -> Optional[CrawlerResult]:
        """
        Parse a single publication item.

        Args:
            item: BeautifulSoup element (the <a> tag)
            base_url: Base URL for resolving relative links
            client: HTTP client for content extraction
            delay_seconds: Delay between requests

        Returns:
            CrawlerResult or None
        """
        # Extract URL
        href = item.get("href")
        if not href:
            return None

        article_url = urljoin(base_url, href)

        # Skip non-article links
        if "/pubs/" not in article_url:
            return None

        # Extract title from h3 or heading
        title_elem = item.select_one("h3, h2, [class*='heading']")
        if not title_elem:
            # Try getting text from the link itself
            title = item.get_text(strip=True)
            # Clean up - take first substantial text
            lines = [l.strip() for l in title.split('\n') if l.strip()]
            if lines:
                # Skip type labels like "Commentary", "Research"
                for line in lines:
                    if line not in ["Commentary", "Research", "Expert Insights", "Tools", "Media"]:
                        if len(line) > 20:  # Likely a title
                            title = line
                            break
        else:
            title = title_elem.get_text(strip=True)

        if not title or len(title) < 10:
            return None

        # Extract summary
        summary = None
        paragraphs = item.select("p")
        for p in paragraphs:
            text = p.get_text(strip=True)
            # Skip short text (dates, categories)
            if len(text) > 50:
                summary = text
                break

        # Extract date
        published_at = None
        for p in paragraphs:
            text = p.get_text(strip=True)
            published_at = self.parse_date(text)
            if published_at:
                break

        # Extract full content from article page
        content = None
        await asyncio.sleep(delay_seconds)
        content = await self.extract_content(client, article_url)

        # Extract authors from article page (done during content extraction)
        authors = await self.extract_authors(client, article_url)

        content_type = "full" if content else "summary"

        return CrawlerResult(
            title=title,
            url=article_url,
            content=content,
            summary=summary,
            authors=authors,
            published_at=published_at,
            content_type=content_type,
        )

    async def extract_content(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        """
        Extract full article content from URL.

        Args:
            client: HTTP client
            url: Article URL

        Returns:
            Extracted content text
        """
        content_selector = self.get_config("content_selector")

        try:
            response = await client.get(url)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Try multiple selectors
            selectors = content_selector.split(", ")
            content_elem = None
            for selector in selectors:
                content_elem = soup.select_one(selector.strip())
                if content_elem:
                    break

            if content_elem:
                # Remove unwanted elements
                for elem in content_elem.select("script, style, nav, footer, aside"):
                    elem.decompose()

                # Extract text
                text = content_elem.get_text(separator="\n", strip=True)
                return text

            return None

        except Exception as e:
            logger.warning(f"Failed to extract content from {url}: {e}")
            return None

    async def extract_authors(self, client: httpx.AsyncClient, url: str) -> List[str]:
        """
        Extract authors from article page.

        Args:
            client: HTTP client
            url: Article URL

        Returns:
            List of author names
        """
        try:
            response = await client.get(url)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Try various author selectors
            author_selectors = [
                ".author-name a",
                ".authors a",
                "a.author-link",
                ".byline a",
                "span.author",
            ]

            for selector in author_selectors:
                authors = soup.select(selector)
                if authors:
                    return [a.get_text(strip=True) for a in authors]

            return []

        except Exception as e:
            logger.debug(f"Failed to extract authors from {url}: {e}")
            return []

    def parse_date(self, date_text: str) -> Optional[datetime]:
        """
        Parse date string to datetime.

        Args:
            date_text: Date string to parse (e.g., "Jan 7, 2026")

        Returns:
            Parsed datetime or None
        """
        if not date_text or len(date_text) < 6:
            return None

        # Common date formats used by RAND
        formats = [
            "%b %d, %Y",      # Jan 7, 2026
            "%B %d, %Y",      # January 7, 2026
            "%Y-%m-%d",       # 2026-01-07
            "%d %B %Y",       # 7 January 2026
            "%d %b %Y",       # 7 Jan 2026
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_text.strip(), fmt)
            except ValueError:
                continue

        return None


def create_parser(source_id: UUID, config: dict = None) -> RANDParser:
    """
    Create RAND parser instance.

    Args:
        source_id: Source UUID
        config: Optional config override

    Returns:
        RANDParser instance
    """
    parser = RANDParser(source_id)

    if config:
        parser.config.update(config)

    return parser


# Registry entry for dynamic loading
PARSER_INFO = {
    "name": "RAND Corporation",
    "slug": "rand",
    "parser_class": RANDParser,
    "create_parser": create_parser,
}
