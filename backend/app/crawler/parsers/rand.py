"""
Crawler parser for RAND Corporation publications.
https://www.rand.org/pubs/new.html

RAND serves server-rendered HTML. We use /pubs/new.html which lists
the latest publications with title, date, summary, and authors.
Pagination uses ?start=N (step of 20).
"""

import json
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


@register_parser("rand")
class RANDParser(BaseCrawler):
    """Parser for RAND Corporation research publications."""

    def get_list_urls(self) -> list[str]:
        """RAND latest publications listing pages."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        step = 20  # RAND shows 20 items per page on /pubs/new.html
        urls = []
        for page in range(max_pages):
            start = page * step
            urls.append(f"{self.base_url}/pubs/new.html?start={start}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract publication entries from RAND listing."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # RAND /pubs/new.html uses ul.pub-list > li
        items = soup.select("ul.pub-list > li")

        # Fallback to ul.teaser-list for /pubs.html
        if not items:
            items = soup.select("ul.teaser-list > li")

        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single RAND listing item."""
        # The entire <li> wraps an <a> tag
        link = item.select_one("a[href]")
        if not link or not link.get("href"):
            return None

        url = normalize_url(link["href"], self.base_url)

        # Title
        title_el = item.select_one("h3.title")
        title = extract_text(title_el) if title_el else None

        if not title or not url:
            return None

        # Date - format "Feb 13, 2026"
        date_el = item.select_one("p.date")
        published_at = None
        if date_el:
            date_str = extract_text(date_el)
            published_at = parse_date(date_str)

        # Summary
        summary_el = item.select_one("p.desc")
        summary = extract_text(summary_el) if summary_el else None

        # Authors (available on /pubs/new.html, not on /pubs.html)
        authors = []
        authors_el = item.select_one("p.authors")
        if authors_el:
            authors_text = extract_text(authors_el)
            # Authors are comma-separated
            authors = [a.strip() for a in authors_text.split(",") if a.strip()]

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "authors": authors,
            "published_at": published_at,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a RAND publication detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title from <h1> with specific ID
        title_el = soup.select_one("h1#RANDTitleHeadingId, h1.product-page-title, h1")
        title = extract_text(title_el)
        if not title:
            return None

        # Try JSON-LD for structured data
        authors_from_ld = []
        summary_from_ld = None
        published_at_from_ld = None
        json_ld = soup.find("script", type="application/ld+json")
        if json_ld:
            try:
                ld_data = json.loads(json_ld.string)
                if isinstance(ld_data, list):
                    ld_data = ld_data[0] if ld_data else {}
                # Authors
                ld_authors = ld_data.get("author", [])
                if isinstance(ld_authors, list):
                    for auth in ld_authors:
                        if isinstance(auth, dict):
                            name = auth.get("name", "")
                            if name:
                                authors_from_ld.append(name)
                # Abstract as summary
                abstract = ld_data.get("abstract", "")
                if abstract:
                    # Strip HTML from abstract
                    abstract_soup = BeautifulSoup(abstract, "html.parser")
                    summary_from_ld = abstract_soup.get_text(strip=True)
            except (json.JSONDecodeError, IndexError):
                pass

        # Content - extract from detail page body
        # RAND has two main layouts:
        # 1. Commentaries/blogs: full HTML content in div.body-text
        # 2. Research reports/perspectives: abstract only in div.abstract.product-page-abstract
        #    (full text is in a downloadable PDF)
        content = None
        for selector in [
            "div.body-text",                        # Commentaries with full HTML content
            "div.abstract.product-page-abstract",   # Research report abstracts
            "div.product-main",                     # Fallback: main product area
            "div.constrain-width",                  # Alternative layout
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 100:
                    break

        # Summary from HTML elements
        summary = None
        summary_el = soup.select_one("div.abstract.product-page-abstract, div.abstract, div.short-abstract")
        if summary_el:
            summary = extract_text(summary_el)
        if not summary:
            summary = summary_from_ld
        if not summary and content:
            summary = content.split("\n\n")[0][:500] if "\n\n" in content else content[:500]

        # Fallback summary from og:description
        if not summary:
            og_desc = soup.find("meta", property="og:description")
            if og_desc:
                summary = og_desc.get("content", "")

        # Authors from HTML
        authors = []
        # Try citation_author meta tags (most reliable)
        author_metas = soup.find_all("meta", attrs={"name": "citation_author"})
        if author_metas:
            for meta in author_metas:
                name = meta.get("content", "").strip()
                if name:
                    # RAND uses "Last, First" format in meta tags
                    parts = name.split(", ", 1)
                    if len(parts) == 2:
                        name = f"{parts[1]} {parts[0]}"
                    authors.append(name)
        elif authors_from_ld:
            authors = authors_from_ld
        else:
            # Fallback to HTML
            author_els = soup.select(
                "div.product-header p.authors a, "
                "div.product-page-authors a, "
                "span.author-name"
            )
            for a in author_els:
                name = a.get_text(strip=True)
                if name and name not in authors:
                    authors.append(name)

        # Date
        published_at = None
        # Try citation_publication_date meta
        date_meta = soup.find("meta", attrs={"name": "citation_publication_date"})
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))
        if not published_at:
            # Try article:published_time
            date_meta2 = soup.find("meta", property="article:published_time")
            if date_meta2:
                published_at = parse_date(date_meta2.get("content", ""))
        if not published_at:
            # HTML fallback
            date_el = soup.select_one("span.published, time[datetime], span.date")
            if date_el:
                date_str = date_el.get("datetime") or extract_text(date_el)
                # Remove "Published " prefix
                date_str = date_str.replace("Published ", "").strip()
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
