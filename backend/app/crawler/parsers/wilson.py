"""
Crawler parser for the Wilson Center.
https://www.wilsoncenter.org/

Wilson Center runs on Drupal with server-side HTML listings.
Pagination is 1-indexed via ?_page=N query parameter.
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


@register_parser("wilson")
class WilsonCenterParser(BaseCrawler):
    """Parser for Wilson Center articles and publications."""

    def get_list_urls(self) -> list[str]:
        """Wilson Center insight-analysis listing with 1-indexed pagination."""
        max_pages = self.config.get("pagination", {}).get("max_pages", 3)
        urls = []
        # Crawl articles and publications (these have full text)
        for content_type in ["article", "publication", "blog_post"]:
            for page in range(1, max_pages + 1):
                urls.append(
                    f"{self.base_url}/insight-analysis?type={content_type}&_page={page}"
                )
        return urls

    def parse_list_page(self, html: str) -> list[dict]:
        """Extract entries from Wilson Center listing page."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        items = soup.select("article.search-result")
        for item in items:
            entry = self._parse_list_item(item)
            if entry:
                entries.append(entry)

        return entries

    def _parse_list_item(self, item) -> Optional[dict]:
        """Parse a single Wilson Center search result item."""
        # Title and URL
        title_link = item.select_one("h2.title a")
        if not title_link or not title_link.get("href"):
            return None

        url = normalize_url(title_link["href"], self.base_url)
        title = title_link.get_text(strip=True)
        if not title or not url:
            return None

        # Date
        published_at = None
        time_el = item.select_one("time.post-time[datetime]")
        if time_el:
            published_at = parse_date(time_el.get("datetime", ""))

        # Authors
        authors = []
        author_els = item.select(".authors li a")
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        # Content type from data attribute
        content_type_attr = item.get("data-content-type", "")

        # Tags
        tags = []
        tag_els = item.select(".tags-list li.tag")
        for tag in tag_els:
            tag_text = tag.get_text(strip=True)
            if tag_text:
                tags.append(tag_text)

        return {
            "url": url,
            "title": title,
            "authors": authors,
            "published_at": published_at,
            "content_type_label": content_type_attr,
            "tags": tags,
        }

    def parse_detail_page(self, html: str, url: str) -> Optional[CrawlerResult]:
        """Parse a Wilson Center article/publication detail page."""
        soup = BeautifulSoup(html, "html.parser")

        # Title - try article hero first, then publication hero, then generic h1
        title_el = soup.select_one(".hero-article-content-inner h1")
        if not title_el:
            title_el = soup.select_one(".hero-publication-main-content h1")
        if not title_el:
            title_el = soup.select_one("h1")
        title = extract_text(title_el)
        if not title:
            # Fallback to og:title
            og_title = soup.find("meta", property="og:title")
            if og_title:
                title = og_title.get("content", "")
        if not title:
            return None

        # Date
        published_at = None
        time_el = soup.select_one("time.post-time[datetime]")
        if time_el:
            published_at = parse_date(time_el.get("datetime", ""))
        if not published_at:
            date_meta = soup.find("meta", property="article:published_time")
            if date_meta:
                published_at = parse_date(date_meta.get("content", ""))

        # Authors from published-info section
        authors = []
        author_els = soup.select(".published-info .authors li a")
        for a in author_els:
            name = a.get_text(strip=True)
            if name and name not in authors:
                authors.append(name)

        # Summary from hero summary or og:description
        summary = None
        summary_el = soup.select_one(".hero-article-summary")
        if summary_el:
            summary = extract_text(summary_el)
        if not summary:
            og_desc = soup.find("meta", property="og:description")
            if og_desc:
                summary = og_desc.get("content", "")

        # Content from wysiwyg content block
        content = None
        content_el = soup.select_one("article.wysiwyg-content div.inner")
        if content_el:
            content = extract_content(content_el)

        # Fallback content selectors
        if not content or len(content) < 200:
            for selector in [
                "article.wysiwyg-content",
                "article.text-block div.inner",
                "div.field--name-body div.field__item",
                "div.node__content",
            ]:
                el = soup.select_one(selector)
                if el:
                    candidate = extract_content(el)
                    if candidate and len(candidate) > len(content or ""):
                        content = candidate
                        if len(content) > 500:
                            break

        article_type = detect_article_type(url)

        word_count = calculate_word_count(content) if content else None

        return CrawlerResult(
            title=title,
            url=url,
            content=content,
            summary=summary,
            authors=authors,
            published_at=published_at,
            content_type="full" if content and word_count and word_count > 200 else "summary",
            article_type=article_type,
            word_count=word_count,
        )
