"""
Crawler parser for Center for a New American Security (CNAS).
https://www.cnas.org/reports

CNAS uses Craft CMS with server-side rendered HTML.
Pagination uses /p{N} path suffix (e.g. /reports/p2).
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
)

logger = logging.getLogger(__name__)


@register_parser("cnas")
class CNASParser(BaseCrawler):
    """Parser for CNAS reports and publications."""

    def get_list_urls(self) -> list[str]:
        """CNAS reports listing pages with /p{N} pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = [f"{self.base_url}/reports"]  # Page 1 has no /p1
        for page in range(2, max_pages + 1):
            urls.append(f"{self.base_url}/reports/p{page}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from CNAS reports listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        items = soup.select("ul.entry-listing > li")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single CNAS listing item."""
        # Title and URL - direct child <a> with specific classes
        link = item.select_one("a.sans-serif.bold")
        if not link:
            link = item.select_one("a[href*='/publications/']")
        if not link or not link.get("href"):
            return None

        url = link["href"]
        if not url.startswith("http"):
            url = normalize_url(url, self.base_url)
        title = link.get_text(strip=True)

        if not title or not url:
            return None

        # Summary - <p> with class fz15
        summary = None
        summary_el = item.select_one("p.fz15")
        if summary_el:
            summary = extract_text(summary_el)

        # Authors - <p> with class fz13, strip "By" prefix
        authors = []
        author_el = item.select_one("p.fz13")
        if author_el:
            # Remove the screenreader-only "By" span
            for sr in author_el.select("span.screenreader-only"):
                sr.decompose()
            author_text = author_el.get_text(strip=True)
            # Split on "&" or "and"
            for name in re.split(r"\s*&\s*|\s+and\s+", author_text):
                name = name.strip().rstrip(",")
                if name:
                    authors.append(name)

        # Date - inside <ul.entry-listing__meta>
        published_at = None
        date_el = item.select_one("ul.entry-listing__meta li")
        if date_el:
            published_at = parse_date(extract_text(date_el))

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "authors": authors,
            "published_at": published_at,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a CNAS article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_el = soup.select_one("h1.page-title")
        if not title_el:
            title_el = soup.select_one("h1")
        title = extract_text(title_el)
        if not title:
            return None

        # Subtitle - append to title if present
        subtitle_el = soup.select_one("p.subtitle")
        if subtitle_el:
            subtitle = extract_text(subtitle_el)
            if subtitle:
                title = f"{title}: {subtitle}"

        # Content - main article body
        content = None
        for selector in [
            "div.wrapper.wysiwyg.margin-vertical.drop-cap",
            "div.wrapper.wysiwyg.margin-vertical",
            "div.wrapper.wysiwyg",
            "div#mainbar",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                # Remove endnotes section if nested
                for endnotes in content_el.select("div.endnotes, div.wrap-collapsible"):
                    endnotes.decompose()
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        # Summary - og:description or first paragraph
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")
        if not summary and content:
            summary = content.split("\n\n")[0][:500] if "\n\n" in content else content[:500]

        # Authors - from byline
        authors = []
        author_els = soup.select("p.article__header__meta__byline a.contributor")
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        # Fallback authors from author-list section
        if not authors:
            for a in soup.select("ul.author-list h3 a"):
                name = a.get_text(strip=True)
                if name and name not in authors:
                    authors.append(name)

        # Date - try JSON-LD first
        published_at = None
        import json
        json_ld = soup.find("script", type="application/ld+json")
        if json_ld:
            try:
                ld_data = json.loads(json_ld.string)
                if isinstance(ld_data, list):
                    ld_data = ld_data[0] if ld_data else {}
                date_str = ld_data.get("datePublished", "")
                if date_str:
                    published_at = parse_date(date_str)
            except (json.JSONDecodeError, IndexError):
                pass

        # Fallback date from attribution block
        if not published_at:
            date_el = soup.select_one(
                "div.attribution-block p.fz11.bold.uppercase, "
                "div.attribution-block p.sans-serif"
            )
            if date_el:
                published_at = parse_date(extract_text(date_el))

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
