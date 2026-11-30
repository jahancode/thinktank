"""
Utility functions shared across all crawler parsers.
"""

import re
from datetime import datetime
from typing import Optional

from bs4 import BeautifulSoup, Tag


def clean_html(html: str) -> str:
    """Strip HTML tags and normalize whitespace."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove script and style elements
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    text = soup.get_text(separator=" ")
    # Collapse multiple whitespace/newlines
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_text(element: Optional[Tag]) -> str:
    """Extract clean text from a BeautifulSoup element."""
    if element is None:
        return ""
    return element.get_text(separator=" ", strip=True)


def extract_content(element: Optional[Tag]) -> str:
    """
    Extract content preserving paragraph structure and inline images.
    Converts <p> tags to double-newline separated text.
    Images are preserved as markdown: ![alt](src)
    """
    if element is None:
        return ""

    # Remove unwanted nested elements (but NOT figure/img)
    for tag in element.find_all(["script", "style", "nav", "aside"]):
        tag.decompose()

    # Walk through content elements in document order
    paragraphs = []
    seen_images = set()

    for child in element.descendants:
        if not isinstance(child, Tag):
            continue

        # Handle images (both standalone and in <figure>)
        if child.name == "img":
            src = child.get("src") or child.get("data-src") or ""
            if not src or src in seen_images:
                continue
            # Skip tiny icons, avatars, tracking pixels
            width = child.get("width", "")
            if width and str(width).isdigit() and int(width) < 100:
                continue
            seen_images.add(src)
            alt = child.get("alt", "").strip()
            # Check for figcaption in parent figure
            parent = child.parent
            if parent and parent.name == "figure":
                caption_el = parent.find("figcaption")
                if caption_el:
                    alt = caption_el.get_text(strip=True) or alt
            if src:
                paragraphs.append(f"![{alt}]({src})")
            continue

        # Skip elements we already processed via their children
        if child.name == "figure":
            continue

        # Handle text elements
        if child.name in ("p", "h2", "h3", "h4", "blockquote", "li"):
            # Skip if this element is inside another tracked element
            if child.find_parent(["p", "h2", "h3", "h4", "blockquote"]):
                continue
            text = child.get_text(separator=" ", strip=True)
            if text and len(text) > 10:
                paragraphs.append(text)

    if paragraphs:
        return "\n\n".join(paragraphs)

    # Fallback: get all text
    return element.get_text(separator="\n", strip=True)


def parse_date(date_str: str, formats: Optional[list[str]] = None) -> Optional[datetime]:
    """
    Parse a date string trying multiple common formats.

    Returns None if no format matches.
    """
    if not date_str:
        return None

    date_str = date_str.strip()

    # Try ISO format first
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        pass

    # Handle YYYY/M/D format (no leading zeros, e.g. "2026/2/13")
    slash_match = re.match(r"^(\d{4})/(\d{1,2})/(\d{1,2})$", date_str)
    if slash_match:
        try:
            return datetime(
                int(slash_match.group(1)),
                int(slash_match.group(2)),
                int(slash_match.group(3)),
            )
        except ValueError:
            pass

    default_formats = formats or [
        "%B %d, %Y",           # January 15, 2025
        "%b %d, %Y",           # Jan 15, 2025
        "%Y-%m-%d",            # 2025-01-15
        "%d %B %Y",            # 15 January 2025
        "%d %b %Y",            # 15 Jan 2025
        "%m/%d/%Y",            # 01/15/2025
        "%Y/%m/%d",            # 2025/01/15
        "%B %Y",               # January 2025
        "%d.%m.%Y",            # 15.01.2025
        "%Y-%m-%dT%H:%M:%S",   # 2025-01-15T10:30:00
        "%Y-%m-%dT%H:%M:%SZ",  # 2025-01-15T10:30:00Z
        "%a, %d %b %Y %H:%M:%S %Z",  # RFC 822: Tue, 24 Feb 2026 17:41:35 GMT
        "%a, %d %b %Y %H:%M:%S %z",  # RFC 822 with offset
    ]

    for fmt in default_formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    return None


def calculate_read_time(text: str, wpm: int = 200) -> int:
    """Calculate estimated reading time in minutes."""
    word_count = len(text.split())
    minutes = max(1, round(word_count / wpm))
    return minutes


def calculate_word_count(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def normalize_url(url: str, base_url: str) -> str:
    """Ensure a URL is absolute by prepending base_url if needed."""
    if not url:
        return ""
    if url.startswith("http"):
        return url
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("/"):
        return base_url.rstrip("/") + url
    return base_url.rstrip("/") + "/" + url


# URL path segments that indicate non-article content types
_URL_TYPE_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"/events?/", re.IGNORECASE), "event"),
    (re.compile(r"/podcasts?/", re.IGNORECASE), "podcast"),
    (re.compile(r"/videos?/", re.IGNORECASE), "video"),
    (re.compile(r"/webinars?/", re.IGNORECASE), "video"),
    (re.compile(r"/commentary/", re.IGNORECASE), "commentary"),
    (re.compile(r"/op-?eds?/", re.IGNORECASE), "commentary"),
]


def detect_article_type(url: str, label: str = "") -> str:
    """
    Detect the article type from URL path segments and optional label text.

    Returns one of: 'article', 'event', 'podcast', 'video', 'commentary'.
    """
    # Check URL patterns first (most reliable)
    for pattern, article_type in _URL_TYPE_PATTERNS:
        if pattern.search(url):
            return article_type

    # Check label keywords if provided
    if label:
        label_lower = label.lower().strip()
        if "event" in label_lower or "conference" in label_lower or "symposium" in label_lower:
            return "event"
        if "podcast" in label_lower:
            return "podcast"
        if "video" in label_lower or "webinar" in label_lower:
            return "video"
        if "commentary" in label_lower or "op-ed" in label_lower:
            return "commentary"

    return "article"
