"""
User-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserCreate(BaseModel):
    """Schema for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    """Schema for user login."""

    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    """Schema for updating user profile."""

    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    preferred_language: Optional[str] = Field(None, pattern="^(en|fa)$")
    digest_frequency: Optional[str] = Field(
        None, pattern="^(realtime|daily|weekly|none)$"
    )
    timezone: Optional[str] = None


class UserResponse(BaseModel):
    """Schema for user response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: Optional[str]
    avatar_url: Optional[str]
    role: str
    subscription_tier: str
    subscription_status: str
    preferred_language: str
    digest_frequency: str
    is_verified: bool
    created_at: datetime
    reports_viewed_this_month: int = 0
    pdfs_downloaded_this_month: int = 0
    quota_reset_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    """Schema for JWT token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request."""

    refresh_token: str
