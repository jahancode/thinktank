"""
Crawler parser for Center for Strategic and International Studies (CSIS).
https://www.csis.org/analysis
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
)

logger = logging.getLogger(__name__)


@register_parser("csis")
class CSISParser(BaseCrawler):
    """Parser for CSIS analysis and research publications."""

    def get_list_urls(self) -> list[str]:
        """CSIS analysis listing pages."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for page in range(0, max_pages):
            urls.append(f"{self.base_url}/analysis?page={page}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from CSIS analysis listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # CSIS uses cards for listing
        items = soup.select("div.teaser, article.node--type-analysis")
        if not items:
            items = soup.select("div.views-row, li.views-row")
        if not items:
            items = soup.select("div.listing-item, div.search-result")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single CSIS listing item."""
        link = item.select_one("h3 a, h2 a, a.teaser__title, a.field-title")
        if not link:
            link = item.find("a", href=True)
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)
        title = extract_text(link)

        if not title or not url:
            return None

        # Date
        date_el = item.select_one(
            "time[datetime], span.date, span.teaser__date, "
            "div.field--name-field-date"
        )
        published_at = None
        if date_el:
            date_str = date_el.get("datetime") or extract_text(date_el)
            published_at = parse_date(date_str)

        # Summary
        summary_el = item.select_one(
            "div.teaser__text, p.teaser__body, div.field--name-body, p.summary"
        )
        summary = extract_text(summary_el) if summary_el else None

        # Authors
        authors = []
        author_els = item.select("span.author, a.author, div.teaser__author a")
        for a in author_els:
            name = extract_text(a)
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
        title_el = soup.select_one(
            "h1.page-title, h1.node-title, h1.article-title, h1"
        )
        title = extract_text(title_el)
        if not title:
            return None

        # Content
        content_el = soup.select_one(
            "div.node__content, div.field--name-body, "
            "article.node--full div.content, div.article-body, "
            "div.post-content"
        )
        content = extract_content(content_el) if content_el else None

        # Summary
        summary_el = soup.select_one(
            "div.field--name-field-subtitle, div.article-dek, "
            "p.article-intro, div.field--name-field-summary"
        )
        summary = extract_text(summary_el) if summary_el else None
        if not summary and content:
            summary = content.split("\n\n")[0][:500] if "\n\n" in content else content[:500]

        # Authors
        authors = []
        author_els = soup.select(
            "div.field--name-field-authors a, span.contributor-name, "
            "div.author-info a, a.author-link"
        )
        for a in author_els:
            name = extract_text(a)
            if name and name not in authors:
                authors.append(name)

        # Date
        published_at = None
        date_el = soup.select_one(
            "time[datetime], span.date-display-single, "
            "div.field--name-field-date, span.article-date"
        )
        if date_el:
            date_str = date_el.get("datetime") or extract_text(date_el)
            published_at = parse_date(date_str)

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
