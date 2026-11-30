"""
User-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator


class UserCreate(BaseModel):
    """Schema for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8)

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value):
        if len(value.encode("utf8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value

    full_name: Optional[str] = Field(None, max_length=255)


class UserLogin(BaseModel):
    """Schema for user login."""

    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    """Schema for updating user profile."""

    full_name: Optional[str] = Field(None, max_length=255)
    avatar_url: Optional[str] = Field(None, max_length=2000)
    preferred_language: Optional[str] = Field(None, pattern="^(en|fa)$")
    digest_frequency: Optional[str] = Field(
        None, pattern="^(daily|weekly|none)$"
    )
    timezone: Optional[str] = None
    notification_preferences: Optional[dict[str, bool]] = None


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
    notification_preferences: dict = {}
    user_interests: list[str] = []


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1, max_length=4096)
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value):
        if len(value.encode("utf8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value


class TokenResponse(BaseModel):
    """Schema for JWT token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request."""

    refresh_token: str
