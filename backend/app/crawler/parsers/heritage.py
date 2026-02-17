"""
Crawler parser for Heritage Foundation publications.
https://www.heritage.org/

Heritage uses Drupal with server-rendered HTML.
Listing pages at /defense, /china, etc. use ?page=N pagination.
Each result is a <section class="result-card"> inside <div class="views-row">.
Detail pages have article body in div.article__body-copy.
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

# Heritage organizes content by topic; these are the most policy-relevant
HERITAGE_LIST_PATHS = [
    "/defense",
    "/global-politics",
    "/trade",
    "/middle-east",
    "/asia",
]


@register_parser("heritage")
class HeritageParser(BaseCrawler):
    """Parser for Heritage Foundation research publications."""

    def get_list_urls(self) -> list[str]:
        """Heritage topic listing pages with pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 2)
        paths = self.config.get("list_paths", HERITAGE_LIST_PATHS)
        urls = []
        for path in paths:
            for page in range(max_pages):
                url = f"{self.base_url}{path}"
                if page > 0:
                    url += f"?page={page}"
                urls.append(url)
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from Heritage topic listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Heritage uses div.views-row > section.result-card
        items = soup.select("div.views-row")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single Heritage listing item."""
        # Title and URL from a.result-card__title
        link = item.select_one("a.result-card__title")
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)
        title = link.get_text(strip=True)

        if not title or not url:
            return None

        # Date from p.result-card__date > span
        published_at = None
        date_el = item.select_one("p.result-card__date span")
        if date_el:
            date_str = date_el.get_text(strip=True)
            published_at = parse_date(date_str)

        # Author from a.result-card__link > span
        authors = []
        author_els = item.select("a.result-card__link span")
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        # Content type from p.result-card__eyebrow
        eyebrow_el = item.select_one("p.result-card__eyebrow")
        content_label = extract_text(eyebrow_el).lower() if eyebrow_el else ""

        return {
            "url": url,
            "title": title,
            "authors": authors,
            "published_at": published_at,
            "content_label": content_label,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a Heritage article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title from h1.headline or og:title
        title = None
        title_el = soup.select_one("h1.headline, h1.article-headline, h1")
        if title_el:
            title = extract_text(title_el)

        if not title:
            og_title = soup.find("meta", property="og:title")
            if og_title:
                title = og_title.get("content", "")
                # Strip " | The Heritage Foundation" suffix
                title = re.sub(r"\s*\|\s*The Heritage Foundation.*$", "", title)

        if not title:
            return None

        # Content from div.article__body-copy
        content = None
        for selector in [
            "div.article__body-copy",
            "div.article__content",
            "div.field--name-body",
            "div.node__content",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 100:
                    break

        # Summary from meta description or article summary
        summary = None
        summary_el = soup.select_one("div.article-summary__summary")
        if summary_el:
            summary = extract_text(summary_el)

        if not summary:
            og_desc = soup.find("meta", property="og:description")
            if og_desc:
                summary = og_desc.get("content", "")

        if not summary:
            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc:
                summary = meta_desc.get("content", "")

        # Authors from expert-card or staff links
        authors = []
        # Try expert card names
        author_els = soup.select("a.expert-card__expert-name span, a.expert-card__expert-name")
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        # Fallback: staff links
        if not authors:
            staff_links = soup.select("a[href*='/staff/'] span")
            for s in staff_links:
                name = s.get_text(strip=True)
                if name and name not in authors and len(name) > 2:
                    authors.append(name)

        # Date from meta or article info
        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))

        if not published_at:
            date_el = soup.select_one("p.result-card__date span, span.article-date, time[datetime]")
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
            article_type=detect_article_type(url),
            word_count=word_count,
        )
