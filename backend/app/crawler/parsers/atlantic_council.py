"""
Crawler parser for Atlantic Council.
https://www.atlanticcouncil.org

Atlantic Council is built on WordPress and exposes a REST API at
/wp-json/wp/v2/posts with full article content, so we query the API
directly rather than scraping HTML.
"""

import logging
import re
from typing import Optional

from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler, CrawlerResult
from app.crawler.manager import register_parser
from app.crawler.utils import (
    extract_content,
    extract_text,
    normalize_url,
    parse_date,
    calculate_word_count,
)

logger = logging.getLogger(__name__)

WP_API_URL = "https://www.atlanticcouncil.org/wp-json/wp/v2/posts"

# Key category IDs for analysis/research content
DEFAULT_CATEGORIES = "724,2523,2522,730"  # New Atlanticist, Issue Briefs, Commentary, MENASource


@register_parser("atlantic-council")
class AtlanticCouncilParser(BaseCrawler):
    """Parser for Atlantic Council publications via WordPress REST API."""

    def get_list_urls(self) -> list[str]:
        """Not used - we use WordPress REST API instead."""
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        """Not used - we use WordPress REST API instead."""
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse an Atlantic Council article detail page (fallback)."""
        soup = BeautifulSoup(html, "html.parser")

        # Title from og:title or h1
        title = None
        og_title = soup.find("meta", property="og:title")
        if og_title:
            title = og_title.get("content", "")
        if not title:
            h1 = soup.select_one("h1")
            if h1:
                title = extract_text(h1)
        if not title:
            return None

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Date from article:published_time
        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))

        # Content - try entry-content (requires JS, may be empty)
        content = None
        content_el = soup.select_one("div.entry-content, article .post-content")
        if content_el:
            content = extract_content(content_el)

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=[],
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            word_count=word_count,
        )

    async def run(self) -> list[CrawlerResult]:
        """
        Override run() to use WordPress REST API for listing.
        The API returns full HTML content, so we don't need to visit detail pages.
        """
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        per_page = 20
        categories = self.config.get("categories", DEFAULT_CATEGORIES)

        logger.info(
            f"[{self.source_name}] Starting WP REST API crawl ({max_pages} pages)"
        )

        async with self._get_client() as client:
            for page in range(1, max_pages + 1):
                try:
                    response = await client.get(
                        WP_API_URL,
                        params={
                            "per_page": per_page,
                            "page": page,
                            "categories": categories,
                            "orderby": "date",
                            "order": "desc",
                        },
                    )
                    response.raise_for_status()
                    posts = response.json()

                    if not posts:
                        break

                    for post in posts:
                        result = self._parse_api_post(post)
                        if result:
                            results.append(result)

                    total_pages = int(
                        response.headers.get("X-WP-TotalPages", max_pages)
                    )
                    logger.info(
                        f"[{self.source_name}] API page {page}/{total_pages}: "
                        f"{len(posts)} posts"
                    )

                    if page >= total_pages:
                        break

                except Exception as e:
                    logger.warning(
                        f"[{self.source_name}] API request failed (page {page}): {e}"
                    )
                    break

                await self._delay()

        logger.info(
            f"[{self.source_name}] Crawl complete: {len(results)} reports scraped"
        )
        return results

    def _parse_api_post(self, post: dict) -> Optional[CrawlerResult]:
        """Parse a single WordPress REST API post object into a CrawlerResult."""
        title_raw = post.get("title", {}).get("rendered", "")
        if not title_raw:
            return None

        # Decode HTML entities in title
        title = BeautifulSoup(title_raw, "html.parser").get_text(strip=True)
        url = post.get("link", "")
        if not url:
            return None

        # Extract content from rendered HTML
        content_html = post.get("content", {}).get("rendered", "")
        content = None
        if content_html:
            soup = BeautifulSoup(content_html, "html.parser")
            content = extract_content(soup)

        # Summary from excerpt
        excerpt_html = post.get("excerpt", {}).get("rendered", "")
        summary = None
        if excerpt_html:
            summary = BeautifulSoup(excerpt_html, "html.parser").get_text(strip=True)

        # Date
        published_at = parse_date(post.get("date_gmt", "") or post.get("date", ""))

        # Author from ACF field
        authors = []
        acf = post.get("acf", {}) or {}
        author_alias = acf.get("author_alias", "")
        if author_alias:
            # May contain multiple authors separated by "and" or ","
            for name in re.split(r"\s+and\s+|,\s*", author_alias):
                name = name.strip()
                if name:
                    authors.append(name)

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=authors,
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            word_count=word_count,
        )
