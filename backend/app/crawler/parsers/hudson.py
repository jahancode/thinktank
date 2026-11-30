"""
Crawler parser for Hudson Institute.
https://www.hudson.org

Hudson uses Drupal 11 with server-rendered HTML. We use the search page
with content-type filters to list commentary (259) and reports (258).
Detail pages provide full article body in div.field.body.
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

# Hudson search content-type IDs
HUDSON_CONTENT_TYPES = {
    "commentary": 259,
    "reports": 258,
}


@register_parser("hudson")
class HudsonParser(BaseCrawler):
    """Parser for Hudson Institute publications via search pages."""

    def get_list_urls(self) -> list[str]:
        """Hudson search listing pages for commentary and reports."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for content_type_id in HUDSON_CONTENT_TYPES.values():
            for page in range(max_pages):
                urls.append(
                    f"{self.base_url}/search"
                    f"?hud-content-type={content_type_id}&page={page}"
                )
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from Hudson search results."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Type 1: Horizontal cards (most common in search results)
        for card in soup.select("div.c-horizontal-card"):
            entry = self._parse_horizontal_card(card)
            if entry:
                entries.append(entry)

        # Type 2: Research cards (featured items at top)
        for card in soup.select("div.research-card"):
            entry = self._parse_research_card(card)
            if entry:
                entries.append(entry)

        # Deduplicate by URL
        seen = set()
        unique = []
        for e in entries:
            if e["url"] not in seen:
                seen.add(e["url"])
                unique.append(e)

        return unique

    def _parse_horizontal_card(self, card) -> Optional[dict]:
        """Parse a c-horizontal-card element."""
        title_link = card.select_one("a.c-horizontal-card__title")
        if not title_link:
            return None

        href = title_link.get("href", "")
        title = title_link.get_text(strip=True)
        if not href or not title or len(title) < 10:
            return None

        url = normalize_url(href, self.base_url)

        # Authors from expert links
        authors = []
        for a in card.select("a[href*='/experts/']"):
            name = a.get_text(strip=True)
            if name and name not in authors and len(name) > 2:
                authors.append(name)

        # Date
        published_at = None
        date_el = card.select_one("div.field.field-date")
        if date_el:
            published_at = parse_date(date_el.get_text(strip=True))

        # Content type (Commentary, Reports, etc.)
        content_type_tag = None
        type_el = card.select_one("div.field.field-content-type-tag")
        if type_el:
            content_type_tag = type_el.get_text(strip=True)

        return {
            "url": url,
            "title": title,
            "authors": authors,
            "published_at": published_at,
            "content_type_tag": content_type_tag,
        }

    def _parse_research_card(self, card) -> Optional[dict]:
        """Parse a research-card element."""
        title_el = card.select_one("div.research-card__title a")
        if not title_el:
            return None

        href = title_el.get("href", "")
        title = title_el.get_text(strip=True)
        if not href or not title or len(title) < 10:
            return None

        url = normalize_url(href, self.base_url)

        # Authors
        authors = []
        for a in card.select("a[href*='/experts/']"):
            name = a.get_text(strip=True)
            if name and name not in authors and len(name) > 2:
                authors.append(name)

        # Date
        published_at = None
        date_el = card.select_one("div.field.field-date")
        if date_el:
            published_at = parse_date(date_el.get_text(strip=True))

        # Content type
        content_type_tag = None
        type_el = card.select_one("div.field.field-content-type-tag")
        if type_el:
            content_type_tag = type_el.get_text(strip=True)

        return {
            "url": url,
            "title": title,
            "authors": authors,
            "published_at": published_at,
            "content_type_tag": content_type_tag,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a Hudson article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title from h1.hero__title
        title = None
        h1 = soup.select_one("h1.hero__title")
        if h1:
            title = h1.get_text(strip=True)
        if not title:
            og_title = soup.find("meta", property="og:title")
            if og_title:
                title = og_title.get("content", "")
        if not title:
            return None

        # Content from div.field.body
        content = None
        body_div = soup.select_one("div.field.body")
        if body_div:
            content = extract_content(body_div)

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            desc = og_desc.get("content", "")
            if desc and desc != "View PDF":
                summary = desc

        # Authors from hero section (avoids picking up related article authors)
        authors = []
        hero = soup.select_one(".hero__content")
        if hero:
            for a in hero.select("a[href*='/experts/']"):
                name = a.get_text(strip=True)
                if name and name not in authors and len(name) > 2:
                    authors.append(name)

        # Date from hero section
        published_at = None
        if hero:
            date_el = hero.select_one(".field.field-date")
            if date_el:
                published_at = parse_date(date_el.get_text(strip=True))

        # Fallback date from meta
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
            article_type=detect_article_type(url),
            word_count=word_count,
        )
