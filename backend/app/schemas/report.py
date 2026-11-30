"""
Report-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, ConfigDict

from app.schemas.common import PaginatedResponse


class SourceBrief(BaseModel):
    """Brief source info for embedding in reports."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    logo_url: Optional[str] = None
    category: Optional[str] = None
    country: Optional[str] = None


class TagBrief(BaseModel):
    """Brief tag info for embedding in reports."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name_en: str
    name_fa: Optional[str] = None
    slug: str
    category: Optional[str] = None


class ReportResponse(BaseModel):
    """Schema for report response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    title_en: str
    title_fa: Optional[str] = None
    content_en: Optional[str] = None
    content_fa: Optional[str] = None
    summary_en: Optional[str] = None
    summary_fa: Optional[str] = None
    authors: Optional[List[str]] = None
    content_type: str
    article_type: str = "article"
    is_paid: bool
    published_at: Optional[datetime] = None
    original_url: Optional[str] = None
    status: str
    word_count: Optional[int] = None
    read_time_minutes: Optional[int] = None
    view_count: int = 0
    save_count: int = 0
    share_count: int = 0
    pdf_path: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    # Embedded relations (optional, populated when needed)
    source: Optional[SourceBrief] = None
    tags: Optional[List[TagBrief]] = None


class ReportListItem(BaseModel):
    """Lightweight report for list views."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    title_en: str
    title_fa: Optional[str] = None
    summary_en: Optional[str] = None
    summary_fa: Optional[str] = None
    authors: Optional[List[str]] = None
    content_type: str
    article_type: str = "article"
    is_paid: bool
    published_at: Optional[datetime] = None
    status: str
    word_count: Optional[int] = None
    read_time_minutes: Optional[int] = None
    view_count: int = 0
    save_count: int = 0
    created_at: datetime

    # Source info for display
    source: Optional[SourceBrief] = None
    tags: Optional[List[TagBrief]] = None
    saved_folder: Optional[str] = None
    saved_notes: Optional[str] = None


class ReportListResponse(PaginatedResponse[ReportListItem]):
    """Paginated report list response."""

    pass


class ReportDetailResponse(BaseModel):
    """Full report detail response."""

    success: bool = True
    data: ReportResponse
