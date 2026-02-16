"""
Crawler parser for RAND Corporation publications.
https://www.rand.org/pubs.html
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


@register_parser("rand")
class RANDParser(BaseCrawler):
    """Parser for RAND Corporation research publications."""

    def get_list_urls(self) -> list[str]:
        """RAND publication listing pages."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for page in range(1, max_pages + 1):
            urls.append(
                f"{self.base_url}/search.html"
                f"?content_type=Research&page={page}&sortby=relevance"
            )
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from RAND listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # RAND search results
        items = soup.select("div.search-result, li.search-result")
        if not items:
            items = soup.select("div.product-listing, div.text-listing")
        if not items:
            items = soup.select("div.promo, div.card")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single RAND listing item."""
        link = item.select_one("h3 a, h2 a, a.title, a.product-link")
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
            "span.date, time[datetime], div.date, span.text-gray"
        )
        published_at = None
        if date_el:
            date_str = date_el.get("datetime") or extract_text(date_el)
            published_at = parse_date(date_str)

        # Summary
        summary_el = item.select_one("p.description, p.body, div.summary, p")
        summary = extract_text(summary_el) if summary_el else None

        # Authors
        authors = []
        author_els = item.select("span.author a, span.authors a, a.author")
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
        """Parse a RAND article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_el = soup.select_one(
            "h1.product-page-title, h1.page-title, h1.title, h1"
        )
        title = extract_text(title_el)
        if not title:
            return None

        # Content - RAND often has research briefs and full content
        content_el = soup.select_one(
            "div.product-page-content, div.body-text, "
            "div.article-text, div.main-content, "
            "div.report-content, div.entry-content"
        )
        content = extract_content(content_el) if content_el else None

        # Summary / key findings
        summary_el = soup.select_one(
            "div.abstract, div.product-page-abstract, "
            "div.key-findings, section.summary, "
            "div.research-summary"
        )
        summary = extract_text(summary_el) if summary_el else None
        if not summary and content:
            summary = content.split("\n\n")[0][:500] if "\n\n" in content else content[:500]

        # Authors
        authors = []
        author_els = soup.select(
            "div.product-page-authors a, span.author-name, "
            "a.author-link, div.author a"
        )
        for a in author_els:
            name = extract_text(a)
            if name and name not in authors:
                authors.append(name)

        # Date
        published_at = None
        date_el = soup.select_one(
            "time[datetime], span.product-page-date, "
            "span.date, div.pub-date"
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
