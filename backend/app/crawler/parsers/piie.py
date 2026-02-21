"""
Crawler parser for Peterson Institute for International Economics (PIIE).
https://www.piie.com/

PIIE runs on Drupal 10 with server-side HTML listings.
Pagination is 0-indexed via ?page=N query parameter.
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

# Listing paths to crawl (these are the most substantive content types)
PIIE_LISTING_PATHS = [
    "/publications/policy-briefs",
    "/publications/working-papers",
    "/publications/piie-briefings",
    "/blogs/realtime-economics",
]


@register_parser("piie")
class PIIEParser(BaseCrawler):
    """Parser for PIIE publications and blog posts."""

    def __init__(self, source_name: str, base_url: str, crawler_config: dict):
        # Sec-Fetch headers required to bypass Cloudflare on detail pages
        crawler_config.setdefault("custom_headers", {}).update({
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
        })
        super().__init__(source_name, base_url, crawler_config)

    def get_list_urls(self) -> list[str]:
        """PIIE listing pages with 0-indexed pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for path in PIIE_LISTING_PATHS:
            for page in range(0, max_pages):
                urls.append(f"{self.base_url}{path}?page={page}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract entries from a PIIE listing page."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        items = soup.select("article.teaser")
        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single PIIE teaser item."""
        # Title and URL
        title_link = item.select_one("h2.teaser__title a")
        if not title_link or not title_link.get("href"):
            return None

        url = normalize_url(title_link["href"], self.base_url)
        title = title_link.get_text(strip=True)
        if not title or not url:
            return None

        # Date from time element
        published_at = None
        time_el = item.select_one("time[datetime]")
        if time_el:
            published_at = parse_date(time_el.get("datetime", ""))

        # Authors
        authors = []
        author_els = item.select("span.author-list__author")
        for el in author_els:
            # Get just the name text, not the organization suffix
            name_link = el.select_one("a.author-list__link")
            if name_link:
                name = name_link.get_text(strip=True)
            else:
                name = el.get_text(strip=True)
            # Remove organization suffix like "(PIIE)"
            if name and "(" in name:
                name = name[:name.index("(")].strip()
            if name and name not in authors:
                authors.append(name)

        # Article type from label
        label_el = item.select_one("p.teaser__label")
        label_text = label_el.get_text(strip=True) if label_el else ""

        return {
            "url": url,
            "title": title,
            "authors": authors,
            "published_at": published_at,
            "label": label_text,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a PIIE article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title from hero banner
        title_el = soup.select_one("h1.hero-banner-publication__title")
        if not title_el:
            title_el = soup.select_one("h1")
        title = extract_text(title_el)
        if not title:
            return None

        # Date
        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))
        if not published_at:
            time_el = soup.select_one("time[datetime]")
            if time_el:
                published_at = parse_date(time_el.get("datetime", ""))

        # Authors
        authors = []
        # Try meta tags first (most reliable - may be comma-separated)
        author_metas = soup.find_all("meta", property="article:author")
        for meta in author_metas:
            raw = meta.get("content", "").strip()
            for name in raw.split(","):
                name = name.strip()
                if name and name not in authors:
                    authors.append(name)
        # Fallback to HTML
        if not authors:
            author_els = soup.select("div.author-list span.author-list__author")
            for el in author_els:
                name_link = el.select_one("a.author-list__link")
                if name_link:
                    name = name_link.get_text(strip=True)
                else:
                    name = el.get_text(strip=True)
                if name and "(" in name:
                    name = name[:name.index("(")].strip()
                if name and name not in authors:
                    authors.append(name)

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Content from body field
        content = None
        content_el = soup.select_one("div.field--name-body div.field__item")
        if content_el:
            content = extract_content(content_el)

        # Fallback content selectors
        if not content or len(content) < 200:
            for selector in [
                "div.field--name-body",
                "article.node--full div.field__item",
                "div.node__content",
            ]:
                el = soup.select_one(selector)
                if el:
                    candidate = extract_content(el)
                    if candidate and len(candidate) > len(content or ""):
                        content = candidate
                        if len(content) > 500:
                            break

        # Article type
        og_type = soup.find("meta", property="og:type")
        label = og_type.get("content", "") if og_type else ""
        article_type = detect_article_type(url, label)

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=authors,
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            article_type=article_type,
            word_count=word_count,
        )
