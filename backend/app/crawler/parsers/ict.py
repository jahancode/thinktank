"""
Crawler parser for International Institute for Counter-Terrorism (ICT).
https://www.ict.org.il

ICT uses WordPress with Liquid Themes. WP REST API is blocked (401),
so we use HTML scraping. Publications at /publications/ with page/N/ pagination.
Detail pages have structured JSON-LD data and PDF download links.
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


@register_parser("ict")
class ICTParser(BaseCrawler):
    """Parser for ICT publications via HTML scraping."""

    def get_list_urls(self) -> list[str]:
        """ICT publications listing with pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        for page in range(1, max_pages + 1):
            url = f"{self.base_url}/publications/"
            if page > 1:
                url += f"page/{page}/"
            urls.append(url)
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from ICT listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # ICT uses Liquid Themes - .liquid-lp for posts
        items = soup.select(
            ".liquid-lp, "
            "article.post, "
            "div.liquid-blog-item"
        )

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        # Fallback: find article links
        if not entries:
            for link in soup.find_all("a", href=True):
                href = link["href"]
                # Skip pagination, category, tag links
                if any(skip in href for skip in [
                    "/page/", "/category/", "/tag/", "/author/",
                    "/publications/", "#", "javascript:"
                ]):
                    continue
                if self.base_url in href or href.startswith("/"):
                    title = link.get_text(strip=True)
                    if title and len(title) > 15:
                        url = normalize_url(href, self.base_url)
                        if url not in [e["url"] for e in entries]:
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
        """Parse a single ICT listing item."""
        # Title from .liquid-lp-title or h3/h2 link
        link = item.select_one(
            ".liquid-lp-title a, h3 a, h2 a, a.entry-title"
        )
        if not link or not link.get("href"):
            # Try any link within the item
            link = item.select_one("a[href]")
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)
        title = link.get_text(strip=True)

        if not title or not url or len(title) < 10:
            return None

        # Date
        published_at = None
        date_el = item.select_one("time[datetime], span.date, .post-date")
        if date_el:
            date_str = date_el.get("datetime") or extract_text(date_el)
            published_at = parse_date(date_str)

        # Authors
        authors = []
        author_els = item.select("a[href*='/author/']")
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
        """Parse an ICT article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        import json

        title = None
        published_at = None
        authors = []

        # Try JSON-LD (ICT has structured data)
        json_ld = soup.find("script", type="application/ld+json")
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
            if not published_at:
                time_el = soup.select_one("time[datetime]")
                if time_el:
                    published_at = parse_date(time_el.get("datetime", ""))

        # Summary
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Content from entry-content
        content = None
        for selector in [
            "div.entry-content",
            "div.post-content",
            "article .content-body",
            "div.article-body",
            "main article",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Author fallback
        if not authors:
            author_els = soup.select("a[href*='/author/'], span.author-name")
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
