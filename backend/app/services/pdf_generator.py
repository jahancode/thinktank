"""
PDF generation service using WeasyPrint for RTL Persian reports.

Generates professional bilingual PDFs with Vazir font and uploads to MinIO.
"""

import logging
import re
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from weasyprint import HTML
from weasyprint.urls import URLFetcher, URLFetcherResponse
from weasyprint.text.fonts import FontConfiguration
from minio import Minio

from app.config import settings

logger = logging.getLogger(__name__)

# Paths
BASE_DIR = Path(__file__).parent.parent.parent  # backend/
TEMPLATES_DIR = BASE_DIR / "templates" / "pdf"
STATIC_DIR = BASE_DIR / "static"
FONTS_DIR = STATIC_DIR / "fonts"


class RestrictedURLFetcher(URLFetcher):
    def fetch(self, url, headers=None):
        """Only packaged fonts and explicitly configured HTTPS image hosts are readable."""
        from urllib.parse import urlparse, unquote
        import ipaddress
        import socket

        parsed = urlparse(url)
        if parsed.scheme == "file":
            path = Path(
                unquote(
                    parsed.path.lstrip("/")
                    if __import__("os").name == "nt"
                    else parsed.path
                )
            ).resolve()
            if path.is_relative_to(FONTS_DIR.resolve()):
                return super().fetch(url, headers)
            raise ValueError("Local resource is not a packaged font")
        if (
            parsed.scheme != "https"
            or parsed.hostname not in settings.pdf_resource_hosts
        ):
            raise ValueError("PDF resource host is not allowed")
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or 443)
        if not addresses or any(
            not ipaddress.ip_address(a[4][0]).is_global for a in addresses
        ):
            raise ValueError("Private network resources are forbidden")
        import httpx

        with httpx.Client(timeout=10, follow_redirects=False) as client:
            with client.stream("GET", url) as response:
                response.raise_for_status()
                if response.is_redirect:
                    raise ValueError("PDF resource redirects are forbidden")
                content = bytearray()
                for chunk in response.iter_bytes():
                    content.extend(chunk)
                    if len(content) > 5_000_000:
                        raise ValueError("PDF resource exceeds size limit")
                return URLFetcherResponse(
                    url,
                    body=bytes(content),
                    headers={
                        "Content-Type": response.headers.get(
                            "content-type", "application/octet-stream"
                        )
                    },
                )


# Regex patterns
_MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_MD_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)
_MD_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_MD_ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")


def _markdown_to_html(text: str) -> Markup:
    """Jinja2 filter: convert markdown to HTML (headings, images, bold, italic, line breaks)."""
    from markupsafe import escape

    # Process line by line to handle headings and block-level elements
    lines = text.split("\n")
    html_parts: list[str] = []
    in_paragraph = False

    for line in lines:
        stripped = line.strip()

        # Empty line = paragraph break
        if not stripped:
            if in_paragraph:
                html_parts.append("</p>")
                in_paragraph = False
            continue

        # Heading: # Title, ## Subtitle, ### Sub-subtitle
        heading_match = _MD_HEADING_RE.match(stripped)
        if heading_match:
            if in_paragraph:
                html_parts.append("</p>")
                in_paragraph = False
            level = len(heading_match.group(1))
            heading_text = str(escape(heading_match.group(2)))
            heading_text = _inline_format(heading_text)
            html_parts.append(
                f'<h{level} class="pdf-heading">{heading_text}</h{level}>'
            )
            continue

        # Image-only line: ![alt](src)
        img_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if img_match:
            if in_paragraph:
                html_parts.append("</p>")
                in_paragraph = False
            alt = str(escape(img_match.group(1)))
            src = str(escape(img_match.group(2)))
            html_parts.append(
                f'<figure class="pdf-figure"><img src="{src}" alt="{alt}"></figure>'
            )
            continue

        # Normal text line
        escaped_line = str(escape(stripped))
        # Handle inline images
        escaped_line = _MD_IMAGE_RE.sub(
            lambda m: (
                f'</p><figure class="pdf-figure"><img src="{escape(m.group(2))}" alt="{escape(m.group(1))}"></figure><p>'
            ),
            escaped_line,
        )
        escaped_line = _inline_format(escaped_line)

        if not in_paragraph:
            html_parts.append(f"<p>{escaped_line}")
            in_paragraph = True
        else:
            html_parts.append(f"<br>{escaped_line}")

    if in_paragraph:
        html_parts.append("</p>")

    return Markup("\n".join(html_parts))


def _inline_format(text: str) -> str:
    """Apply inline markdown formatting (bold, italic)."""
    text = _MD_BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = _MD_ITALIC_RE.sub(r"<em>\1</em>", text)
    return text


class PDFGeneratorService:
    """
    Generate RTL Persian PDF reports using WeasyPrint + Jinja2.
    Upload to MinIO for storage and presigned URL download.
    """

    def __init__(self):
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=True,
        )
        self.jinja_env.filters["markdown_images"] = _markdown_to_html
        import urllib3

        self.minio_client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
            http_client=urllib3.PoolManager(
                timeout=urllib3.Timeout(connect=1, read=3), retries=False
            ),
        )

    def _ensure_bucket(self):
        """Create MinIO bucket if it doesn't exist."""
        try:
            if not self.minio_client.bucket_exists(settings.minio_bucket):
                self.minio_client.make_bucket(settings.minio_bucket)
                logger.info(f"Created MinIO bucket: {settings.minio_bucket}")
        except Exception as e:
            logger.warning(f"Could not check/create MinIO bucket: {e}")

    def generate_report_pdf(
        self,
        title_en: str,
        title_fa: Optional[str],
        content_fa: Optional[str],
        summary_fa: Optional[str],
        authors: Optional[list[str]],
        source_name: Optional[str],
        original_url: Optional[str],
        published_at: Optional[datetime],
    ) -> bytes:
        """
        Render a report to PDF bytes.

        Returns:
            PDF content as bytes
        """
        # Load CSS
        css_path = TEMPLATES_DIR / "style.css"
        css_content = css_path.read_text(encoding="utf-8")

        # Fix font paths to be absolute file URIs
        fonts_uri = (
            FONTS_DIR.as_uri()
            if hasattr(FONTS_DIR, "as_uri")
            else f"file:///{FONTS_DIR}"
        )
        css_content = css_content.replace(
            "url('file:///static/fonts/", f"url('{fonts_uri}/"
        )

        # Format dates
        jalali_date = self._format_jalali(published_at or datetime.utcnow())
        published_date = (published_at or datetime.utcnow()).strftime("%Y-%m-%d")

        # Render template
        template = self.jinja_env.get_template("report.html")
        html_content = template.render(
            css=Markup(css_content),
            title_en=title_en,
            title_fa=title_fa or "",
            content_fa=content_fa or "",
            summary_fa=summary_fa or "",
            authors=authors or [],
            source_name=source_name or "",
            original_url=original_url or "",
            jalali_date=jalali_date,
            published_date=published_date,
        )

        # Generate PDF
        font_config = FontConfiguration()
        pdf_bytes = HTML(
            url_fetcher=RestrictedURLFetcher(timeout=10, allow_redirects=False),
            string=html_content,
            base_url=str(STATIC_DIR),
        ).write_pdf(font_config=font_config)

        logger.info(f"Generated PDF for '{title_en[:50]}...' ({len(pdf_bytes)} bytes)")
        return pdf_bytes

    def upload_to_minio(self, pdf_bytes: bytes, filename: str) -> str:
        """
        Upload PDF bytes to MinIO.

        Args:
            pdf_bytes: PDF content
            filename: Object name in MinIO

        Returns:
            Object path in MinIO (e.g. 'pdfs/report-uuid.pdf')
        """
        self._ensure_bucket()
        object_name = f"pdfs/{filename}"
        data = BytesIO(pdf_bytes)

        self.minio_client.put_object(
            settings.minio_bucket,
            object_name,
            data,
            length=len(pdf_bytes),
            content_type="application/pdf",
        )

        logger.info(f"Uploaded PDF to MinIO: {object_name}")
        return object_name

    def get_download_url(self, pdf_path: str, expires_hours: int = 1) -> str:
        """
        Generate a presigned download URL for a PDF.

        Args:
            pdf_path: Object path in MinIO
            expires_hours: URL expiry time in hours

        Returns:
            Presigned URL string
        """
        from datetime import timedelta

        url = self.minio_client.presigned_get_object(
            settings.minio_bucket,
            pdf_path,
            expires=timedelta(hours=expires_hours),
        )
        return url

    def download_object(self, pdf_path: str) -> bytes:
        """
        Download PDF bytes directly from MinIO.

        Args:
            pdf_path: Object path in MinIO

        Returns:
            PDF content as bytes
        """
        response = self.minio_client.get_object(settings.minio_bucket, pdf_path)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def _format_jalali(self, dt: datetime) -> str:
        """
        Format a datetime as a Jalali (Persian) date string.

        Falls back to Gregorian if jdatetime is not available.
        """
        try:
            import jdatetime

            jdt = jdatetime.datetime.fromgregorian(datetime=dt)
            months = [
                "",
                "فروردین",
                "اردیبهشت",
                "خرداد",
                "تیر",
                "مرداد",
                "شهریور",
                "مهر",
                "آبان",
                "آذر",
                "دی",
                "بهمن",
                "اسفند",
            ]
            return f"{jdt.day} {months[jdt.month]} {jdt.year}"
        except ImportError:
            # Fallback: approximate conversion
            months_fa = [
                "",
                "ژانویه",
                "فوریه",
                "مارس",
                "آوریل",
                "مه",
                "ژوئن",
                "ژوئیه",
                "اوت",
                "سپتامبر",
                "اکتبر",
                "نوامبر",
                "دسامبر",
            ]
            return f"{dt.day} {months_fa[dt.month]} {dt.year}"


# Singleton
_pdf_service: Optional[PDFGeneratorService] = None


def get_pdf_service() -> PDFGeneratorService:
    """Get the singleton PDF generator service."""
    global _pdf_service
    if _pdf_service is None:
        _pdf_service = PDFGeneratorService()
    return _pdf_service
