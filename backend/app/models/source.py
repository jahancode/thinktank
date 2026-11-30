from sqlalchemy import text

"""
Source (think tank) model with crawler configuration.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import String, Boolean, Integer, DateTime, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base
import enum


class SourceCategory(str, enum.Enum):
    """Source category enumeration."""

    US_DOMESTIC = "us_domestic"
    US_FOREIGN_POLICY = "us_foreign_policy"
    EUROPEAN = "european"
    ISRAELI = "israeli"
    OTHER = "other"


class Source(Base):
    """Think tank source model with crawler configuration."""

    __tablename__ = "sources"

    # Primary key
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )

    # Basic info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    base_url: Mapped[str] = mapped_column(Text, nullable=False)
    rss_url: Mapped[Optional[str]] = mapped_column(Text)
    logo_url: Mapped[Optional[str]] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(Text)
    category: Mapped[Optional[SourceCategory]] = mapped_column(
        SQLEnum(
            SourceCategory,
            name="source_category",
            values_callable=lambda x: [e.value for e in x],
            create_type=False,
        )
    )
    country: Mapped[Optional[str]] = mapped_column(String(100))

    # Crawler configuration (JSONB for flexibility)
    crawler_config: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
        server_default="{}",
    )
    """
    Example crawler_config structure:
    {
        "type": "scrapy" | "playwright" | "rss",
        "list_selector": "div.publication-item",
        "title_selector": "h2.title a",
        "content_selector": "div.article-body",
        "date_selector": "span.date",
        "date_format": "%B %d, %Y",
        "pagination": {
            "type": "click" | "url" | "scroll",
            "selector": "a.next-page",
            "max_pages": 5
        },
        "requires_js": false,
        "delay_seconds": 2,
        "custom_headers": {}
    }
    """

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default=text("true"),
    )
    last_crawled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_success_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    consecutive_failures: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
    )

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<Source {self.name}>"
