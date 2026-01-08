"""
Authentication endpoints: login, register, OAuth, password reset.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.schemas.user import (
    UserCreate,
    UserLogin,
    TokenResponse,
    RefreshTokenRequest,
)
from app.services import auth as auth_service


router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Register a new user account.

    Returns:
        Access and refresh tokens
    """
    return await auth_service.register_user(db, user_data)


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Authenticate user and return JWT tokens.

    Returns:
        Access and refresh tokens
    """
    return await auth_service.login_user(db, credentials)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
):
    """
    Refresh access token using refresh token.

    Returns:
        New access and refresh tokens
    """
    return await auth_service.refresh_access_token(refresh_data.refresh_token)


@router.post("/logout")
async def logout(
    refresh_data: RefreshTokenRequest,
):
    """
    Logout user by revoking refresh token.
    """
    await auth_service.revoke_refresh_token(refresh_data.refresh_token)
    return {"message": "Successfully logged out"}


@router.post("/forgot-password")
async def forgot_password(
    email: str,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Send password reset email.
    """
    await auth_service.send_password_reset_email(db, email)
    return {"message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(
    token: str,
    new_password: str,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Reset password using reset token.
    """
    await auth_service.reset_password(db, token, new_password)
    return {"message": "Password successfully reset"}


# OAuth endpoints (to be implemented)
@router.get("/google")
async def google_oauth_init():
    """Initiate Google OAuth flow."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Google OAuth not yet implemented",
    )


@router.get("/google/callback")
async def google_oauth_callback():
    """Handle Google OAuth callback."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Google OAuth not yet implemented",
    )
