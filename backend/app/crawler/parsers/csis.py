"""
Crawler parser for Center for Strategic and International Studies (CSIS).
https://www.csis.org/analysis

CSIS uses server-side rendered Drupal with Views module.
Pagination is 0-indexed via ?page=N query parameter.
"""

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


@register_parser("csis")
class CSISParser(BaseCrawler):
    """Parser for CSIS analysis and research publications."""

    def get_list_urls(self) -> list[str]:
        """CSIS analysis listing pages (0-indexed pagination)."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for page in range(0, max_pages):
            urls.append(f"{self.base_url}/analysis?page={page}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from CSIS analysis listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # CSIS uses div.views-row for each article
        items = soup.select("div.views-row")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single CSIS listing item."""
        # Title and URL
        link = item.select_one("h3.headline-sm a.hocus-headline")
        if not link:
            link = item.select_one("h3 a, h2 a")
        if not link:
            link = item.find("a", href=True)
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)

        # Title text is inside a <span> within the link
        title_span = link.select_one("span")
        title = title_span.get_text(strip=True) if title_span else link.get_text(strip=True)

        if not title or not url:
            return None

        # Date - inside div.contributors span.inline-block, format "-- February 13, 2026"
        published_at = None
        date_el = item.select_one("div.contributors span.inline-block")
        if date_el:
            date_str = date_el.get_text(strip=True)
            # Remove leading em-dash
            date_str = re.sub(r"^[\-–—]+\s*", "", date_str)
            published_at = parse_date(date_str)

        # Summary
        summary_el = item.select_one("div.search-listing--summary p")
        if not summary_el:
            summary_el = item.select_one("div.search-listing--summary")
        summary = extract_text(summary_el) if summary_el else None

        # Authors - each in span.contributor--item
        authors = []
        author_els = item.select("span.contributor--item")
        for a in author_els:
            name = a.get_text(strip=True).rstrip(",")
            if name:
                authors.append(name)

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "authors": authors,
            "published_at": published_at,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a CSIS article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_el = soup.select_one("h1.page-title, h1.node-title, h1")
        title = extract_text(title_el)
        if not title:
            return None

        # Content - CSIS uses different layouts depending on content type
        content = None
        for selector in [
            "div.column--second.js-toc-content",
            "div.report--layout-body div.column--second",
            "div.node__content div.field--name-body",
            "div.node__content",
            "article.node--full div.field--name-body",
            "div.field--name-body",
            "div.article-body",
            "div.post-content",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Summary - subtitle or intro
        summary = None
        for selector in [
            "div.field--name-field-subtitle",
            "div.field--name-field-summary",
            "div.article-dek",
            "p.article-intro",
        ]:
            summary_el = soup.select_one(selector)
            if summary_el:
                summary = extract_text(summary_el)
                if summary:
                    break

        if not summary and content:
            summary = content.split("\n\n")[0][:500] if "\n\n" in content else content[:500]

        # Fallback summary from og:description
        if not summary:
            og_desc = soup.find("meta", property="og:description")
            if og_desc:
                summary = og_desc.get("content", "")

        # Authors
        authors = []
        for selector in [
            "div.field--name-field-authors a",
            "span.contributor-name",
            "span.contributor--item",
            "div.author-info a",
        ]:
            author_els = soup.select(selector)
            for a in author_els:
                name = a.get_text(strip=True).rstrip(",")
                if name and name not in authors:
                    authors.append(name)
            if authors:
                break

        # Date
        published_at = None
        # Try meta tag first
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))
        if not published_at:
            for selector in [
                "time[datetime]",
                "span.date-display-single",
                "div.field--name-field-date",
            ]:
                date_el = soup.select_one(selector)
                if date_el:
                    date_str = date_el.get("datetime") or extract_text(date_el)
                    published_at = parse_date(date_str)
                    if published_at:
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
