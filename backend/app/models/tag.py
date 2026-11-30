from sqlalchemy import text

"""
Tag models for categorization and report-tag relationships.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import String, Integer, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base


class Tag(Base):
    """Tag model for categorizing reports."""

    __tablename__ = "tags"

    # Primary key
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )

    # Bilingual names
    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_fa: Mapped[Optional[str]] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )

    # Category: 'region', 'topic', 'policy_area'
    category: Mapped[Optional[str]] = mapped_column(String(50), index=True)

    # Hierarchical support
    parent_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tags.id")
    )

    # Usage statistics
    usage_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
    )

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Tag {self.name_en}>"


class ReportTag(Base):
    """Many-to-many relationship between reports and tags with AI confidence."""

    __tablename__ = "report_tags"

    # Composite primary key
    report_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("reports.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    )

    # AI-assigned confidence score
    confidence: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
        server_default=text("'1'::double precision"),
    )

    # Manual override flag
    is_manual: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        server_default=text("false"),
    )

    def __repr__(self) -> str:
        return f"<ReportTag report={self.report_id} tag={self.tag_id}>"
