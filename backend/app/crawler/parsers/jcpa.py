"""
Crawler parser for Jerusalem Center for Public/Foreign Affairs (JCPA/JCFA).
https://jcpa.org (redirects to https://jcfa.org)

JCFA uses WordPress with Elementor and Co-Authors Plus plugin.
WP REST API is fully accessible at jcfa.org.
"""

import logging
from typing import Optional

from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler, CrawlerResult
from app.crawler.manager import register_parser
from app.crawler.utils import (
    extract_text,
    extract_content,
    parse_date,
    calculate_word_count,
    detect_article_type,
)

logger = logging.getLogger(__name__)

# jcpa.org redirects to jcfa.org
WP_API_URL = "https://jcfa.org/wp-json/wp/v2/posts"


@register_parser("jcpa")
class JCPAParser(BaseCrawler):
    """Parser for JCPA/JCFA publications via WP REST API."""

    def get_list_urls(self) -> list[str]:
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a JCFA article detail page (fallback)."""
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

        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))

        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        content = None
        for selector in [
            "div.entry-content",
            "div.elementor-widget-theme-post-content",
            "article .post-content",
            "main article",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        authors = []
        author_els = soup.select(
            "a[href*='/researcher/'], a[href*='/author/'], span.author-name"
        )
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors and len(name) > 2:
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
            article_type=detect_article_type(url),
            word_count=word_count,
        )

    async def run(self) -> list[CrawlerResult]:
        """Use WP REST API to fetch JCFA articles."""
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        per_page = 20

        logger.info(f"[{self.source_name}] Starting JCPA/JCFA WP API crawl ({max_pages} pages)")

        async with self._get_client() as client:
            for page in range(1, max_pages + 1):
                try:
                    response = await client.get(
                        WP_API_URL,
                        params={
                            "per_page": per_page,
                            "page": page,
                            "_embed": "1",
                        },
                    )
                    if response.status_code in (401, 403):
                        logger.warning(f"[{self.source_name}] API returned {response.status_code}")
                        break
                    response.raise_for_status()
                    posts = response.json()
                    if not posts:
                        break

                    for post in posts:
                        result = self._parse_wp_post(post)
                        if result:
                            results.append(result)

                    logger.info(f"[{self.source_name}] API page {page}: {len(posts)} posts")

                except Exception as e:
                    logger.warning(f"[{self.source_name}] API request failed (page {page}): {e}")
                    break

                await self._delay()

        logger.info(f"[{self.source_name}] Crawl complete: {len(results)} reports scraped")
        return results

    def _parse_wp_post(self, post: dict) -> Optional[CrawlerResult]:
        """Parse a WP REST API post into CrawlerResult."""
        title_html = post.get("title", {}).get("rendered", "")
        title = BeautifulSoup(title_html, "html.parser").get_text(strip=True) if title_html else ""
        if not title:
            return None

        url = post.get("link", "")
        if not url:
            return None

        content_html = post.get("content", {}).get("rendered", "")
        content = None
        if content_html:
            content = extract_content(BeautifulSoup(content_html, "html.parser"))

        excerpt_html = post.get("excerpt", {}).get("rendered", "")
        summary = None
        if excerpt_html:
            summary = BeautifulSoup(excerpt_html, "html.parser").get_text(strip=True)

        published_at = parse_date(post.get("date", ""))

        authors = []
        embedded = post.get("_embedded", {})
        for author in (embedded.get("author") or []):
            name = author.get("name", "")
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
            article_type=detect_article_type(url),
            word_count=word_count,
        )
