"""
Crawler parser for Foundation for Defense of Democracies (FDD).
https://www.fdd.org/

FDD runs on WordPress. The listing page uses Vue.js but has a <noscript>
fallback with links. We use the WP REST API for listing (returns full content)
and fall back to HTML detail page scraping if needed.
"""

import json
import logging
import re
from typing import Optional

from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler, CrawlerResult
from app.crawler.manager import register_parser
from app.crawler.utils import (
    extract_text,
    extract_content,
    normalize_url,
    parse_date,
    calculate_word_count,
    detect_article_type,
)

logger = logging.getLogger(__name__)

# WP REST API category ID for Analysis
FDD_ANALYSIS_CATEGORY = 37


@register_parser("fdd")
class FDDParser(BaseCrawler):
    """Parser for FDD analysis and publications via WP REST API."""

    def __init__(self, source_name: str, base_url: str, crawler_config: dict):
        # Inject Sec-Fetch headers to pass Cloudflare
        crawler_config.setdefault("custom_headers", {}).update({
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
        })
        super().__init__(source_name, base_url, crawler_config)

    def get_list_urls(self) -> list[str]:
        """WP REST API pagination URLs."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        per_page = self.config.get("per_page", 20)
        urls = []
        for page in range(1, max_pages + 1):
            urls.append(
                f"{self.base_url}/wp-json/wp/v2/posts"
                f"?categories={FDD_ANALYSIS_CATEGORY}"
                f"&per_page={per_page}&page={page}&orderby=date&order=desc"
            )
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Parse WP REST API JSON response as listing entries."""
        try:
            posts = json.loads(html)
        except (json.JSONDecodeError, TypeError):
            logger.warning("[fdd] Failed to parse API response as JSON, trying HTML fallback")
            return self._parse_list_html(html)

        if not isinstance(posts, list):
            return []

        entries = []
        for post in posts:
            entry = self._parse_api_post(post)
            if entry:
                entries.append(entry)
        return entries

    def _parse_api_post(self, post: dict) -> Optional[dict]:
        """Parse a single WP REST API post object into a listing entry."""
        title = post.get("title", {}).get("rendered", "")
        url = post.get("link", "")
        if not title or not url:
            return None

        # Clean HTML entities from title
        title = BeautifulSoup(title, "html.parser").get_text()

        # Date
        published_at = parse_date(post.get("date", ""))

        # Excerpt (strip HTML tags)
        excerpt_html = post.get("excerpt", {}).get("rendered", "")
        summary = BeautifulSoup(excerpt_html, "html.parser").get_text(strip=True) if excerpt_html else None

        # Full content from API (strip HTML to markdown-like text)
        content_html = post.get("content", {}).get("rendered", "")
        content = None
        if content_html:
            content = self._html_to_text(content_html)

        # Authors from yoast metadata
        authors = []
        yoast = post.get("yoast_head_json", {})
        author_str = yoast.get("author", "")
        if author_str:
            for name in re.split(r",\s*|\s+and\s+", author_str):
                name = name.strip()
                if name:
                    authors.append(name)

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "content": content,
            "authors": authors,
            "published_at": published_at,
            "has_full_content": bool(content and len(content) > 200),
        }

    def _parse_list_html(self, html: str) -> list[dict]:
        """Fallback: parse noscript HTML listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []
        noscript = soup.select_one("noscript .noscript-posts")
        if not noscript:
            return entries

        for link in noscript.select("a[href]"):
            title_el = link.select_one("span.post-title")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            url = link.get("href", "")
            if not title or not url:
                continue

            summary = None
            excerpt_el = link.select_one("span.post-excerpt")
            if excerpt_el:
                summary = excerpt_el.get_text(strip=True)

            published_at = None
            time_el = link.select_one("time[datetime]")
            if time_el:
                published_at = parse_date(time_el.get("datetime", ""))

            entries.append({
                "url": normalize_url(url, self.base_url),
                "title": title,
                "summary": summary,
                "published_at": published_at,
            })

        return entries

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse an FDD article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_el = soup.select_one("div.post-header h1.header-reversed")
        if not title_el:
            title_el = soup.select_one("div.mobile-header-wrap h4.title")
        if not title_el:
            title_el = soup.select_one("h1")
        title = extract_text(title_el)
        if not title:
            return None

        # Content from section.paragraph_block
        content = None
        content_el = soup.select_one("section.paragraph_block")
        if content_el:
            # Remove audio player scripts and "read original" links
            for tag in content_el.select("script, div.paragraph-wrapper"):
                tag.decompose()
            # Remove author bio lines (usually italic at the end)
            content = extract_content(content_el)

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Authors from post-authors section
        authors = []
        author_els = soup.select("div.post-authors a div.author-details h5")
        for el in author_els:
            name = el.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        # Date from mobile header or post header
        published_at = None
        date_el = soup.select_one("div.mobile-header-wrap h6.date")
        if date_el:
            date_text = date_el.get_text(strip=True)
            # Strip publication name suffix: "February 16, 2026 | Real Clear Defense"
            date_text = re.split(r"\s*\|\s*", date_text)[0]
            published_at = parse_date(date_text)

        if not published_at:
            date_meta = soup.find("meta", property="article:published_time")
            if date_meta:
                published_at = parse_date(date_meta.get("content", ""))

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
        """
        Override run() to use WP REST API for listing.
        API returns full content, so we skip detail page fetches for posts
        that already have full content.
        """
        results: list[CrawlerResult] = []
        list_urls = self.get_list_urls()

        logger.info(f"[{self.source_name}] Starting FDD crawl via WP REST API ({len(list_urls)} pages)")

        async with self._get_client() as client:
            # Phase 1: Fetch from API
            entries: list[dict] = []
            for api_url in list_urls:
                html = await self._fetch_page(client, api_url)
                if html:
                    page_entries = self.parse_list_page(html)
                    entries.extend(page_entries)
                    logger.info(f"[{self.source_name}] Got {len(page_entries)} entries from API page")
                await self._delay()

            logger.info(f"[{self.source_name}] Total API entries: {len(entries)}")

            # Deduplicate by URL
            seen_urls = set()
            unique_entries = []
            for entry in entries:
                url = entry.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    unique_entries.append(entry)

            # Phase 2: Build results - use API content if available, else fetch detail
            for entry in unique_entries:
                url = entry.get("url", "")
                if not url:
                    continue

                if entry.get("has_full_content"):
                    # Already have full content from API
                    word_count = calculate_word_count(entry["content"]) if entry.get("content") else None
                    results.append(CrawlerResult(
                        title=entry["title"],
                        url=url,
                        content=entry.get("content"),
                        summary=entry.get("summary"),
                        authors=entry.get("authors", []),
                        published_at=entry.get("published_at"),
                        content_type="full" if word_count and word_count > 200 else "summary",
                        article_type=detect_article_type(url),
                        word_count=word_count,
                    ))
                else:
                    # Fetch detail page for full content
                    detail_html = await self._fetch_page(client, url)
                    if detail_html:
                        result = self.parse_detail_page(detail_html, url)
                        if result:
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

    @staticmethod
    def _html_to_text(html: str) -> str:
        """Convert HTML content to plain text preserving paragraph structure."""
        soup = BeautifulSoup(html, "html.parser")

        # Remove unwanted elements
        for tag in soup.find_all(["script", "style", "nav", "aside"]):
            tag.decompose()

        paragraphs = []
        for el in soup.find_all(["p", "h2", "h3", "h4", "blockquote"]):
            text = el.get_text(separator=" ", strip=True)
            if text and len(text) > 5:
                # Preserve heading markers
                if el.name in ("h2", "h3", "h4"):
                    level = "#" * int(el.name[1])
                    text = f"{level} {text}"
                paragraphs.append(text)

        return "\n\n".join(paragraphs) if paragraphs else soup.get_text(separator="\n", strip=True)
