"""
Crawler parser for Council on Foreign Relations (CFR).
https://www.cfr.org/

CFR uses a Next.js frontend with embedded JSON data.
Listing pages at /backgrounders and /article use ?page=N pagination.
Detail pages have JSON-LD structured data and rich-text prose content.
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
)

logger = logging.getLogger(__name__)

# CFR content type paths
CFR_LIST_PATHS = [
    "/backgrounders",
    "/article",
]


@register_parser("cfr")
class CFRParser(BaseCrawler):
    """Parser for Council on Foreign Relations publications."""

    def get_list_urls(self) -> list[str]:
        """CFR listing pages with pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        paths = self.config.get("list_paths", CFR_LIST_PATHS)
        urls = []
        for path in paths:
            for page in range(1, max_pages + 1):
                url = f"{self.base_url}{path}"
                if page > 1:
                    url += f"?page={page}"
                urls.append(url)
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from CFR listing page."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # CFR embeds article data in __NEXT_DATA__ JSON
        next_data = self._extract_next_data(soup)
        if next_data:
            entries.extend(self._parse_next_data(next_data))
            if entries:
                return entries

        # Fallback: parse HTML links to articles/backgrounders
        for link in soup.find_all("a", href=True):
            href = link["href"]
            if not re.match(r"^/(backgrounders|article)/[a-z0-9-]+", href):
                continue

            title = link.get_text(strip=True)
            if not title or len(title) < 10:
                continue

            url = normalize_url(href, self.base_url)
            if url and title:
                entries.append({
                    "url": url,
                    "title": title,
                })

        # Deduplicate
        seen = set()
        unique = []
        for e in entries:
            if e["url"] not in seen:
                seen.add(e["url"])
                unique.append(e)

        return unique

    def _extract_next_data(self, soup: BeautifulSoup) -> Optional[dict]:
        """Extract __NEXT_DATA__ JSON from Next.js page."""
        script = soup.find("script", id="__NEXT_DATA__")
        if not script or not script.string:
            return None
        try:
            return json.loads(script.string)
        except json.JSONDecodeError:
            return None

    def _parse_next_data(self, data: dict) -> list[dict]:
        """Extract article entries from __NEXT_DATA__ JSON."""
        entries = []

        # Navigate to the page props - structure varies
        page_props = data.get("props", {}).get("pageProps", {})

        # Try common patterns for article lists
        for key in ("articles", "items", "results", "content", "data"):
            items = page_props.get(key)
            if isinstance(items, list):
                for item in items:
                    entry = self._parse_next_data_item(item)
                    if entry:
                        entries.append(entry)
                if entries:
                    return entries

        # Try nested paths
        listing = page_props.get("listing", {})
        if isinstance(listing, dict):
            items = listing.get("items") or listing.get("results") or listing.get("articles")
            if isinstance(items, list):
                for item in items:
                    entry = self._parse_next_data_item(item)
                    if entry:
                        entries.append(entry)

        return entries

    def _parse_next_data_item(self, item: dict) -> Optional[dict]:
        """Parse a single item from __NEXT_DATA__."""
        if not isinstance(item, dict):
            return None

        # URL
        url = item.get("url") or item.get("path") or item.get("slug")
        if not url:
            return None
        url = normalize_url(url, self.base_url)

        # Title
        title = item.get("title") or item.get("headline") or item.get("name")
        if not title:
            return None

        # Date
        date_str = item.get("datePublished") or item.get("date") or item.get("publishedDate")
        published_at = parse_date(date_str) if date_str else None

        # Authors
        authors = []
        author_data = item.get("authors") or item.get("creator") or item.get("byline")
        if isinstance(author_data, list):
            for a in author_data:
                if isinstance(a, str):
                    authors.append(a)
                elif isinstance(a, dict):
                    name = a.get("name") or a.get("title")
                    if name:
                        authors.append(name)
        elif isinstance(author_data, str):
            authors = [author_data]

        # Summary
        summary = item.get("summary") or item.get("description") or item.get("excerpt")

        return {
            "url": url,
            "title": title,
            "authors": authors,
            "published_at": published_at,
            "summary": summary,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a CFR article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Try JSON-LD first for structured metadata
        title = None
        published_at = None
        authors = []

        json_ld = soup.find("script", type="application/ld+json")
        if json_ld and json_ld.string:
            try:
                ld_data = json.loads(json_ld.string)
                if isinstance(ld_data, list):
                    for item in ld_data:
                        if item.get("@type") in (
                            "Article", "NewsArticle", "BackgroundNewsArticle",
                            "ScholarlyArticle", "WebPage",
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
                creators = ld_data.get("creator") or ld_data.get("author") or []
                if isinstance(creators, list):
                    for c in creators:
                        if isinstance(c, str):
                            authors.append(c)
                        elif isinstance(c, dict):
                            name = c.get("name")
                            if name:
                                authors.append(name)
                elif isinstance(creators, str):
                    authors.append(creators)
            except (json.JSONDecodeError, IndexError, TypeError):
                pass

        # Fallback title from og:title or h1
        if not title:
            og_title = soup.find("meta", property="og:title")
            if og_title:
                title = og_title.get("content", "")
                # Strip " | Council on Foreign Relations" suffix
                title = re.sub(r"\s*\|\s*Council on Foreign Relations.*$", "", title)

        if not title:
            h1 = soup.select_one("h1")
            if h1:
                title = extract_text(h1)

        if not title:
            return None

        # Content - CFR uses space-y-article-blocks as the main article container
        # and rich-text prose for individual sections. Prefer the largest container.
        content = None
        for selector in [
            "div.space-y-article-blocks",
            "div[class*='rich-text'][class*='prose'][class*='serif']",
            "div.rich-text.prose",
            "div.rich-text",
            "article",
            "main",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 500:
                    break

        # Also try __NEXT_DATA__ for content
        if not content or len(content or "") < 200:
            next_data = self._extract_next_data(soup)
            if next_data:
                page_props = next_data.get("props", {}).get("pageProps", {})
                # Try to find body/content in the page data
                for key in ("body", "content", "article", "post"):
                    article_data = page_props.get(key)
                    if isinstance(article_data, dict):
                        body_html = article_data.get("body") or article_data.get("content")
                        if body_html and isinstance(body_html, str) and len(body_html) > 200:
                            body_soup = BeautifulSoup(body_html, "html.parser")
                            content = extract_content(body_soup)
                            if content and len(content) > 200:
                                break

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")
        if not summary:
            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc:
                summary = meta_desc.get("content", "")

        # Date fallback from meta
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
            word_count=word_count,
        )
