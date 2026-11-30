"""
Crawler parser for Stimson Center.
https://www.stimson.org

Stimson uses WordPress with Toolset Views. We use the WP REST API for listing
and extract content from rendered HTML. Listing at /wp-json/wp/v2/posts.
"""

import logging
from typing import Optional

from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler, CrawlerResult
from app.crawler.manager import register_parser
from app.crawler.utils import (
    extract_content,
    extract_text,
    parse_date,
    calculate_word_count,
    detect_article_type,
)

logger = logging.getLogger(__name__)

WP_API_URL = "https://www.stimson.org/wp-json/wp/v2/posts"


@register_parser("stimson")
class StimsonParser(BaseCrawler):
    """Parser for Stimson Center publications via WP REST API."""

    def get_list_urls(self) -> list[str]:
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Fallback detail page parser."""
        soup = BeautifulSoup(html, "html.parser")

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

        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))

        content = None
        for selector in [
            "div.entry-content",
            "div.post-content",
            "article .content-area",
            "div.article-body",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=[],
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            article_type=detect_article_type(url),
            word_count=word_count,
        )

    async def run(self) -> list[CrawlerResult]:
        """Use WP REST API for listing."""
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        per_page = 20

        logger.info(f"[{self.source_name}] Starting WP REST API crawl ({max_pages} pages)")

        async with self._get_client() as client:
            for page in range(1, max_pages + 1):
                try:
                    response = await client.get(
                        WP_API_URL,
                        params={
                            "per_page": per_page,
                            "page": page,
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

                    total_pages = int(response.headers.get("X-WP-TotalPages", max_pages))
                    logger.info(
                        f"[{self.source_name}] API page {page}/{total_pages}: "
                        f"{len(posts)} posts"
                    )

                    if page >= total_pages:
                        break

                except Exception as e:
                    logger.warning(f"[{self.source_name}] API request failed (page {page}): {e}")
                    break

                await self._delay()

        logger.info(f"[{self.source_name}] Crawl complete: {len(results)} reports scraped")
        return results

    def _parse_api_post(self, post: dict) -> Optional[CrawlerResult]:
        """Parse a WP REST API post."""
        title_raw = post.get("title", {}).get("rendered", "")
        if not title_raw:
            return None

        title = BeautifulSoup(title_raw, "html.parser").get_text(strip=True)
        url = post.get("link", "")
        if not url:
            return None

        content_html = post.get("content", {}).get("rendered", "")
        content = None
        if content_html:
            soup = BeautifulSoup(content_html, "html.parser")
            content = extract_content(soup)

        excerpt_html = post.get("excerpt", {}).get("rendered", "")
        summary = None
        if excerpt_html:
            summary = BeautifulSoup(excerpt_html, "html.parser").get_text(strip=True)

        published_at = parse_date(post.get("date_gmt", "") or post.get("date", ""))

        authors = []
        yoast = post.get("yoast_head_json", {}) or {}
        author_name = yoast.get("author", "")
        if author_name:
            authors = [author_name]

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=authors,
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            article_type=detect_article_type(url),
            word_count=word_count,
        )
