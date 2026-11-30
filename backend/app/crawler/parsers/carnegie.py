"""
Crawler parser for Carnegie Endowment for International Peace.
https://carnegieendowment.org

Carnegie rebuilt their site on Next.js with React SSR, so article body
content requires JavaScript to render. We use their internal search API
for listing discovery and extract metadata (title, summary, authors, date)
from JSON-LD and meta tags on detail pages. Full content extraction is
limited to what's available without JS rendering.
"""

import json
import logging
from datetime import datetime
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

SEARCH_API_URL = "https://carnegieendowment.org/api/search"


@register_parser("carnegie")
class CarnegieParser(BaseCrawler):
    """Parser for Carnegie Endowment research publications."""

    def get_list_urls(self) -> list[str]:
        """Not used - we use the search API."""
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        """Not used - we use the search API."""
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """
        Parse a Carnegie article detail page.

        Extracts metadata from JSON-LD and meta tags (available without JS).
        Full article body requires JS rendering, so content may be limited.
        """
        soup = BeautifulSoup(html, "html.parser")

        # Title and metadata from JSON-LD
        title = None
        published_at = None
        authors = []

        json_ld = soup.find("script", type="application/ld+json")
        if json_ld:
            try:
                ld_data = json.loads(json_ld.string)
                if isinstance(ld_data, list):
                    # Find Article type
                    for item in ld_data:
                        if item.get("@type") in (
                            "Article", "NewsArticle", "ScholarlyArticle"
                        ):
                            ld_data = item
                            break
                    else:
                        ld_data = ld_data[0] if ld_data else {}

                title = ld_data.get("headline") or ld_data.get("name")
                date_str = ld_data.get("datePublished")
                if date_str:
                    published_at = parse_date(date_str)

                # Authors from JSON-LD
                ld_authors = ld_data.get("author", [])
                if isinstance(ld_authors, dict):
                    ld_authors = [ld_authors]
                for auth in ld_authors:
                    if isinstance(auth, dict):
                        name = auth.get("name", "")
                        if not name:
                            given = auth.get("givenName", "")
                            family = auth.get("familyName", "")
                            name = f"{given} {family}".strip()
                        if name:
                            authors.append(name)
            except (json.JSONDecodeError, IndexError, TypeError):
                pass

        # Fallback title from og:title or h1
        if not title:
            og_title = soup.find("meta", property="og:title")
            if og_title:
                title = og_title.get("content", "")
        if not title:
            h1 = soup.select_one("h1")
            if h1:
                title = extract_text(h1)
        if not title:
            return None

        # Fallback date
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

        # Content - pick the largest payload-richtext element
        # (page has many small ones for sidebars/cards; the article body is the biggest)
        content = None
        richtext_els = soup.select("div.payload-richtext")
        if richtext_els:
            best = max(richtext_els, key=lambda el: len(el.get_text(strip=True)))
            content = extract_content(best)

        if not content or len(content) < 200:
            for selector in ["article", "main"]:
                content_el = soup.select_one(selector)
                if content_el:
                    content = extract_content(content_el)
                    if content and len(content) > 200:
                        break

        # If no content extracted, use summary as content
        if not content and summary:
            content = summary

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
        Override run() to use Carnegie's search API for discovery,
        then fetch detail pages for metadata extraction.
        """
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        per_page = 20

        logger.info(
            f"[{self.source_name}] Starting Carnegie API + detail page crawl "
            f"({max_pages} pages)"
        )

        async with self._get_client() as client:
            # Phase 1: Discover articles via search API
            entries: list[dict] = []

            for page in range(1, max_pages + 1):
                try:
                    response = await client.get(
                        SEARCH_API_URL,
                        params={
                            "type": "research",
                            "lang": "en",
                            "limit": per_page,
                            "page": page,
                        },
                    )
                    response.raise_for_status()
                    data = response.json()

                    docs = data.get("docs") or []
                    if not docs:
                        logger.info(
                            f"[{self.source_name}] No docs on page {page}, stopping"
                        )
                        break

                    for doc in docs:
                        entry = self._parse_api_doc(doc)
                        if entry:
                            entries.append(entry)

                    logger.info(
                        f"[{self.source_name}] API page {page}: {len(docs)} docs"
                    )

                except Exception as e:
                    logger.warning(
                        f"[{self.source_name}] API request failed (page {page}): {e}"
                    )
                    break

                await self._delay()

            logger.info(
                f"[{self.source_name}] Total entries from API: {len(entries)}"
            )

            # Deduplicate by URL
            seen_urls = set()
            unique_entries = []
            for entry in entries:
                url = entry.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    unique_entries.append(entry)

            # Phase 2: Fetch detail pages for full metadata
            for entry in unique_entries:
                url = entry.get("url", "")
                if not url:
                    continue

                html = await self._fetch_page(client, url)
                if html:
                    result = self.parse_detail_page(html, url)
                    if result:
                        # Fill in from API data if detail page didn't provide
                        if not result.authors and entry.get("authors"):
                            result.authors = entry["authors"]
                        if not result.published_at and entry.get("published_at"):
                            result.published_at = entry["published_at"]
                        if not result.summary and entry.get("summary"):
                            result.summary = entry["summary"]
                        results.append(result)
                else:
                    # If detail page fetch failed, create result from API data
                    if entry.get("title"):
                        results.append(CrawlerResult(
                            title=entry["title"],
                            url=url,
                            content=entry.get("summary"),
                            summary=entry.get("summary"),
                            authors=entry.get("authors", []),
                            published_at=entry.get("published_at"),
                            content_type="summary",
                            article_type=detect_article_type(url),
                        ))

                await self._delay()

        logger.info(
            f"[{self.source_name}] Crawl complete: {len(results)} reports scraped"
        )
        return results

    def _parse_api_doc(self, doc: dict) -> Optional[dict]:
        """Parse a single document from Carnegie's search API response."""
        if doc.get("doc", {}).get("relationTo") not in ("posts", "publications"):
            return None
        inner = doc.get("doc", {}).get("value", {})
        if not inner:
            return None

        title = inner.get("title", "")
        if not title:
            return None

        # Build URL from canonical path
        canonical = (
            inner.get("path", {}).get("canonicalPath")
            or doc.get("canonicalPath")
        )
        if not canonical:
            return None
        url = f"https://carnegieendowment.org{canonical}"

        # Summary from dekHTML
        summary = None
        dek_html = inner.get("dekHTML", "")
        if dek_html:
            summary = BeautifulSoup(dek_html, "html.parser").get_text(strip=True)

        # Authors
        authors = []
        for author_obj in (inner.get("contributors") or inner.get("mainAuthors") or []):
            contributor = (author_obj.get("contributor") if author_obj else None) or {}
            first = contributor.get("firstName", "")
            last = contributor.get("lastName", "")
            name = f"{first} {last}".strip()
            if name:
                authors.append(name)

        # Date
        published_at = None  # Search createdAt is an indexing timestamp, not publication date.

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "authors": authors,
            "published_at": published_at,
        }
