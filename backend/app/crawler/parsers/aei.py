"""
Crawler parser for American Enterprise Institute (AEI).
https://www.aei.org

AEI's website is protected by Cloudflare Turnstile, blocking direct access
to their WP REST API, RSS feed, and sitemaps. We use Google News RSS as a
discovery source, decode the Google News URLs to get real AEI URLs, and
extract metadata (title, date) from the feed. Full content is not available
through this method but can be fetched later if Cloudflare access is resolved.
"""

import logging
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
from urllib.parse import quote

from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler, CrawlerResult
from app.crawler.manager import register_parser
from app.crawler.utils import (
    extract_content,
    parse_date,
    calculate_word_count,
    detect_article_type,
)

logger = logging.getLogger(__name__)

# Google News RSS search for AEI articles
GOOGLE_NEWS_RSS_URL = "https://news.google.com/rss/search"

# URL patterns to skip (non-article pages)
SKIP_PATTERNS = re.compile(
    r"(?:"
    r"^https://www\.aei\.org/?$"
    r"|/internships/?$"
    r"|/careers/?$"
    r"|/about/?$"
    r"|/contact/?$"
    r"|/donate/?$"
    r"|/scholars/?$"
    r"|/events/?$"
    r"|/tag/"
    r"|/category/"
    r"|/page/\d+"
    r")"
)


def _decode_single_url(gn_url: str) -> Optional[str]:
    """Decode a single Google News URL (runs in thread pool)."""
    try:
        from googlenewsdecoder import new_decoderv1

        result = new_decoderv1(gn_url)
        if result and result.get("status"):
            return result.get("decoded_url")
    except Exception:
        pass
    return None


@register_parser("aei")
class AEIParser(BaseCrawler):
    """Parser for AEI publications via Google News RSS discovery."""

    def get_list_urls(self) -> list[str]:
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse an AEI article detail page (used by fetch_article_content)."""
        soup = BeautifulSoup(html, "html.parser")

        title = None
        og_title = soup.find("meta", property="og:title")
        if og_title:
            title = og_title.get("content", "")
        if not title:
            h1 = soup.select_one("h1")
            if h1:
                title = h1.get_text(strip=True)
        if not title:
            return None

        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

        published_at = None
        date_meta = soup.find("meta", property="article:published_time")
        if date_meta:
            published_at = parse_date(date_meta.get("content", ""))

        content = None
        for selector in [
            "div.entry-content",
            "div.post-content",
            "article .content",
            "div.article-content",
        ]:
            content_el = soup.select_one(selector)
            if content_el:
                content = extract_content(content_el)
                if content and len(content) > 200:
                    break

        authors = []
        author_meta = soup.find("meta", attrs={"name": "author"})
        if author_meta:
            author_name = author_meta.get("content", "").strip()
            if author_name:
                authors = [author_name]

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
        Discover AEI articles via Google News RSS feed.

        Since AEI is protected by Cloudflare Turnstile, we use Google News RSS
        for discovery with concurrent URL decoding via thread pool.
        """
        import importlib.util
        if importlib.util.find_spec('googlenewsdecoder') is None:
            raise RuntimeError('AEI discovery requires the optional Google News URL decoder; direct source access is blocked')
        results: list[CrawlerResult] = []
        max_articles = self.config.get("pagination", {}).get("max_pages", 3) * 20

        logger.info(f"[{self.source_name}] Starting AEI crawl via Google News RSS")

        async with self._get_client() as client:
            # Fetch Google News RSS for site:aei.org
            raw_items = await self._fetch_google_news_items(client)

            if not raw_items:
                logger.warning(f"[{self.source_name}] No items from Google News RSS")
                return results

            logger.info(
                f"[{self.source_name}] Got {len(raw_items)} items from Google News, "
                f"decoding URLs..."
            )

            # Decode Google News URLs concurrently using thread pool
            entries = self._decode_urls_batch(raw_items[:max_articles])

            logger.info(
                f"[{self.source_name}] Decoded {len(entries)} valid AEI URLs"
            )

            # Deduplicate and filter
            seen_urls: set[str] = set()
            for entry in entries:
                url = entry["url"]
                if url in seen_urls or SKIP_PATTERNS.search(url):
                    continue
                seen_urls.add(url)

                results.append(CrawlerResult(
                    title=entry["title"],
                    url=url,
                    content=None,
                    summary=None,
                    authors=[],
                    published_at=entry.get("published_at"),
                    content_type="summary",
                    article_type=detect_article_type(url),
                    word_count=None,
                ))

        logger.info(
            f"[{self.source_name}] Crawl complete: {len(results)} reports discovered"
        )
        return results

    async def _fetch_google_news_items(self, client) -> list[dict]:
        """Fetch raw items from Google News RSS feed."""
        query = quote("site:aei.org")
        feed_url = f"{GOOGLE_NEWS_RSS_URL}?q={query}&hl=en-US&gl=US&ceid=US:en"

        try:
            response = await client.get(feed_url)
            response.raise_for_status()

            root = ET.fromstring(response.text)
            channel = root.find("channel")
            if channel is None:
                return []

            items = []
            for item in channel.findall("item"):
                title_el = item.find("title")
                link_el = item.find("link")
                pub_el = item.find("pubDate")

                if title_el is None or link_el is None:
                    continue

                title = (title_el.text or "").strip()
                gn_link = (link_el.text or "").strip()
                if not title or not gn_link:
                    continue

                # Clean title suffix
                for suffix in [
                    " - American Enterprise Institute - AEI",
                    " - AEI",
                ]:
                    if title.endswith(suffix):
                        title = title[: -len(suffix)].strip()

                pub_date = None
                if pub_el is not None and pub_el.text:
                    pub_date = parse_date(pub_el.text.strip())

                items.append({
                    "title": title,
                    "gn_link": gn_link,
                    "published_at": pub_date,
                })

            return items

        except Exception as e:
            logger.error(f"[{self.source_name}] Google News RSS fetch failed: {e}")
            return []

    def _decode_urls_batch(self, items: list[dict]) -> list[dict]:
        """Decode Google News URLs concurrently using a thread pool."""
        entries: list[dict] = []
        max_workers = min(10, len(items))

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_item = {
                executor.submit(_decode_single_url, item["gn_link"]): item
                for item in items
            }

            for future in as_completed(future_to_item):
                item = future_to_item[future]
                try:
                    real_url = future.result(timeout=30)
                    if real_url and "aei.org" in real_url:
                        entries.append({
                            "title": item["title"],
                            "url": real_url,
                            "published_at": item.get("published_at"),
                        })
                except Exception:
                    pass

        return entries
