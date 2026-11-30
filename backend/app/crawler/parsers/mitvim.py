"""
Crawler parser for Mitvim - The Israeli Institute for Regional Foreign Policies.
https://mitvim.org.il

Mitvim uses WordPress with WPML. The custom post type "publication" is not
exposed via WP REST API, so we use HTML scraping.
Publications listed at /en/publication_types/publications-en/ (single page).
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


@register_parser("mitvim")
class MitvimParser(BaseCrawler):
    """Parser for Mitvim Institute publications."""

    def get_list_urls(self) -> list[str]:
        """Mitvim publications listing (usually single page)."""
        return [
            f"{self.base_url}/en/publication_types/publications-en/",
            f"{self.base_url}/en/publications/",
        ]

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from Mitvim listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Look for article cards in the publications container
        articles_container = soup.select_one(".articles, .publications-list, .post-list")
        search_area = articles_container if articles_container else soup

        # Find all links to publications
        for link in search_area.find_all("a", href=True):
            href = link["href"]
            if "/en/publication/" not in href:
                continue

            title = link.get_text(strip=True)
            if not title or len(title) < 10:
                # Try parent heading
                parent = link.find_parent(["h2", "h3", "h4"])
                if parent:
                    title = parent.get_text(strip=True)

            if not title or len(title) < 10:
                continue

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
        """Parse a Mitvim article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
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

        # Date
        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))
        if not published_at:
            # Look for date text in byline area
            date_el = soup.select_one(".date, time[datetime], .post-date")
            if date_el:
                date_str = date_el.get("datetime") or extract_text(date_el)
                published_at = parse_date(date_str)

        # Summary
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Content
        content = None
        for selector in [
            "div.entry-content",
            "div.post-content",
            "article .content",
            "div.article-body",
            "main article",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Authors
        authors = []
        author_els = soup.select("a[href*='/writer/'], a[href*='/author/'], span.author")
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
