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
    Extract content preserving paragraph structure.
    Converts <p> tags to double-newline separated text.
    """
    if element is None:
        return ""

    # Remove unwanted nested elements
    for tag in element.find_all(["script", "style", "nav", "aside", "figure"]):
        tag.decompose()

    paragraphs = []
    for p in element.find_all(["p", "h2", "h3", "h4", "blockquote"]):
        text = p.get_text(separator=" ", strip=True)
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
