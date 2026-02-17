"""
Crawler parser for Brookings Institution publications.
https://www.brookings.edu/

Brookings uses Algolia for client-side search/listing, so we query
their public Algolia API directly instead of scraping HTML listings.
Detail pages use JSON-LD and meta tags for structured data.
"""

import json
import logging
from datetime import datetime
from typing import Optional

from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler, CrawlerResult
from app.crawler.manager import register_parser
from app.crawler.utils import (
    extract_content,
    parse_date,
    calculate_word_count,
)

logger = logging.getLogger(__name__)

# Brookings Algolia public search credentials (embedded in their frontend JS)
ALGOLIA_APP_ID = "XGC391W2WE"
ALGOLIA_API_KEY = "52dcafdcc61d4c5885aeccd7d2e4d788"
ALGOLIA_INDEX = "prod_searchable_posts"
ALGOLIA_URL = f"https://{ALGOLIA_APP_ID}-dsn.algolia.net/1/indexes/{ALGOLIA_INDEX}/query"


@register_parser("brookings")
class BrookingsParser(BaseCrawler):
    """Parser for Brookings Institution research publications via Algolia API."""

    @staticmethod
    def _parse_algolia_date(value) -> Optional[datetime]:
        """Parse date from Algolia hit - can be int (unix timestamp) or string."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            try:
                return datetime.utcfromtimestamp(value)
            except (ValueError, OSError):
                return None
        if isinstance(value, str):
            return parse_date(value)
        return None

    def get_list_urls(self) -> list[str]:
        """Not used for Brookings - we use Algolia API instead."""
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        """Not used for Brookings - we use Algolia API instead."""
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a Brookings article detail page using JSON-LD and meta tags."""
        soup = BeautifulSoup(html, "html.parser")

        # Extract from JSON-LD structured data
        title = None
        published_at = None
        json_ld = soup.find("script", type="application/ld+json")
        if json_ld:
            try:
                ld_data = json.loads(json_ld.string)
                # Handle both single object and list of objects
                if isinstance(ld_data, list):
                    for item in ld_data:
                        if item.get("@type") in ("NewsArticle", "Article", "ScholarlyArticle"):
                            ld_data = item
                            break
                    else:
                        ld_data = ld_data[0] if ld_data else {}
                title = ld_data.get("headline") or ld_data.get("name")
                date_str = ld_data.get("datePublished")
                if date_str:
                    published_at = parse_date(date_str)
            except (json.JSONDecodeError, IndexError):
                pass

        # Fallback title from og:title or <h4> or <h1>
        if not title:
            og_title = soup.find("meta", property="og:title")
            if og_title:
                title = og_title.get("content", "")
        if not title:
            title_el = soup.select_one("h4, h1")
            if title_el:
                title = title_el.get_text(strip=True)

        if not title:
            return None

        # Date fallback from meta tag
        if not published_at:
            date_meta = soup.find("meta", property="article:published_time")
            if date_meta:
                published_at = parse_date(date_meta.get("content", ""))

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")
        if not summary:
            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc:
                summary = meta_desc.get("content", "")

        # Content - Brookings uses multiple div.byo-block children inside
        # div.byo-blocks.article-content. Text lives in wysiwyg-block elements
        # and chart/image embeds live in embed-shareable elements.
        # We iterate ALL byo-block children in order to preserve images.
        content = None

        # Strategy 1: Walk all byo-block children in article-content container
        article_container = soup.select_one("div.byo-blocks.article-content")
        if article_container:
            content_blocks = article_container.find_all(
                "div", class_="byo-block", recursive=False
            )
            parts = []
            for block in content_blocks:
                classes = block.get("class", [])
                # Skip non-content blocks (authors, related-content, etc.)
                if any(c in classes for c in ("authors", "related-content", "related-feed")):
                    continue
                # For embed blocks, strip social share buttons before extraction
                if "embed-shareable" in classes:
                    for share_el in block.select("div.embed-share, div.share-buttons"):
                        share_el.decompose()
                part = extract_content(block)
                if part and len(part) > 50:
                    parts.append(part)
            if parts:
                content = "\n\n".join(parts)

        # Strategy 2: Try single-element selectors
        if not content or len(content) < 200:
            for selector in [
                "div.article-content",
                "div.post-body",
                "div.article-body",
                "article.post-content",
                "div.entry-content",
                "div.report-content",
                "main article",
            ]:
                content_el = soup.select_one(selector)
                if content_el:
                    candidate = extract_content(content_el)
                    if candidate and len(candidate) > len(content or ""):
                        content = candidate
                        if len(content) > 500:
                            break

        # Strategy 3: Fallback to stripping nav/footer from main
        if not content or len(content) < 200:
            main = soup.find("main") or soup.find("article") or soup.find("body")
            if main:
                for tag in main.find_all(
                    ["script", "style", "nav", "header", "footer", "aside", "figure"]
                ):
                    tag.decompose()
                content = extract_content(main)

        # Authors - look for author links/spans
        authors = []
        for selector in [
            "span.article-author",
            "a.author-link",
            "span.author-name",
            "div.author-info a",
        ]:
            author_els = soup.select(selector)
            for a in author_els:
                name = a.get_text(strip=True)
                if name and name not in authors:
                    authors.append(name)
            if authors:
                break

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

    async def run(self) -> list[CrawlerResult]:
        """
        Override run() to use Algolia API for listing instead of HTML scraping.
        Fetches recent articles from Algolia, then visits detail pages.
        """
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        hits_per_page = 20

        logger.info(f"[{self.source_name}] Starting Algolia-based crawl ({max_pages} pages)")

        async with self._get_client() as client:
            # Phase 1: Query Algolia API for article URLs
            entries: list[dict] = []
            for page in range(max_pages):
                try:
                    response = await client.post(
                        ALGOLIA_URL,
                        headers={
                            "X-Algolia-Application-Id": ALGOLIA_APP_ID,
                            "X-Algolia-API-Key": ALGOLIA_API_KEY,
                            "Content-Type": "application/json",
                        },
                        json={
                            "query": "",
                            "filters": "(post_type:article OR post_type:collection) AND (locale:en)",
                            "hitsPerPage": hits_per_page,
                            "page": page,
                        },
                    )
                    response.raise_for_status()
                    data = response.json()

                    hits = data.get("hits", [])
                    for hit in hits:
                        permalink = hit.get("permalink", "")
                        post_title = hit.get("post_title", "")
                        if permalink and post_title:
                            entries.append({
                                "url": permalink,
                                "title": post_title,
                                "summary": hit.get("content", "")[:500] if hit.get("content") else None,
                                "published_at": self._parse_algolia_date(hit.get("post_date")),
                                "authors": [],
                            })

                    logger.info(
                        f"[{self.source_name}] Algolia page {page}: {len(hits)} hits"
                    )

                    if page >= data.get("nbPages", 0) - 1:
                        break

                except Exception as e:
                    logger.warning(f"[{self.source_name}] Algolia query failed (page {page}): {e}")
                    break

                await self._delay()

            logger.info(f"[{self.source_name}] Total entries from Algolia: {len(entries)}")

            # Deduplicate by URL
            seen_urls = set()
            unique_entries = []
            for entry in entries:
                url = entry.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    unique_entries.append(entry)

            # Phase 2: Fetch detail pages for full content
            for entry in unique_entries:
                url = entry.get("url", "")
                if not url:
                    continue

                html = await self._fetch_page(client, url)
                if html:
                    result = self.parse_detail_page(html, url)
                    if result:
                        # Fill in metadata from Algolia if detail page didn't provide it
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
