"""
Alert-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class AlertCreate(BaseModel):
    """Schema for creating an alert."""

    keyword: str
    keyword_fa: Optional[str] = None
    source_ids: Optional[List[str]] = None
    tag_ids: Optional[List[str]] = None
    notification_channels: List[str] = ["email"]


class AlertUpdate(BaseModel):
    """Schema for updating an alert."""

    keyword: Optional[str] = None
    keyword_fa: Optional[str] = None
    source_ids: Optional[List[str]] = None
    tag_ids: Optional[List[str]] = None
    notification_channels: Optional[List[str]] = None
    is_active: Optional[bool] = None


class AlertResponse(BaseModel):
    """Schema for alert response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    keyword: str
    keyword_fa: Optional[str]
    source_ids: Optional[List[str]]
    tag_ids: Optional[List[str]]
    notification_channels: List[str]
    is_active: bool
    trigger_count: int
    created_at: datetime
