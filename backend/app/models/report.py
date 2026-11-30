from sqlalchemy import Index
from sqlalchemy import text

"""
Report model for think tank publications with translations.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4
from decimal import Decimal

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    DateTime,
    Text,
    Numeric,
    ForeignKey,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base
import enum


class ContentType(str, enum.Enum):
    """Content type enumeration."""

    FULL = "full"
    SUMMARY = "summary"
    ABSTRACT = "abstract"


class ReportStatus(str, enum.Enum):
    """Report processing status enumeration."""

    PENDING = "pending"
    PROCESSING = "processing"
    TRANSLATED = "translated"
    FAILED = "failed"
    ARCHIVED = "archived"


class Report(Base):
    """Report model for think tank publications."""

    __tablename__ = "reports"
    __table_args__ = (
        Index("ix_reports_search_vector", "search_vector", postgresql_using="gin"),
    )

    # Primary key
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )

    # Foreign key
    source_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sources.id"), nullable=False, index=True
    )

    # Original content
    original_url: Mapped[str] = mapped_column(
        Text, unique=True, nullable=False, index=True
    )
    title_en: Mapped[str] = mapped_column(Text, nullable=False)
    content_en: Mapped[Optional[str]] = mapped_column(Text)
    summary_en: Mapped[Optional[str]] = mapped_column(Text)
    authors: Mapped[Optional[list[str]]] = mapped_column(ARRAY(Text))

    # Translated content
    title_fa: Mapped[Optional[str]] = mapped_column(Text)
    content_fa: Mapped[Optional[str]] = mapped_column(Text)
    summary_fa: Mapped[Optional[str]] = mapped_column(Text)

    # Metadata
    content_type: Mapped[ContentType] = mapped_column(
        SQLEnum(
            ContentType,
            name="content_type",
            values_callable=lambda x: [e.value for e in x],
            create_type=False,
        ),
        default=ContentType.FULL,
        nullable=False,
        server_default=text("'full'::content_type"),
    )
    article_type: Mapped[str] = mapped_column(
        String(50),
        default="article",
        nullable=False,
        index=True,
        server_default=text("'article'::character varying"),
    )
    is_paid: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        server_default=text("false"),
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), index=True
    )
    scraped_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Processing status
    status: Mapped[ReportStatus] = mapped_column(
        SQLEnum(
            ReportStatus,
            name="report_status",
            values_callable=lambda x: [e.value for e in x],
            create_type=False,
        ),
        default=ReportStatus.PENDING,
        nullable=False,
        index=True,
        server_default=text("'pending'::report_status"),
    )
    translation_model: Mapped[Optional[str]] = mapped_column(String(50))
    translation_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6))
    processing_error: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
    )

    # Generated assets
    pdf_path: Mapped[Optional[str]] = mapped_column(Text)
    pdf_generated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True)
    )
    thumbnail_url: Mapped[Optional[str]] = mapped_column(Text)

    # Analytics
    word_count: Mapped[Optional[int]] = mapped_column(Integer)
    read_time_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    view_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
    )
    save_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
    )
    share_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
    )

    # Relationships
    source = relationship("Source", lazy="selectin")

    # Search optimization (PostgreSQL full-text search)
    search_vector: Mapped[Optional[str]] = mapped_column(TSVECTOR)

    # Timestamps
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
        return f"<Report {self.title_en[:50]}>"
