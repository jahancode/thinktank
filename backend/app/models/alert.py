from sqlalchemy import text

"""
User alert model for keyword monitoring.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import String, Boolean, Integer, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base
import enum


class NotificationType(str, enum.Enum):
    """Notification channel enumeration."""

    EMAIL = "email"
    TELEGRAM = "telegram"
    PUSH = "push"
    IN_APP = "in_app"


class UserAlert(Base):
    """User keyword alert model."""

    __tablename__ = "user_alerts"

    # Primary key
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )

    # Foreign key
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Alert configuration
    keyword: Mapped[str] = mapped_column(String(255), nullable=False)
    keyword_fa: Mapped[Optional[str]] = mapped_column(
        String(255)
    )  # Optional Persian translation

    # Filters
    source_ids: Mapped[Optional[list[UUID]]] = mapped_column(
        ARRAY(UUID(as_uuid=True))
    )  # Empty = all sources
    tag_ids: Mapped[Optional[list[UUID]]] = mapped_column(
        ARRAY(UUID(as_uuid=True))
    )  # Optional tag filter

    # Notification channels
    notification_channels: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        default=["email"],
        nullable=False,
        server_default=text("ARRAY['email'::character varying]"),
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default=text("true"),
    )
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True)
    )
    trigger_count: Mapped[int] = mapped_column(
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
        return f"<UserAlert user={self.user_id} keyword={self.keyword}>"
