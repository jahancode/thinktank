"""
Crawler parser for Carnegie Europe.
https://carnegieeurope.eu (redirects to carnegieendowment.org/europe)

Carnegie Europe shares the same CMS and API as Carnegie Endowment.
We reuse the same search API with region=europe filter.
"""

import logging
from typing import Optional

from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler, CrawlerResult
from app.crawler.manager import register_parser
from app.crawler.utils import (
    extract_text,
    extract_content,
    parse_date,
    calculate_word_count,
    detect_article_type,
)

logger = logging.getLogger(__name__)

# Carnegie shared search API - same as main Carnegie but filtered for Europe
SEARCH_API_URL = "https://carnegieendowment.org/api/search"


@register_parser("carnegie-europe")
class CarnegieEuropeParser(BaseCrawler):
    """Parser for Carnegie Europe publications (same CMS as Carnegie Endowment)."""

    def get_list_urls(self) -> list[str]:
        return ["https://carnegieendowment.org/europe/strategic-europe"]

    def parse_list_page(self, html: str) -> list[dict]:
        from urllib.parse import urljoin, urlparse
        import re
        soup=BeautifulSoup(html,'html.parser')
        entries={}
        for a in soup.select('a[href]'):
            url=urljoin('https://carnegieendowment.org',a['href'])
            path=urlparse(url).path
            title=a.get_text(' ',strip=True)
            if re.match(r'^/europe/(strategic-europe|research|emissary)/\d{4}/',path) and len(title)>15:
                entries[url]={'url':url,'title':title}
        return list(entries.values())

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a Carnegie Europe article detail page (same as Carnegie main)."""
        soup = BeautifulSoup(html, "html.parser")

        import json

        title = None
        published_at = None
        authors = []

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
                        if not name:
                            given = auth.get("givenName", "")
                            family = auth.get("familyName", "")
                            name = f"{given} {family}".strip()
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

        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        content = None
        richtext_els = soup.select("div.payload-richtext")
        if richtext_els:
            best = max(richtext_els, key=lambda el: len(el.get_text(strip=True)))
            content = extract_content(best)

        if not content or len(content) < 200:
            for selector in ["article", "main"]:
                content_el = soup.select_one(selector)
                if content_el:
                    content = extract_content(content_el)
                    if content and len(content) > 200:
                        break

        if not content and summary:
            content = summary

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

    async def run(self) -> list[CrawlerResult]:
        # The search API ignores the historical center=europe parameter.
        # Discover only links on the actual Europe publication listing.
        return await super().run()

    def _parse_api_doc(self, doc: dict) -> Optional[dict]:
        """Parse a Carnegie API document."""
        if doc.get("doc", {}).get("relationTo") not in ("posts", "publications"):
            return None
        inner = doc.get("doc", {}).get("value", {})
        if not inner:
            return None

        title = inner.get("title", "")
        if not title:
            return None

        canonical = (
            inner.get("path", {}).get("canonicalPath")
            or doc.get("canonicalPath")
        )
        if not canonical:
            return None
        url = f"https://carnegieendowment.org{canonical}"

        summary = None
        dek_html = inner.get("dekHTML", "")
        if dek_html:
            summary = BeautifulSoup(dek_html, "html.parser").get_text(strip=True)

        authors = []
        for author_obj in (inner.get("contributors") or inner.get("mainAuthors") or []):
            contributor = (author_obj.get("contributor") if author_obj else None) or {}
            first = contributor.get("firstName", "")
            last = contributor.get("lastName", "")
            name = f"{first} {last}".strip()
            if name:
                authors.append(name)

        published_at = None  # Search createdAt is an indexing timestamp, not publication date.

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "authors": authors,
            "published_at": published_at,
        }
