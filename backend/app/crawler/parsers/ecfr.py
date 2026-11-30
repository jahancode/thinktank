"""
Crawler parser for European Council on Foreign Relations (ECFR).
https://ecfr.eu

ECFR uses WordPress. Publications at /publications/ with /page/N/ pagination.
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

WP_API_URL = "https://ecfr.eu/wp-json/wp/v2/posts"


@register_parser("ecfr")
class ECFRParser(BaseCrawler):
    """Parser for ECFR publications."""

    def get_list_urls(self) -> list[str]:
        return []

    def parse_list_page(self, html: str) -> list[dict]:
        return []

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse an ECFR article detail page."""
        soup = BeautifulSoup(html, "html.parser")

        import json

        title = None
        published_at = None
        authors = []

        # Try JSON-LD first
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

        summary = None
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            summary = og_desc.get("content", "")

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

        if not authors:
            author_els = soup.select("a[href*='/profile/'], a[rel='author'], span.author")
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

    async def run(self) -> list[CrawlerResult]:
        """Try WP REST API first, fall back to HTML scraping."""
        results: list[CrawlerResult] = []
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        per_page = 20

        logger.info(f"[{self.source_name}] Starting ECFR crawl ({max_pages} pages)")

        async with self._get_client() as client:
            entries: list[dict] = []

            # Try WP REST API
            api_works = False
            for page in range(1, max_pages + 1):
                try:
                    response = await client.get(
                        WP_API_URL,
                        params={
                            "per_page": per_page,
                            "page": page,
                            "_embed": "1",
                        },
                    )
                    if response.status_code == 401 or response.status_code == 403:
                        break
                    response.raise_for_status()
                    posts = response.json()
                    if not posts:
                        break

                    api_works = True
                    for post in posts:
                        entry = self._parse_wp_post(post)
                        if entry:
                            entries.append(entry)

                    logger.info(f"[{self.source_name}] API page {page}: {len(posts)} posts")

                except Exception as e:
                    logger.warning(f"[{self.source_name}] WP API failed (page {page}): {e}")
                    break

                await self._delay()

            # Fallback to HTML scraping if API didn't work
            if not api_works:
                logger.info(f"[{self.source_name}] WP API unavailable, falling back to HTML")
                for page in range(1, max_pages + 1):
                    url = f"{self.base_url}/publications/"
                    if page > 1:
                        url += f"page/{page}/"

                    html = await self._fetch_page(client, url)
                    if not html:
                        break

                    soup = BeautifulSoup(html, "html.parser")
                    cards = soup.select(
                        "article, div.publication-card, "
                        "div.post-card, li.publication-item"
                    )

                    if not cards:
                        # Try finding any article-like links
                        for link in soup.find_all("a", href=True):
                            href = link["href"]
                            if "/publication/" in href or "/article/" in href:
                                title = link.get_text(strip=True)
                                if title and len(title) > 15:
                                    full_url = normalize_url(href, self.base_url)
                                    entries.append({"url": full_url, "title": title})
                    else:
                        for card in cards:
                            link = card.select_one("h2 a, h3 a, a.title")
                            if not link or not link.get("href"):
                                continue
                            title = link.get_text(strip=True)
                            full_url = normalize_url(link["href"], self.base_url)
                            if title and full_url:
                                entries.append({"url": full_url, "title": title})

                    logger.info(f"[{self.source_name}] HTML page {page}: {len(cards)} cards")
                    await self._delay()

            # Deduplicate and fetch details for HTML-scraped entries
            seen_urls = set()
            for entry in entries:
                url = entry.get("url", "")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)

                if entry.get("content"):
                    # Already have content from API
                    results.append(CrawlerResult(
                        title=entry["title"],
                        url=url,
                        content=entry.get("content"),
                        summary=entry.get("summary"),
                        authors=entry.get("authors", []),
                        published_at=entry.get("published_at"),
                        content_type=entry.get("content_type", "full"),
                        article_type=detect_article_type(url),
                        word_count=entry.get("word_count"),
                    ))
                else:
                    html = await self._fetch_page(client, url)
                    if html:
                        result = self.parse_detail_page(html, url)
                        if result:
                            if not result.authors and entry.get("authors"):
                                result.authors = entry["authors"]
                            if not result.published_at and entry.get("published_at"):
                                result.published_at = entry["published_at"]
                            if not result.summary and entry.get("summary"):
                                result.summary = entry["summary"]
                            results.append(result)

                await self._delay()

        logger.info(f"[{self.source_name}] Crawl complete: {len(results)} reports scraped")
        return results

    def _parse_wp_post(self, post: dict) -> Optional[dict]:
        """Parse a WP REST API post object."""
        title_html = post.get("title", {}).get("rendered", "")
        title = BeautifulSoup(title_html, "html.parser").get_text(strip=True) if title_html else ""
        if not title:
            return None

        url = post.get("link", "")
        if not url:
            return None

        content_html = post.get("content", {}).get("rendered", "")
        content = None
        if content_html:
            content = extract_content(BeautifulSoup(content_html, "html.parser"))

        excerpt_html = post.get("excerpt", {}).get("rendered", "")
        summary = None
        if excerpt_html:
            summary = BeautifulSoup(excerpt_html, "html.parser").get_text(strip=True)

        published_at = parse_date(post.get("date", ""))

        authors = []
        embedded = post.get("_embedded", {})
        for author in (embedded.get("author") or []):
            name = author.get("name", "")
            if name:
                authors.append(name)

        word_count = calculate_word_count(content) if content else None

        return {
            "url": url,
            "title": title,
            "content": content,
            "summary": summary,
            "authors": authors,
            "published_at": published_at,
            "content_type": "full" if content and word_count and word_count > 200 else "summary",
            "word_count": word_count,
        }
