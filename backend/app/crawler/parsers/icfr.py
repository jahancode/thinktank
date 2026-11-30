"""
Crawler parser for Israel Council on Foreign Relations (ICFR).
https://israelcfr.com

ICFR is a static single-page site hosted on AWS S3. It does not publish
articles directly - its flagship publication is The Israel Journal of
Foreign Affairs published by Taylor & Francis.

This parser scrapes the events and content available on the site.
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


@register_parser("icfr")
class ICFRParser(BaseCrawler):
    """Parser for ICFR - limited content available (static site)."""

    def get_list_urls(self) -> list[str]:
        return [self.base_url]

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract any available content links from ICFR."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Look for any article/publication links
        for link in soup.find_all("a", href=True):
            href = link["href"]
            # Skip anchors and external non-content links
            if href.startswith("#") or "mailto:" in href:
                continue
            if any(ext in href for ext in [".pdf", "/article/", "/publication/"]):
                title = link.get_text(strip=True)
                if title and len(title) > 10:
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

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse any available detail page."""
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
            "div.entry-content",
            "article",
            "main",
            "div.content",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=[],
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            article_type=detect_article_type(url),
            word_count=word_count,
        )
