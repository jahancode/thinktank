"""Database-backed authentication with atomic refresh rotation."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Optional
from uuid import UUID, uuid4
import bcrypt
import asyncio
import jwt
from jwt import InvalidTokenError as JWTError
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from app.config import settings
from app.database import get_db
from app.models.user import User
from app.models.release import AuthSession
from app.schemas.user import UserCreate, UserLogin, TokenResponse

TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"
TOKEN_TYPE_PASSWORD_RESET = "password_reset"


def now():
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    if not 8 <= len(password) or len(password.encode("utf8")) > 72:
        raise HTTPException(
            422,
            "Password must contain at least 8 characters and at most 72 UTF-8 bytes",
        )
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())
    except (ValueError, TypeError):
        return False


def create_access_token(data: dict) -> str:
    return jwt.encode(
        {
            **data,
            "iat": now(),
            "exp": now() + timedelta(minutes=settings.access_token_expire_minutes),
            "type": TOKEN_TYPE_ACCESS,
            "jti": str(uuid4()),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(data: dict) -> tuple[str, str]:
    jti = str(uuid4())
    return jwt.encode(
        {
            **data,
            "iat": now(),
            "exp": now() + timedelta(days=settings.refresh_token_expire_days),
            "type": TOKEN_TYPE_REFRESH,
            "jti": jti,
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    ), jti


def create_password_reset_token(email: str) -> str:
    return jwt.encode(
        {
            "sub": email,
            "exp": now() + timedelta(hours=1),
            "type": TOKEN_TYPE_PASSWORD_RESET,
            "jti": str(uuid4()),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode(token, purpose):
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        return (
            payload if payload.get("type") == purpose and payload.get("sub") else None
        )
    except JWTError:
        return None


def verify_access_token(token: str) -> Optional[dict]:
    return decode(token, TOKEN_TYPE_ACCESS)


def digest(token):
    return sha256(token.encode()).hexdigest()


async def verify_refresh_token(token: str) -> Optional[dict]:
    payload = decode(token, TOKEN_TYPE_REFRESH)
    if not payload:
        return None
    async with get_db() as db:
        session = (
            await db.execute(
                select(AuthSession).where(
                    AuthSession.token_hash == digest(token),
                    AuthSession.purpose == "refresh",
                    AuthSession.consumed_at.is_(None),
                    AuthSession.expires_at > now(),
                )
            )
        ).scalar_one_or_none()
        return payload if session else None


async def issue_tokens(db, user):
    data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value,
        "tier": user.subscription_tier.value,
        "ver": user.auth_version,
    }
    refresh, _ = create_refresh_token(data)
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=digest(refresh),
            purpose="refresh",
            expires_at=now() + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    await db.flush()
    return TokenResponse(
        access_token=create_access_token(data),
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def register_user(db, user_data: UserCreate):
    email = str(user_data.email).lower()
    if (
        await db.execute(select(User.id).where(User.email == email))
    ).scalar_one_or_none():
        raise HTTPException(400, "Email already registered")
    from app.services.quota import next_month

    user = User(
        email=email,
        password_hash=await asyncio.to_thread(hash_password, user_data.password),
        full_name=user_data.full_name,
        quota_reset_at=next_month(now()),
        is_verified=False,
    )
    db.add(user)
    try:
        await db.flush()
        result = await issue_tokens(db, user)
        await db.commit()
        return result
    except IntegrityError:
        await db.rollback()
        raise HTTPException(400, "Email already registered")


async def login_user(db, credentials: UserLogin):
    user = (
        await db.execute(
            select(User).where(User.email == str(credentials.email).lower())
        )
    ).scalar_one_or_none()
    # Equal-cost hashing prevents trivial account enumeration by response timing.
    if not user or not user.password_hash:
        await asyncio.to_thread(bcrypt.hashpw, b"invalid-password", bcrypt.gensalt())
        raise HTTPException(401, "Incorrect email or password")
    if not await asyncio.to_thread(
        verify_password, credentials.password, user.password_hash
    ):
        raise HTTPException(401, "Incorrect email or password")
    if not user.is_active:
        raise HTTPException(403, "Account is inactive")
    user.last_login_at = now()
    result = await issue_tokens(db, user)
    await db.commit()
    return result


async def refresh_access_token(refresh_token: str):
    payload = decode(refresh_token, TOKEN_TYPE_REFRESH)
    if not payload:
        raise HTTPException(401, "Invalid or expired refresh token")
    async with get_db() as db:
        # Conditional UPDATE is the single-use claim: concurrent requests cannot both win.
        user_id = (
            await db.execute(
                update(AuthSession)
                .where(
                    AuthSession.token_hash == digest(refresh_token),
                    AuthSession.purpose == "refresh",
                    AuthSession.consumed_at.is_(None),
                    AuthSession.expires_at > now(),
                )
                .values(consumed_at=now())
                .returning(AuthSession.user_id)
            )
        ).scalar_one_or_none()
        if not user_id:
            raise HTTPException(401, "Invalid or expired refresh token")
        user = (
            await db.execute(select(User).where(User.id == user_id).with_for_update())
        ).scalar_one()
        if not user.is_active or payload.get("ver", 0) != user.auth_version:
            raise HTTPException(401, "Session no longer valid")
        return await issue_tokens(db, user)


async def revoke_refresh_token(refresh_token: str):
    if not decode(refresh_token, TOKEN_TYPE_REFRESH):
        return
    async with get_db() as db:
        await db.execute(
            update(AuthSession)
            .where(
                AuthSession.token_hash == digest(refresh_token),
                AuthSession.purpose == "refresh",
            )
            .values(consumed_at=now())
        )


async def send_password_reset_email(db, email: str):
    from app.services.email import send_password_reset_email as deliver

    if not settings.resend_api_key:
        raise HTTPException(503, "Password recovery email is temporarily unavailable")
    user = (
        await db.execute(
            select(User).where(User.email == email.lower(), User.is_active == True)
        )
    ).scalar_one_or_none()
    if not user:
        return
    token = create_password_reset_token(user.email)
    session = AuthSession(
        user_id=user.id,
        token_hash=digest(token),
        purpose="reset",
        expires_at=now() + timedelta(hours=1),
    )
    db.add(session)
    await db.commit()
    try:
        await deliver(
            user.email,
            f"{settings.frontend_url}/reset-password?token={token}",
            user.full_name,
        )
    except Exception:
        # Delivery failure is not reported as success by the UI; token is invalidated.
        session.consumed_at = now()
        await db.commit()
        raise HTTPException(503, "Password recovery email is temporarily unavailable")


async def reset_password(db, token: str, new_password: str):
    if not decode(token, TOKEN_TYPE_PASSWORD_RESET):
        raise HTTPException(400, "Invalid or expired reset token")
    password_hash = await asyncio.to_thread(hash_password, new_password)
    user_id = (
        await db.execute(
            update(AuthSession)
            .where(
                AuthSession.token_hash == digest(token),
                AuthSession.purpose == "reset",
                AuthSession.consumed_at.is_(None),
                AuthSession.expires_at > now(),
            )
            .values(consumed_at=now())
            .returning(AuthSession.user_id)
        )
    ).scalar_one_or_none()
    if not user_id:
        raise HTTPException(400, "Reset token has expired or already been used")
    await db.execute(
        update(User)
        .where(User.id == user_id)
        .values(password_hash=password_hash, auth_version=User.auth_version + 1)
    )
    await db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user_id)
        .values(consumed_at=now())
    )
    await db.commit()


async def verify_email(db, user_id: UUID):
    # Only invoked after consuming a verification token by the API.
    await db.execute(update(User).where(User.id == user_id).values(is_verified=True))


async def send_verification(db, user):
    from app.services.email import send_verification_email

    if not settings.resend_api_key:
        raise HTTPException(503, "Email delivery is not configured")
    if user.is_verified:
        return
    token = jwt.encode(
        {
            "sub": str(user.id),
            "type": "verification",
            "jti": str(uuid4()),
            "exp": now() + timedelta(hours=24),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=digest(token),
            purpose="verification",
            expires_at=now() + timedelta(hours=24),
        )
    )
    await db.commit()
    try:
        await send_verification_email(
            user.email,
            f"{settings.frontend_url}/verify-email?token={token}",
            user.full_name,
        )
    except Exception:
        raise HTTPException(
            503, "Verification email delivery failed; please retry later"
        )


async def consume_verification(db, token):
    if not decode(token, "verification"):
        raise HTTPException(400, "Invalid or expired verification link")
    user_id = (
        await db.execute(
            update(AuthSession)
            .where(
                AuthSession.token_hash == digest(token),
                AuthSession.purpose == "verification",
                AuthSession.consumed_at.is_(None),
                AuthSession.expires_at > now(),
            )
            .values(consumed_at=now())
            .returning(AuthSession.user_id)
        )
    ).scalar_one_or_none()
    if not user_id:
        raise HTTPException(400, "Verification link expired or already used")
    await verify_email(db, user_id)
    await db.commit()
