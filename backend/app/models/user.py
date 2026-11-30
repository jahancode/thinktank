from sqlalchemy import text

"""
User model with authentication, subscriptions, and quotas.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    BigInteger,
    DateTime,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base
import enum


class UserRole(str, enum.Enum):
    """User role enumeration."""

    USER = "user"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class SubscriptionTier(str, enum.Enum):
    """Subscription tier enumeration."""

    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class SubscriptionStatus(str, enum.Enum):
    """Subscription status enumeration."""

    ACTIVE = "active"
    CANCELLED = "cancelled"
    PAST_DUE = "past_due"
    TRIALING = "trialing"


class DigestFrequency(str, enum.Enum):
    """Digest frequency enumeration."""

    REALTIME = "realtime"
    DAILY = "daily"
    WEEKLY = "weekly"
    NONE = "none"


class User(Base):
    """User model for authentication and profile management."""

    __tablename__ = "users"

    # Primary key
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )

    # Authentication
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[Optional[str]] = mapped_column(
        String(255)
    )  # NULL for OAuth users
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    avatar_url: Mapped[Optional[str]] = mapped_column(String)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(
            UserRole,
            name="user_role",
            values_callable=lambda x: [e.value for e in x],
            create_type=False,
        ),
        default=UserRole.USER,
        nullable=False,
        server_default=text("'user'::user_role"),
    )

    # Subscription
    subscription_tier: Mapped[SubscriptionTier] = mapped_column(
        SQLEnum(
            SubscriptionTier,
            name="subscription_tier",
            values_callable=lambda x: [e.value for e in x],
            create_type=False,
        ),
        default=SubscriptionTier.FREE,
        nullable=False,
        server_default=text("'free'::subscription_tier"),
    )
    subscription_status: Mapped[SubscriptionStatus] = mapped_column(
        SQLEnum(
            SubscriptionStatus,
            name="subscription_status",
            values_callable=lambda x: [e.value for e in x],
            create_type=False,
        ),
        default=SubscriptionStatus.ACTIVE,
        nullable=False,
        server_default=text("'active'::subscription_status"),
    )
    subscription_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True)
    )
    subscription_ends_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True)
    )
    stripe_customer_id: Mapped[Optional[str]] = mapped_column(String(255))
    stripe_subscription_id: Mapped[Optional[str]] = mapped_column(String(255))

    # Preferences
    preferred_language: Mapped[str] = mapped_column(
        String(10),
        default="fa",
        server_default=text("'fa'::character varying"),
    )
    digest_frequency: Mapped[DigestFrequency] = mapped_column(
        SQLEnum(
            DigestFrequency,
            name="digest_frequency",
            values_callable=lambda x: [e.value for e in x],
            create_type=False,
        ),
        default=DigestFrequency.DAILY,
        nullable=False,
        server_default=text("'daily'::digest_frequency"),
    )
    timezone: Mapped[str] = mapped_column(
        String(50),
        default="Asia/Tehran",
        server_default=text("'Asia/Tehran'::character varying"),
    )
    auth_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    user_interests: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}"
    )
    notification_preferences: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default="{}"
    )
    source_preferences: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default="{}"
    )

    # Quotas (reset monthly)
    reports_viewed_this_month: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
    )
    pdfs_downloaded_this_month: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
    )
    api_calls_this_month: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
    )
    quota_reset_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # OAuth
    google_id: Mapped[Optional[str]] = mapped_column(String(255), unique=True)

    # Telegram integration
    telegram_chat_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    telegram_username: Mapped[Optional[str]] = mapped_column(String(255))
    telegram_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
    )

    # Metadata
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default=text("true"),
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        server_default=text("false"),
    )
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
        return f"<User {self.email}>"
