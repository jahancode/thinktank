"""
User saved reports model for bookmarking.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import DateTime, Text, String, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base


class UserSavedReport(Base):
    """User saved/bookmarked report model."""

    __tablename__ = "user_saved_reports"
    __table_args__ = (
        UniqueConstraint("user_id", "report_id", name="uq_user_saved_reports"),
    )

    # Primary key
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )

    # Foreign keys
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    report_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Optional notes
    notes: Mapped[Optional[str]] = mapped_column(Text)
    folder: Mapped[str] = mapped_column(
        String(100), default="default", server_default="default"
    )

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<UserSavedReport user={self.user_id} report={self.report_id}>"
