"""
Crawler parser for Foundation for Defense of Democracies (FDD).
https://www.fdd.org/

FDD runs on WordPress. The WP REST API is blocked by Cloudflare, so we use
the RSS feed at /feed/ which returns full content (content:encoded) and
supports pagination via ?paged=N.
"""

import logging
import re
import xml.etree.ElementTree as ET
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

# XML namespaces used in WordPress RSS feeds
RSS_NS = {
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "atom": "http://www.w3.org/2005/Atom",
}


@register_parser("fdd")
class FDDParser(BaseCrawler):
    """Parser for FDD publications via WordPress RSS feed."""

    def get_list_urls(self) -> list[str]:
        """RSS feed pagination URLs."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = [f"{self.base_url}/feed/"]
        for page in range(2, max_pages + 1):
            urls.append(f"{self.base_url}/feed/?paged={page}")
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Parse RSS XML feed and extract items."""
        try:
            root = ET.fromstring(html)
        except ET.ParseError:
            logger.warning(f"[{self.source_name}] Failed to parse RSS XML")
            return []

        channel = root.find("channel")
        if channel is None:
            return []

        entries = []
        for item in channel.findall("item"):
            entry = self._parse_rss_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_rss_item(self, item: ET.Element) -> Optional[dict]:
        """Parse a single RSS <item> element."""
        title_el = item.find("title")
        link_el = item.find("link")
        if title_el is None or link_el is None:
            return None

        title = (title_el.text or "").strip()
        url = (link_el.text or "").strip()
        if not title or not url:
            return None

        # Date from <pubDate>
        pub_date_el = item.find("pubDate")
        published_at = None
        if pub_date_el is not None and pub_date_el.text:
            published_at = parse_date(pub_date_el.text.strip())

        # Author from <dc:creator>
        authors = []
        creator_el = item.find("dc:creator", RSS_NS)
        if creator_el is not None and creator_el.text:
            for name in re.split(r",\s*|\s+and\s+", creator_el.text.strip()):
                name = name.strip()
                if name:
                    authors.append(name)

        # Excerpt from <description>
        desc_el = item.find("description")
        summary = None
        if desc_el is not None and desc_el.text:
            summary = BeautifulSoup(desc_el.text, "html.parser").get_text(strip=True)

        # Full content from <content:encoded>
        content = None
        content_el = item.find("content:encoded", RSS_NS)
        if content_el is not None and content_el.text:
            content = self._html_to_text(content_el.text)

        # Categories
        categories = []
        for cat_el in item.findall("category"):
            if cat_el.text:
                categories.append(cat_el.text.strip())

        return {
            "url": url,
            "title": title,
            "summary": summary,
            "content": content,
            "authors": authors,
            "published_at": published_at,
            "categories": categories,
            "has_full_content": bool(content and len(content) > 200),
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse an FDD article detail page (fallback if RSS has no content)."""
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_el = soup.select_one("div.post-header h1.header-reversed")
        if not title_el:
            title_el = soup.select_one("div.mobile-header-wrap h4.title")
        if not title_el:
            title_el = soup.select_one("h1")
        title = extract_text(title_el)
        if not title:
            return None

        # Content from section.paragraph_block
        content = None
        content_el = soup.select_one("section.paragraph_block")
        if content_el:
            for tag in content_el.select("script, div.paragraph-wrapper"):
                tag.decompose()
            content = extract_content(content_el)

        # Summary from og:description
        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        # Authors from post-authors section
        authors = []
        author_els = soup.select("div.post-authors a div.author-details h5")
        for el in author_els:
            name = el.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        # Date
        published_at = None
        date_el = soup.select_one("div.mobile-header-wrap h6.date")
        if date_el:
            date_text = date_el.get_text(strip=True)
            date_text = re.split(r"\s*\|\s*", date_text)[0]
            published_at = parse_date(date_text)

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

    async def run(self) -> list[CrawlerResult]:
        """
        Crawl FDD via RSS feed.

        The RSS feed includes full content (content:encoded) so we don't
        need to fetch individual article pages (which are blocked by Cloudflare).
        """
        results: list[CrawlerResult] = []
        list_urls = self.get_list_urls()

        logger.info(f"[{self.source_name}] Starting FDD crawl via RSS feed ({len(list_urls)} pages)")

        async with self._get_client() as client:
            # Fetch RSS feeds
            entries: list[dict] = []
            for feed_url in list_urls:
                xml_text = await self._fetch_page(client, feed_url)
                if xml_text:
                    page_entries = self.parse_list_page(xml_text)
                    if page_entries:
                        entries.extend(page_entries)
                        logger.info(f"[{self.source_name}] Got {len(page_entries)} entries from RSS page")
                    else:
                        # Empty page means we've reached the end
                        logger.info(f"[{self.source_name}] No more RSS pages")
                        break
                await self._delay()

            logger.info(f"[{self.source_name}] Total RSS entries: {len(entries)}")

            # Deduplicate by URL
            seen_urls: set[str] = set()
            unique_entries: list[dict] = []
            for entry in entries:
                url = entry.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    unique_entries.append(entry)

            # Build results directly from RSS data (no detail page fetches)
            for entry in unique_entries:
                url = entry.get("url", "")
                if not url:
                    continue

                content = entry.get("content")
                word_count = calculate_word_count(content) if content else None

                results.append(CrawlerResult(
                    title=entry["title"],
                    url=url,
                    content=content,
                    summary=entry.get("summary"),
                    authors=entry.get("authors", []),
                    published_at=entry.get("published_at"),
                    content_type="full" if word_count and word_count > 200 else "summary",
                    article_type=detect_article_type(url),
                    word_count=word_count,
                ))

        logger.info(f"[{self.source_name}] Crawl complete: {len(results)} reports scraped")
        return results

    @staticmethod
    def _html_to_text(html: str) -> str:
        """Convert HTML content to plain text preserving paragraph structure."""
        soup = BeautifulSoup(html, "html.parser")

        # Remove unwanted elements
        for tag in soup.find_all(["script", "style", "nav", "aside"]):
            tag.decompose()

        paragraphs = []
        for el in soup.find_all(["p", "h2", "h3", "h4", "blockquote"]):
            text = el.get_text(separator=" ", strip=True)
            if text and len(text) > 5:
                if el.name in ("h2", "h3", "h4"):
                    level = "#" * int(el.name[1])
                    text = f"{level} {text}"
                paragraphs.append(text)

        return "\n\n".join(paragraphs) if paragraphs else soup.get_text(separator="\n", strip=True)
