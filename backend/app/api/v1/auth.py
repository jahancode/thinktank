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
    ForgotPasswordRequest, ResetPasswordRequest,
)
from app.services import auth as auth_service


router = APIRouter()

from app.dependencies import get_current_user
from app.models.user import User
from pydantic import BaseModel, Field

class VerificationRequest(BaseModel):
    token: str = Field(min_length=1, max_length=4096)

@router.post('/verification')
async def request_verification(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db_session)):
    await auth_service.send_verification(db,user)
    return {'message':'Verification email sent'}

@router.post('/verify-email')
async def consume_verification(body: VerificationRequest, db: AsyncSession = Depends(get_db_session)):
    await auth_service.consume_verification(db,body.token)
    return {'message':'Email verified'}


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
    body: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Send password reset email.
    """
    await auth_service.send_password_reset_email(db, str(body.email))
    return {"message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(
    body: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Reset password using reset token.
    """
    await auth_service.reset_password(db, body.token, body.password)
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
