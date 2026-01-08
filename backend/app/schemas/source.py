"""
Source-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class SourceResponse(BaseModel):
    """Schema for source response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    base_url: str
    logo_url: Optional[str]
    description: Optional[str]
    category: Optional[str]
    country: Optional[str]
    is_active: bool
    last_crawled_at: Optional[datetime]
    created_at: datetime
