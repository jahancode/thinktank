"""
Crawler parser for International Institute for Strategic Studies (IISS).
https://www.iiss.org

IISS uses a React-based frontend with a server-side filter API at
/api/filteredlist/filter for listing. The API returns JSON with article
metadata, titles, dates, authors, and intro text.
"""

import logging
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

FILTER_API_URL = "https://www.iiss.org/api/filteredlist/filter"


@register_parser("iiss")
class IISSParser(BaseCrawler):
    """Parser for IISS online analysis and publications."""

    def get_list_urls(self) -> list[str]:
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse an IISS article detail page."""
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
            "div.field--name-body",
            "div.article-body",
            "article .body-text",
            "div.content-area",
            "main article",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Authors from meta tags
        authors = []
        author_metas = soup.find_all("meta", attrs={"name": "author"})
        for meta in author_metas:
            name = meta.get("content", "").strip()
            if name and name not in authors:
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
        """Use IISS filter API for listing, then fetch detail pages."""
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        page_size = 10

        logger.info(f"[{self.source_name}] Starting IISS filter API crawl ({max_pages} pages)")

        async with self._get_client() as client:
            entries: list[dict] = []

            for page in range(1, max_pages + 1):
                try:
                    # IISS uses a POST-based filter API
                    response = await client.post(
                        FILTER_API_URL,
                        json={
                            "PageSize": page_size,
                            "Page": page,
                            "Filters": [],
                            "SortBy": "Date",
                        },
                        headers={"Content-Type": "application/json"},
                    )
                    response.raise_for_status()
                    data = response.json()

                    items = data.get("Results", [])
                    if not items:
                        break

                    for item in items:
                        heading = item.get("Heading", "")
                        link = item.get("Link", "")
                        if not heading or not link:
                            continue

                        url = normalize_url(link, self.base_url)
                        date_str = item.get("Date", "")
                        intro = item.get("Intro", "")

                        # Authors from Authors array
                        authors = []
                        for auth in (item.get("Authors") or []):
                            name = auth.get("Name", "")
                            if name:
                                authors.append(name)

                        entries.append({
                            "url": url,
                            "title": heading,
                            "summary": intro,
                            "authors": authors,
                            "published_at": parse_date(date_str),
                        })

                    logger.info(
                        f"[{self.source_name}] API page {page}: {len(items)} items"
                    )

                    total = data.get("Total", 0)
                    if page * page_size >= total:
                        break

                except Exception as e:
                    logger.warning(
                        f"[{self.source_name}] API request failed (page {page}): {e}"
                    )
                    break

                await self._delay()

            # Deduplicate and fetch detail pages
            seen_urls = set()
            for entry in entries:
                url = entry.get("url", "")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)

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
                else:
                    # Use API data as fallback
                    if entry.get("title"):
                        results.append(CrawlerResult(
                            title=entry["title"],
                            url=url,
                            content=entry.get("summary"),
                            summary=entry.get("summary"),
                            authors=entry.get("authors", []),
                            published_at=entry.get("published_at"),
                            content_type="summary",
                        ))

                await self._delay()

        logger.info(f"[{self.source_name}] Crawl complete: {len(results)} reports scraped")
        return results
