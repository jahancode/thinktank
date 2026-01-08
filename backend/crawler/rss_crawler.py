"""
RSS-based crawler for think tanks with RSS feeds.
"""

import asyncio
import feedparser
import httpx
from datetime import datetime
from typing import List, Optional
from bs4 import BeautifulSoup

from crawler.base_crawler import BaseCrawler, CrawlerResult
from app.utils.logger import logger


# Default headers to appear as a legitimate browser/bot
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 ThinkTankBot/1.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
}


class RSSCrawler(BaseCrawler):
    """
    RSS feed crawler for think tanks.

    This is the easiest crawler type as it relies on structured RSS feeds.
    Many think tanks provide RSS feeds with publication metadata.
    """

    def get_headers(self) -> dict:
        """
        Get HTTP headers for requests.

        Returns:
            Headers dictionary
        """
        headers = DEFAULT_HEADERS.copy()
        custom_headers = self.get_config("headers", {})
        headers.update(custom_headers)
        return headers

    async def crawl(self) -> List[CrawlerResult]:
        """
        Crawl RSS feed and extract publications.

        Returns:
            List of CrawlerResult objects
        """
        rss_url = self.get_config("rss_url")
        if not rss_url:
            logger.error("No RSS URL configured")
            return []

        max_items = self.get_config("max_items", 50)
        headers = self.get_headers()

        logger.info(f"Fetching RSS feed: {rss_url}")

        try:
            # Fetch RSS feed with headers
            async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
                response = await client.get(rss_url)
                response.raise_for_status()

            # Parse feed
            feed = feedparser.parse(response.text)

            if not feed.entries:
                logger.warning("No entries found in RSS feed")
                return []

            logger.info(f"Found {len(feed.entries)} entries in feed")

            # Process entries with delay between content extraction
            delay_seconds = self.get_config("delay_seconds", 2)

            for i, entry in enumerate(feed.entries[:max_items]):
                try:
                    result = await self.parse_entry(entry)
                    if result:
                        self.add_result(result)

                    # Add delay between requests to be respectful
                    # Only delay if we're extracting full content and not on last item
                    if self.get_config("extract_full_content", False) and i < min(len(feed.entries), max_items) - 1:
                        await asyncio.sleep(delay_seconds)

                except Exception as e:
                    logger.warning(f"Failed to parse entry: {e}")
                    continue

            return self.results

        except Exception as e:
            logger.error(f"Failed to fetch RSS feed: {e}", exc_info=True)
            return []

    async def parse_entry(self, entry) -> Optional[CrawlerResult]:
        """
        Parse a single RSS feed entry.

        Args:
            entry: feedparser entry object

        Returns:
            CrawlerResult or None
        """
        # Extract title
        title = entry.get("title", "").strip()
        if not title:
            return None

        # Extract URL
        url = entry.get("link", "").strip()
        if not url:
            return None

        # Extract summary/description
        summary = None
        if "summary" in entry:
            summary = self.clean_html(entry.summary)
        elif "description" in entry:
            summary = self.clean_html(entry.description)

        # Extract authors
        authors = []
        if "authors" in entry:
            authors = [author.get("name", "") for author in entry.authors]
        elif "author" in entry:
            authors = [entry.author]

        # Extract published date
        published_at = None
        if "published_parsed" in entry and entry.published_parsed:
            try:
                published_at = datetime(*entry.published_parsed[:6])
            except:
                pass

        # Optionally extract full content
        content = None
        extract_full_content = self.get_config("extract_full_content", False)
        if extract_full_content:
            content = await self.extract_content(url)

        # Determine content type
        content_type = "full" if content else "summary"

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=authors,
            published_at=published_at,
            content_type=content_type,
        )

    async def extract_content(self, url: str) -> Optional[str]:
        """
        Extract full article content from URL.

        Args:
            url: Article URL

        Returns:
            Extracted content text
        """
        content_selector = self.get_config("content_selector")
        if not content_selector:
            return None

        headers = self.get_headers()

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=headers, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Remove script, style, and nav elements that might interfere
            for elem in soup.select("script, style, nav, header, footer, aside, .sidebar, .advertisement"):
                elem.decompose()

            # Support multiple selectors (comma-separated in CSS)
            # Try each selector and use the first one that matches
            selectors = [s.strip() for s in content_selector.split(",")]
            content_elem = None

            for selector in selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    break

            if content_elem:
                # Extract text and clean up
                text = content_elem.get_text(separator="\n", strip=True)
                # Remove excessive whitespace
                lines = [line.strip() for line in text.split("\n") if line.strip()]
                return "\n\n".join(lines)

            logger.warning(f"Content element not found for selectors: {content_selector}")
            return None

        except Exception as e:
            logger.warning(f"Failed to extract content from {url}: {e}")
            return None

    async def extract_authors_from_page(self, soup: BeautifulSoup) -> List[str]:
        """
        Extract authors from the article page.

        Args:
            soup: BeautifulSoup object of the page

        Returns:
            List of author names
        """
        author_selector = self.get_config("author_selector")
        if not author_selector:
            return []

        authors = []
        selectors = [s.strip() for s in author_selector.split(",")]

        for selector in selectors:
            author_elems = soup.select(selector)
            if author_elems:
                for elem in author_elems:
                    name = elem.get_text(strip=True)
                    if name and name not in authors:
                        authors.append(name)
                break

        return authors

    async def extract_summary_from_page(self, soup: BeautifulSoup) -> Optional[str]:
        """
        Extract summary/abstract from the article page.

        Args:
            soup: BeautifulSoup object of the page

        Returns:
            Summary text
        """
        summary_selector = self.get_config("summary_selector")
        if not summary_selector:
            return None

        selectors = [s.strip() for s in summary_selector.split(",")]

        for selector in selectors:
            summary_elem = soup.select_one(selector)
            if summary_elem:
                return summary_elem.get_text(strip=True)

        return None

    def clean_html(self, html_text: str) -> str:
        """
        Clean HTML tags from text.

        Args:
            html_text: HTML text to clean

        Returns:
            Cleaned text
        """
        if not html_text:
            return ""

        soup = BeautifulSoup(html_text, "html.parser")
        text = soup.get_text(separator=" ", strip=True)
        return text
