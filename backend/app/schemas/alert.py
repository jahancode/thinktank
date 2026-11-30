"""
Alert-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from typing import Literal


class AlertCreate(BaseModel):
    """Schema for creating an alert."""

    keyword: str = Field(min_length=2, max_length=255)
    keyword_fa: Optional[str] = None
    source_ids: Optional[List[UUID]] = None
    tag_ids: Optional[List[UUID]] = None
    notification_channels: List[Literal["email", "in_app"]] = Field(
        default_factory=lambda: ["in_app"], min_length=1
    )


class AlertUpdate(BaseModel):
    """Schema for updating an alert."""

    keyword: Optional[str] = Field(None, min_length=2, max_length=255)
    keyword_fa: Optional[str] = None
    source_ids: Optional[List[UUID]] = None
    tag_ids: Optional[List[UUID]] = None
    notification_channels: Optional[List[UUID]] = None
    is_active: Optional[bool] = None


class AlertResponse(BaseModel):
    """Schema for alert response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    keyword: str = Field(min_length=2, max_length=255)
    keyword_fa: Optional[str]
    source_ids: Optional[List[UUID]]
    tag_ids: Optional[List[UUID]]
    notification_channels: List[str]
    is_active: bool
    trigger_count: int
    created_at: datetime
