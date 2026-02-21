"""
Crawler parser for Center for American Progress (CAP).
https://www.americanprogress.org/

CAP runs on WordPress with Algolia search. We query the public Algolia API
for listings (same approach as Brookings) and parse detail pages for content.
"""

import json
import logging
import re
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

# CAP Algolia public search credentials (embedded in their frontend JS)
ALGOLIA_APP_ID = "DRAK417OUS"
ALGOLIA_API_KEY = "c21faaa5c95a72afc5294eea85e9cea0"
ALGOLIA_INDEX = "prod_searchable_posts"
ALGOLIA_URL = f"https://{ALGOLIA_APP_ID}-dsn.algolia.net/1/indexes/{ALGOLIA_INDEX}/query"


@register_parser("americanprogress")
class AmericanProgressParser(BaseCrawler):
    """Parser for Center for American Progress via Algolia API."""

    def __init__(self, source_name: str, base_url: str, crawler_config: dict):
        # Sec-Fetch headers to pass Cloudflare on detail pages
        crawler_config.setdefault("custom_headers", {}).update({
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
        })
        super().__init__(source_name, base_url, crawler_config)

    def get_list_urls(self) -> list[str]:
        """Not used - we use Algolia API instead."""
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        """Not used - we use Algolia API instead."""
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a CAP article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_el = soup.select_one("h1.header2-title")
        if not title_el:
            title_el = soup.select_one("h1")
        title = extract_text(title_el)
        if not title:
            return None

        # Authors from dataLayer JavaScript or author links
        authors = self._extract_authors(soup)

        # Date from dataLayer or meta tags
        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))
        if not published_at:
            time_el = soup.select_one("time[datetime]")
            if time_el:
                published_at = parse_date(time_el.get("datetime", ""))

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Content from wysiwyg blocks
        content = None
        content_els = soup.select("div.wysiwyg")
        if content_els:
            parts = []
            for el in content_els:
                part = extract_content(el)
                if part and len(part) > 50:
                    parts.append(part)
            if parts:
                content = "\n\n".join(parts)

        # Fallback content selectors
        if not content or len(content) < 200:
            for selector in [
                "div.article-body",
                "div.entry-content",
                "article.post-content",
            ]:
                content_el = soup.select_one(selector)
                if content_el:
                    candidate = extract_content(content_el)
                    if candidate and len(candidate) > len(content or ""):
                        content = candidate
                        if len(content) > 500:
                            break

        # Article type from label
        article_type = "article"
        label_el = soup.select_one("span.label1-main")
        if label_el:
            label_text = label_el.get_text(strip=True)
            article_type = detect_article_type(url, label_text)
        else:
            article_type = detect_article_type(url)

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=authors,
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            article_type=article_type,
            word_count=word_count,
        )

    def _extract_authors(self, soup: BeautifulSoup) -> list[str]:
        """Extract authors from page - try dataLayer first, then HTML."""
        authors = []

        # Try dataLayer JavaScript for person_tax
        for script in soup.find_all("script"):
            text = script.string or ""
            if "dataLayer_content" in text:
                match = re.search(r'"person_tax"\s*:\s*\[([^\]]*)\]', text)
                if match:
                    raw = match.group(1)
                    for name in re.findall(r'"([^"]+)"', raw):
                        name = name.strip()
                        if name and name not in authors:
                            authors.append(name)
                break

        # Fallback: author links in HTML
        if not authors:
            author_links = soup.select("ul.authors1-list a[href*='/people/']")
            for a in author_links:
                name = a.get_text(strip=True)
                if name and name not in authors:
                    authors.append(name)

        return authors

    async def run(self) -> list[CrawlerResult]:
        """Override run() to use Algolia API for listing."""
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        hits_per_page = 20

        logger.info(f"[{self.source_name}] Starting Algolia-based crawl ({max_pages} pages)")

        async with self._get_client() as client:
            # Phase 1: Query Algolia for article entries
            entries: list[dict] = []
            for page in range(max_pages):
                try:
                    response = await client.post(
                        ALGOLIA_URL,
                        headers={
                            "X-Algolia-Application-Id": ALGOLIA_APP_ID,
                            "X-Algolia-API-Key": ALGOLIA_API_KEY,
                            "Content-Type": "application/json",
                            "Referer": "https://www.americanprogress.org/",
                            "Origin": "https://www.americanprogress.org",
                        },
                        json={
                            "query": "",
                            "filters": "post_type:article",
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
                            # Parse date from Algolia hit
                            pub_date = None
                            date_val = hit.get("post_date")
                            if isinstance(date_val, (int, float)):
                                from datetime import datetime
                                try:
                                    pub_date = datetime.utcfromtimestamp(date_val)
                                except (ValueError, OSError):
                                    pass
                            elif isinstance(date_val, str):
                                pub_date = parse_date(date_val)

                            entries.append({
                                "url": permalink,
                                "title": post_title,
                                "summary": hit.get("content", "")[:500] if hit.get("content") else None,
                                "published_at": pub_date,
                                "authors": [],
                            })

                    logger.info(f"[{self.source_name}] Algolia page {page}: {len(hits)} hits")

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

            # Phase 2: Fetch detail pages
            for entry in unique_entries:
                url = entry.get("url", "")
                if not url:
                    continue

                html = await self._fetch_page(client, url)
                if html:
                    result = self.parse_detail_page(html, url)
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
