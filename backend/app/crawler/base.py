"""
Base crawler abstract class for think tank publication scraping.

All source-specific parsers extend BaseCrawler and implement
parse_list_page() and parse_detail_page().
"""

import asyncio
import logging
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class CrawlerResult:
    """Structured result from crawling a single publication."""

    title: str
    url: str
    content: Optional[str] = None
    summary: Optional[str] = None
    authors: list[str] = field(default_factory=list)
    published_at: Optional[datetime] = None
    content_type: str = "full"
    article_type: str = "article"
    word_count: Optional[int] = None


# Rotating User-Agent strings
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_2) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]


class BaseCrawler(ABC):
    """
    Abstract base class for think tank crawlers.

    Provides HTTP client setup, delay logic, and the crawl orchestration loop.
    Subclasses implement the parsing logic for each specific source.
    """

    def __init__(self, source_name: str, base_url: str, crawler_config: dict):
        self.source_name = source_name
        self.base_url = base_url
        self.config = crawler_config
        self.delay_min = crawler_config.get("delay_seconds", settings.crawler_delay_min)
        self.delay_max = self.delay_min + 3
        self.max_pages = crawler_config.get("pagination", {}).get("max_pages", 3)

    def _get_client(self) -> httpx.AsyncClient:
        """Create an HTTP client with realistic headers."""
        return httpx.AsyncClient(
            headers={
                "User-Agent": random.choice(USER_AGENTS),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                **self.config.get("custom_headers", {}),
            },
            timeout=httpx.Timeout(settings.crawler_timeout_seconds),
            follow_redirects=True,
        )

    async def _delay(self) -> None:
        """Random delay between requests to respect rate limits."""
        delay = random.uniform(self.delay_min, self.delay_max)
        await asyncio.sleep(delay)

    async def _fetch_page(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        """Fetch a page and return its HTML content."""
        try:
            response = await client.get(url)
            response.raise_for_status()
            return response.text
        except httpx.HTTPStatusError as e:
            logger.warning(f"[{self.source_name}] HTTP {e.response.status_code} for {url}")
            return None
        except httpx.RequestError as e:
            logger.warning(f"[{self.source_name}] Request error for {url}: {e}")
            return None

    @abstractmethod
    def get_list_urls(self) -> list[str]:
        """Return URLs to scrape for publication listings."""
        ...

    @abstractmethod
    def parse_list_page(self, html: str) -> list[dict]:
        """
        Parse a listing page and extract publication entries.

        Returns a list of dicts with at least {'url': ..., 'title': ...}.
        May also include 'summary', 'authors', 'published_at'.
        """
        ...

    @abstractmethod
    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """
        Parse a detail page and return a structured CrawlerResult.

        Returns None if the page cannot be parsed.
        """
        ...

    async def run(self) -> list[CrawlerResult]:
        """
        Execute the full crawl pipeline:
        1. Fetch listing pages
        2. Extract publication URLs
        3. Fetch and parse detail pages
        4. Return structured results
        """
        results: list[CrawlerResult] = []
        list_urls = self.get_list_urls()

        logger.info(f"[{self.source_name}] Starting crawl with {len(list_urls)} list page(s)")

        async with self._get_client() as client:
            # Phase 1: Collect publication entries from listing pages
            entries: list[dict] = []
            for list_url in list_urls:
                html = await self._fetch_page(client, list_url)
                if html:
                    page_entries = self.parse_list_page(html)
                    entries.extend(page_entries)
                    logger.info(
                        f"[{self.source_name}] Found {len(page_entries)} entries on {list_url}"
                    )
                await self._delay()

            logger.info(f"[{self.source_name}] Total entries found: {len(entries)}")

            # Deduplicate by URL
            seen_urls = set()
            unique_entries = []
            for entry in entries:
                url = entry.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    unique_entries.append(entry)

            # Phase 2: Fetch detail pages
            for entry in unique_entries:
                url = entry.get("url", "")
                if not url:
                    continue

                html = await self._fetch_page(client, url)
                if html:
                    result = self.parse_detail_page(html, url)
                    if result:
                        # Fill in metadata from list page if detail didn't provide it
                        if not result.authors and entry.get("authors"):
                            result.authors = entry["authors"]
                        if not result.published_at and entry.get("published_at"):
                            result.published_at = entry["published_at"]
                        if not result.summary and entry.get("summary"):
                            result.summary = entry["summary"]

                        results.append(result)
                await self._delay()

        logger.info(f"[{self.source_name}] Crawl complete: {len(results)} reports scraped")
        return results
