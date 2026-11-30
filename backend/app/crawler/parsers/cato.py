"""
Crawler parser for Cato Institute.
https://www.cato.org

Cato uses Drupal with server-rendered HTML. Listing pages at
/commentary and /policy-analysis use ?page=N pagination (0-indexed).
Uses Incapsula/Imperva protection so we need proper headers.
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

CATO_LIST_PATHS = [
    "/commentary",
    "/policy-analysis",
    "/publications",
]


@register_parser("cato")
class CatoParser(BaseCrawler):
    """Parser for Cato Institute research publications."""

    def get_list_urls(self) -> list[str]:
        """Cato listing pages with pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        paths = self.config.get("list_paths", CATO_LIST_PATHS)
        urls = []
        for path in paths:
            for page in range(max_pages):
                url = f"{self.base_url}{path}"
                if page > 0:
                    url += f"?page={page}"
                urls.append(url)
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from Cato listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Cato uses div.views-row or article elements for listings
        items = soup.select("div.views-row, article.node--type-commentary, article.node")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        # Fallback: extract links matching article patterns
        if not entries:
            for link in soup.find_all("a", href=True):
                href = link["href"]
                if re.match(r"^/(commentary|policy-analysis|blog|publications?)/", href):
                    title = link.get_text(strip=True)
                    if title and len(title) > 15:
                        url = normalize_url(href, self.base_url)
                        entries.append({"url": url, "title": title})

        # Deduplicate
        seen = set()
        unique = []
        for e in entries:
            if e["url"] not in seen:
                seen.add(e["url"])
                unique.append(e)

        return unique

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single Cato listing item."""
        link = item.select_one("h2 a, h3 a, a.node__title-link")
        if not link or not link.get("href"):
            # Try any link with article-like href
            link = item.find("a", href=re.compile(r"/(commentary|policy-analysis|blog)/"))
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)
        title = link.get_text(strip=True)

        if not title or not url:
            return None

        # Date
        published_at = None
        date_el = item.select_one("time[datetime], span.date, div.field--name-created")
        if date_el:
            date_str = date_el.get("datetime") or extract_text(date_el)
            published_at = parse_date(date_str)

        # Authors
        authors = []
        author_els = item.select("a[href*='/people/'], span.author, div.field--name-field-author a")
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        return {
            "url": url,
            "title": title,
            "authors": authors,
            "published_at": published_at,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a Cato article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title = None
        json_ld = soup.find("script", type="application/ld+json")
        published_at = None
        authors = []

        if json_ld and json_ld.string:
            try:
                ld_data = json.loads(json_ld.string)
                if isinstance(ld_data, list):
                    for item in ld_data:
                        if item.get("@type") in ("Article", "NewsArticle", "ScholarlyArticle"):
                            ld_data = item
                            break
                    else:
                        ld_data = ld_data[0] if ld_data else {}
                title = ld_data.get("headline") or ld_data.get("name")
                date_str = ld_data.get("datePublished")
                if date_str:
                    published_at = parse_date(date_str)
                ld_authors = ld_data.get("author", [])
                if isinstance(ld_authors, dict):
                    ld_authors = [ld_authors]
                for auth in ld_authors:
                    if isinstance(auth, dict):
                        name = auth.get("name", "")
                        if name:
                            authors.append(name)
            except (json.JSONDecodeError, IndexError, TypeError):
                pass

        if not title:
            og_title = soup.find("meta", property="og:title")
            if og_title:
                title = og_title.get("content", "")
                title = re.sub(r"\s*\|\s*Cato Institute.*$", "", title)

        if not title:
            h1 = soup.select_one("h1")
            if h1:
                title = extract_text(h1)

        if not title:
            return None

        # Date fallback
        if not published_at:
            date_meta = soup.find("meta", property="article:published_time")
            if date_meta:
                published_at = parse_date(date_meta.get("content", ""))

        # Summary
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Content
        content = None
        for selector in [
            "div.field--name-body",
            "div.body-text",
            "article .body",
            "div.node__content",
            "div.article-body",
            "div.content-body",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Author fallback
        if not authors:
            author_els = soup.select("a[href*='/people/'], div.field--name-field-author a")
            for a in author_els:
                name = a.get_text(strip=True)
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
