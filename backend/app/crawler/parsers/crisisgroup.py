"""
Crawler parser for International Crisis Group (ICG).
https://www.crisisgroup.org

ICG uses a custom CMS with server-rendered HTML. Listing at
/latest-updates with ?page=N pagination (0-indexed).
Article cards use c-news-listing class.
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
    detect_article_type,
)

logger = logging.getLogger(__name__)


@register_parser("crisisgroup")
class CrisisGroupParser(BaseCrawler):
    """Parser for International Crisis Group publications."""

    def get_list_urls(self) -> list[str]:
        """Crisis Group listing pages with pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for page in range(max_pages):
            urls.append(f"{self.base_url}/latest-updates?page={page}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract entries from Crisis Group listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # ICG uses article.c-news-listing for each item
        items = soup.select("article.c-news-listing")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single Crisis Group listing item."""
        # Title and URL from c-news-listing__title a
        link = item.select_one(".c-news-listing__title a")
        if not link:
            link = item.select_one("h3 a, h2 a, a[href*='/crisiswatch/'], a[href*='/report/']")
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)
        title = link.get_text(strip=True)

        if not title or not url:
            return None

        # Date from time element
        published_at = None
        date_el = item.select_one("time")
        if date_el:
            date_str = date_el.get("datetime") or extract_text(date_el)
            published_at = parse_date(date_str)

        # Summary from c-news-listing__description
        summary = None
        desc_el = item.select_one(".c-news-listing__description")
        if desc_el:
            summary = extract_text(desc_el)

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "published_at": published_at,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a Crisis Group article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title = None
        og_title = soup.find("meta", property="og:title")
        if og_title:
            title = og_title.get("content", "")
            title = re.sub(r"\s*\|\s*International Crisis Group.*$", "", title)

        if not title:
            h1 = soup.select_one("h1")
            if h1:
                title = extract_text(h1)

        if not title:
            return None

        # Date
        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))
        if not published_at:
            date_el = soup.select_one("time[datetime]")
            if date_el:
                published_at = parse_date(date_el.get("datetime", ""))

        # Summary
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Content
        content = None
        for selector in [
            "div.c-article__body",
            "div.field--name-body",
            "article .body-text",
            "div.article-body",
            "div.node__content",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Authors
        authors = []
        author_els = soup.select(
            "div.c-article__author a, "
            "span.c-article__author, "
            "a[href*='/who-we-are/']"
        )
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors and len(name) > 2:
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
