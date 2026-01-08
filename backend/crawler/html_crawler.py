"""
HTML-based crawler for think tanks without RSS feeds.
Uses BeautifulSoup for parsing HTML pages.
"""

import httpx
from datetime import datetime
from typing import List, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import asyncio

from crawler.base_crawler import BaseCrawler, CrawlerResult
from app.utils.logger import logger


class HTMLCrawler(BaseCrawler):
    """
    HTML scraping crawler for think tanks without RSS feeds.

    Uses CSS selectors to extract publication data from HTML pages.
    """

    async def crawl(self) -> List[CrawlerResult]:
        """
        Crawl website using HTML scraping.

        Returns:
            List of CrawlerResult objects
        """
        start_url = self.get_config("start_url")
        if not start_url:
            logger.error("No start URL configured")
            return []

        max_pages = self.get_config("max_pages", 5)
        delay_seconds = self.get_config("delay_seconds", 2)

        logger.info(f"Starting HTML crawl from: {start_url}")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Crawl first page
                await self.crawl_page(client, start_url)

                # Handle pagination if configured
                pagination_config = self.get_config("pagination", {})
                if pagination_config:
                    await self.handle_pagination(
                        client,
                        start_url,
                        pagination_config,
                        max_pages,
                        delay_seconds
                    )

            return self.results

        except Exception as e:
            logger.error(f"HTML crawl failed: {e}", exc_info=True)
            return []

    async def crawl_page(self, client: httpx.AsyncClient, url: str) -> None:
        """
        Crawl a single page and extract publications.

        Args:
            client: HTTP client
            url: Page URL to crawl
        """
        logger.info(f"Crawling page: {url}")

        try:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")

            # Extract publications from page
            list_selector = self.get_config("list_selector")
            if not list_selector:
                logger.error("No list_selector configured")
                return

            items = soup.select(list_selector)
            logger.info(f"Found {len(items)} items on page")

            for item in items:
                try:
                    result = await self.parse_item(item, url)
                    if result:
                        self.add_result(result)
                except Exception as e:
                    logger.warning(f"Failed to parse item: {e}")
                    continue

        except Exception as e:
            logger.error(f"Failed to crawl page {url}: {e}")

    async def parse_item(self, item, base_url: str) -> Optional[CrawlerResult]:
        """
        Parse a single publication item from HTML.

        Args:
            item: BeautifulSoup element
            base_url: Base URL for resolving relative links

        Returns:
            CrawlerResult or None
        """
        # Extract title
        title_selector = self.get_config("title_selector")
        title_elem = item.select_one(title_selector) if title_selector else None

        if not title_elem:
            return None

        title = title_elem.get_text(strip=True)

        # Extract URL
        url = None
        if title_elem.name == "a":
            url = title_elem.get("href")
        else:
            link_elem = title_elem.find("a")
            if link_elem:
                url = link_elem.get("href")

        if not url:
            return None

        # Resolve relative URLs
        url = urljoin(base_url, url)

        # Extract summary
        summary = None
        summary_selector = self.get_config("summary_selector")
        if summary_selector:
            summary_elem = item.select_one(summary_selector)
            if summary_elem:
                summary = summary_elem.get_text(strip=True)

        # Extract authors
        authors = []
        author_selector = self.get_config("author_selector")
        if author_selector:
            author_elems = item.select(author_selector)
            authors = [elem.get_text(strip=True) for elem in author_elems]

        # Extract published date
        published_at = None
        date_selector = self.get_config("date_selector")
        if date_selector:
            date_elem = item.select_one(date_selector)
            if date_elem:
                date_text = date_elem.get_text(strip=True)
                published_at = self.parse_date(date_text)

        # Optionally extract full content
        content = None
        extract_full_content = self.get_config("extract_full_content", False)
        if extract_full_content:
            content = await self.extract_content(url)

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

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url)
                response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Find content using selector
            content_elem = soup.select_one(content_selector)
            if content_elem:
                # Remove unwanted elements
                for elem in content_elem.select("script, style, nav, footer"):
                    elem.decompose()

                # Extract text
                text = content_elem.get_text(separator="\n", strip=True)
                return text

            return None

        except Exception as e:
            logger.warning(f"Failed to extract content from {url}: {e}")
            return None

    async def handle_pagination(
        self,
        client: httpx.AsyncClient,
        start_url: str,
        pagination_config: dict,
        max_pages: int,
        delay_seconds: int
    ) -> None:
        """
        Handle pagination to crawl multiple pages.

        Args:
            client: HTTP client
            start_url: Starting URL
            pagination_config: Pagination configuration
            max_pages: Maximum pages to crawl
            delay_seconds: Delay between requests
        """
        pagination_type = pagination_config.get("type", "url")

        if pagination_type == "url":
            # URL-based pagination (e.g., ?page=2)
            url_pattern = pagination_config.get("url_pattern", "?page={page}")
            for page_num in range(2, max_pages + 1):
                await asyncio.sleep(delay_seconds)

                # Construct next page URL
                if "{page}" in url_pattern:
                    next_url = start_url + url_pattern.format(page=page_num)
                else:
                    next_url = start_url + url_pattern + str(page_num)

                await self.crawl_page(client, next_url)

        # TODO: Implement click-based and scroll-based pagination
        # These would require Playwright for JavaScript rendering

    def parse_date(self, date_text: str) -> Optional[datetime]:
        """
        Parse date string to datetime.

        Args:
            date_text: Date string to parse

        Returns:
            Parsed datetime or None
        """
        date_format = self.get_config("date_format", "%B %d, %Y")

        try:
            # Try configured format
            return datetime.strptime(date_text.strip(), date_format)
        except:
            pass

        # Try common formats
        common_formats = [
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%m/%d/%Y",
            "%B %d, %Y",
            "%d %B %Y",
            "%Y-%m-%dT%H:%M:%S",
        ]

        for fmt in common_formats:
            try:
                return datetime.strptime(date_text.strip(), fmt)
            except:
                continue

        logger.warning(f"Failed to parse date: {date_text}")
        return None
