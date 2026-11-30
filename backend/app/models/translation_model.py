from sqlalchemy import text

"""
TranslationModel - admin-managed LLM models available for translation.
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import String, Boolean, Integer, DateTime, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base


class TranslationModel(Base):
    """LLM model available for translation, managed by admins."""

    __tablename__ = "translation_models"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=text("gen_random_uuid()"),
    )

    # OpenRouter model ID (e.g. "google/gemini-2.5-flash-lite")
    model_id: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )

    display_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Provider extracted from model_id prefix (e.g. "google", "openai")
    provider: Mapped[str] = mapped_column(String(100), nullable=False)

    # Pricing per 1M tokens
    pricing_prompt: Mapped[float] = mapped_column(
        Numeric(12, 6),
        nullable=False,
        default=0,
        server_default=text("'0'::numeric"),
    )
    pricing_completion: Mapped[float] = mapped_column(
        Numeric(12, 6),
        nullable=False,
        default=0,
        server_default=text("'0'::numeric"),
    )

    context_length: Mapped[int | None] = mapped_column(Integer, nullable=True)

    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        server_default=text("true"),
    )
    is_free: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        server_default=text("false"),
    )

    sort_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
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
        return f"<TranslationModel {self.model_id}>"
