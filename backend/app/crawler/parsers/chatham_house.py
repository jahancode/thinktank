"""
Crawler parser for Chatham House (Royal Institute of International Affairs).
https://www.chathamhouse.org

Chatham House uses Drupal with server-rendered HTML.
Publications listing at /publications with ?page=N pagination (0-indexed).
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


@register_parser("chatham-house")
class ChathamHouseParser(BaseCrawler):
    """Parser for Chatham House publications."""

    def get_list_urls(self) -> list[str]:
        """Chatham House publications listing with pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for page in range(max_pages):
            url = f"{self.base_url}/publications"
            if page > 0:
                url += f"?page={page}"
            urls.append(url)
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from Chatham House listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Chatham House uses views-row or card-style elements
        items = soup.select(
            "div.views-row, "
            "article.node, "
            "div.view-content div.item-list li"
        )

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        # Fallback: extract links with publication patterns
        if not entries:
            for link in soup.find_all("a", href=True):
                href = link["href"]
                if re.match(r"^/(publications|2\d{3}/\d{2})/", href):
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
        """Parse a single Chatham House listing item."""
        link = item.select_one("h3 a, h2 a, a.node__title-link")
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
        author_els = item.select("a[href*='/about/experts/'], span.author")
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
        """Parse a Chatham House article detail page."""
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
                title = re.sub(r"\s*\|\s*Chatham House.*$", "", title)

        if not title:
            h1 = soup.select_one("h1")
            if h1:
                title = extract_text(h1)

        if not title:
            return None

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
            "div.node__content div.field--type-text-long",
            "article .article-body",
            "div.article-body",
            "div.body-text",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Author fallback
        if not authors:
            author_els = soup.select(
                "div.field--name-field-authors a, "
                "a[href*='/about/experts/'], "
                "span.author-name"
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
