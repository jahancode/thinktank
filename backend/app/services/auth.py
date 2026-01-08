"""
Authentication service for user registration, login, and JWT management.
Complete implementation with token rotation, revocation, and password reset.
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4, UUID
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.config import settings
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, TokenResponse
from app.utils.redis_client import get_redis
from app.utils.logger import logger


# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# Token type constants
TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"
TOKEN_TYPE_PASSWORD_RESET = "password_reset"

# Redis key prefixes
REDIS_PREFIX_REFRESH_TOKEN = "refresh_token:"
REDIS_PREFIX_REVOKED_TOKEN = "revoked_token:"
REDIS_PREFIX_RESET_TOKEN = "reset_token:"


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": TOKEN_TYPE_ACCESS,
    })
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(data: dict) -> tuple[str, str]:
    """
    Create a JWT refresh token with a unique JTI.
    Returns tuple of (token, jti).
    """
    to_encode = data.copy()
    jti = str(uuid4())
    expire = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)

    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": TOKEN_TYPE_REFRESH,
        "jti": jti,
    })

    token = jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, jti


def create_password_reset_token(email: str) -> str:
    """Create a password reset token."""
    expire = datetime.utcnow() + timedelta(hours=1)
    to_encode = {
        "sub": email,
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": TOKEN_TYPE_PASSWORD_RESET,
        "jti": str(uuid4()),
    }
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def verify_access_token(token: str) -> Optional[dict]:
    """Verify and decode an access token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )

        if payload.get("type") != TOKEN_TYPE_ACCESS:
            logger.warning("Invalid token type for access token")
            return None

        return payload
    except JWTError as e:
        logger.warning(f"JWT verification failed: {e}")
        return None


async def verify_refresh_token(token: str) -> Optional[dict]:
    """Verify and decode a refresh token, checking revocation."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )

        if payload.get("type") != TOKEN_TYPE_REFRESH:
            logger.warning("Invalid token type for refresh token")
            return None

        # Check if token is revoked
        jti = payload.get("jti")
        if jti:
            redis = await get_redis()
            is_revoked = await redis.exists(f"{REDIS_PREFIX_REVOKED_TOKEN}{jti}")
            if is_revoked:
                logger.warning(f"Refresh token {jti} has been revoked")
                return None

        return payload
    except JWTError as e:
        logger.warning(f"JWT verification failed: {e}")
        return None


async def register_user(db: AsyncSession, user_data: UserCreate) -> TokenResponse:
    """Register a new user."""
    # Check if user already exists
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create new user
    user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        full_name=user_data.full_name,
        is_verified=False,
        quota_reset_at=datetime.utcnow() + timedelta(days=30),
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    logger.info(f"New user registered: {user.email}")

    # Generate tokens
    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value,
        "tier": user.subscription_tier.value,
    }

    access_token = create_access_token(token_data)
    refresh_token, jti = create_refresh_token(token_data)

    # Store refresh token in Redis
    redis = await get_redis()
    await redis.set(
        f"{REDIS_PREFIX_REFRESH_TOKEN}{jti}",
        str(user.id),
        ttl=settings.refresh_token_expire_days * 24 * 60 * 60,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def login_user(db: AsyncSession, credentials: UserLogin) -> TokenResponse:
    """Authenticate user and return JWT tokens."""
    # Find user by email
    result = await db.execute(
        select(User).where(User.email == credentials.email)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify password
    if not user.password_hash or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )

    # Update last login
    user.last_login_at = datetime.utcnow()
    await db.commit()

    logger.info(f"User logged in: {user.email}")

    # Generate tokens
    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value,
        "tier": user.subscription_tier.value,
    }

    access_token = create_access_token(token_data)
    refresh_token, jti = create_refresh_token(token_data)

    # Store refresh token in Redis
    redis = await get_redis()
    await redis.set(
        f"{REDIS_PREFIX_REFRESH_TOKEN}{jti}",
        str(user.id),
        ttl=settings.refresh_token_expire_days * 24 * 60 * 60,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def refresh_access_token(refresh_token: str) -> TokenResponse:
    """Refresh access token using refresh token with rotation."""
    # Verify refresh token
    payload = await verify_refresh_token(refresh_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Revoke old refresh token (token rotation)
    old_jti = payload.get("jti")
    if old_jti:
        redis = await get_redis()
        await redis.set(
            f"{REDIS_PREFIX_REVOKED_TOKEN}{old_jti}",
            "revoked",
            ttl=settings.refresh_token_expire_days * 24 * 60 * 60,
        )
        await redis.delete(f"{REDIS_PREFIX_REFRESH_TOKEN}{old_jti}")

    # Generate new tokens
    token_data = {
        "sub": payload["sub"],
        "email": payload["email"],
        "role": payload["role"],
        "tier": payload["tier"],
    }

    access_token = create_access_token(token_data)
    new_refresh_token, new_jti = create_refresh_token(token_data)

    # Store new refresh token
    redis = await get_redis()
    await redis.set(
        f"{REDIS_PREFIX_REFRESH_TOKEN}{new_jti}",
        payload["sub"],
        ttl=settings.refresh_token_expire_days * 24 * 60 * 60,
    )

    logger.info(f"Token refreshed for user: {payload['email']}")

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def revoke_refresh_token(refresh_token: str) -> None:
    """Revoke a refresh token (logout)."""
    try:
        payload = jwt.decode(
            refresh_token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )

        jti = payload.get("jti")
        if jti:
            redis = await get_redis()
            await redis.set(
                f"{REDIS_PREFIX_REVOKED_TOKEN}{jti}",
                "revoked",
                ttl=settings.refresh_token_expire_days * 24 * 60 * 60,
            )
            await redis.delete(f"{REDIS_PREFIX_REFRESH_TOKEN}{jti}")
            logger.info(f"Refresh token revoked: {jti}")
    except JWTError:
        pass


async def send_password_reset_email(db: AsyncSession, email: str) -> None:
    """Send password reset email to user."""
    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()

    if not user:
        logger.info(f"Password reset requested for non-existent email: {email}")
        return

    # Generate reset token
    reset_token = create_password_reset_token(email)

    # Store token in Redis (1 hour expiry)
    redis = await get_redis()
    token_key = f"{REDIS_PREFIX_RESET_TOKEN}{reset_token}"
    await redis.set(token_key, str(user.id), ttl=3600)

    # Log reset link (in production, send via email)
    reset_link = f"http://localhost:3000/reset-password?token={reset_token}"
    logger.info(f"Password reset link for {email}: {reset_link}")


async def reset_password(db: AsyncSession, token: str, new_password: str) -> None:
    """Reset user password using reset token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )

        if payload.get("type") != TOKEN_TYPE_PASSWORD_RESET:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reset token"
            )

        email = payload.get("sub")
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reset token"
            )

        # Check if token exists in Redis
        redis = await get_redis()
        token_key = f"{REDIS_PREFIX_RESET_TOKEN}{token}"
        user_id = await redis.get(token_key)

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reset token has expired or already been used"
            )

        # Find user
        result = await db.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Update password
        user.password_hash = hash_password(new_password)
        await db.commit()

        # Delete token from Redis (one-time use)
        await redis.delete(token_key)

        logger.info(f"Password reset successful for user: {email}")

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )


async def verify_email(db: AsyncSession, user_id: UUID) -> None:
    """Mark user's email as verified."""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user:
        user.is_verified = True
        await db.commit()
        logger.info(f"Email verified for user: {user.email}")
