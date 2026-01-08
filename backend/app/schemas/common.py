"""
Common Pydantic schemas used across the application.
"""

from typing import Generic, TypeVar, Optional
from pydantic import BaseModel, Field


T = TypeVar("T")


class SuccessResponse(BaseModel):
    """Standard success response."""

    success: bool = True
    message: str


class PaginationMeta(BaseModel):
    """Pagination metadata."""

    page: int = Field(..., ge=1)
    per_page: int = Field(..., ge=1, le=100)
    total: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response with metadata."""

    success: bool = True
    data: list[T]
    meta: PaginationMeta


class SearchFilters(BaseModel):
    """Common search/filter parameters."""

    source_id: Optional[str] = None
    tag_slug: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    sort: str = "-published_at"
