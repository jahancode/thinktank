"""
Crawler parser for Brookings Institution publications.
https://www.brookings.edu/research/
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


@register_parser("brookings")
class BrookingsParser(BaseCrawler):
    """Parser for Brookings Institution research publications."""

    def get_list_urls(self) -> list[str]:
        """Brookings research listing pages."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for page in range(1, max_pages + 1):
            urls.append(f"{self.base_url}/research/?page={page}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from Brookings research listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Try multiple selectors for Brookings listing items
        items = soup.select("article.archive-post")
        if not items:
            items = soup.select("div.list-content-item")
        if not items:
            items = soup.select("li.article-info")
        if not items:
            # Broader fallback: look for article links
            items = soup.select("div.research-list article, div.content-list article")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single listing item element."""
        # Find the link
        link = item.select_one(
            "a.archive-post__title-link, h4 a, h3 a, h2 a, a.title-link"
        )
        if not link:
            link = item.find("a", href=True)
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)
        title = extract_text(link)

        if not title or not url:
            return None

        # Extract date
        date_el = item.select_one("time[datetime], span.date, span.meta-date")
        published_at = None
        if date_el:
            date_str = date_el.get("datetime") or extract_text(date_el)
            published_at = parse_date(date_str)

        # Extract summary
        summary_el = item.select_one("p.archive-post__excerpt, p.description, p.summary")
        summary = extract_text(summary_el) if summary_el else None

        # Extract authors
        authors = []
        author_els = item.select("a.author-link, span.author, a.author")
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
        """Parse a Brookings article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_el = soup.select_one(
            "h1.report-title, h1.article-title, h1.page-title, h1"
        )
        title = extract_text(title_el)
        if not title:
            return None

        # Content
        content_el = soup.select_one(
            "div.post-body, div.article-body, div.byo-block, "
            "div.report-content, article.post-content, div.entry-content"
        )
        content = extract_content(content_el) if content_el else None

        # Summary / abstract
        summary_el = soup.select_one(
            "div.article-abstract, p.article-intro, div.post-excerpt, "
            "div.report-summary"
        )
        summary = extract_text(summary_el) if summary_el else None
        if not summary and content:
            # Use first paragraph as summary
            first_para = content.split("\n\n")[0] if "\n\n" in content else content[:500]
            summary = first_para[:500]

        # Authors
        authors = []
        author_els = soup.select(
            "a.author-link, span.author-name, div.author-info a, "
            "li.author a"
        )
        for a in author_els:
            name = extract_text(a)
            if name and name not in authors:
                authors.append(name)

        # Date
        published_at = None
        date_el = soup.select_one("time[datetime], span.article-date, span.date")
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
