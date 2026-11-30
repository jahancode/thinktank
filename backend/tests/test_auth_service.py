"""
Tests for authentication service.
"""

import pytest
from datetime import datetime, timedelta
import jwt
from sqlalchemy import select

from app.models.user import User
from app.services import auth
from app.schemas.user import UserCreate, UserLogin
from app.config import settings
from app.models.release import AuthSession
from datetime import timezone


@pytest.fixture
def user_create_data():
    """Sample user creation data."""
    return UserCreate(
        email="test@example.com",
        password="SecurePass123!",
        full_name="Test User"
    )


@pytest.mark.asyncio
async def test_hash_password():
    """Test password hashing."""
    password = "TestPassword123!"
    hashed = auth.hash_password(password)

    assert hashed != password
    assert auth.verify_password(password, hashed)
    assert not auth.verify_password("WrongPassword", hashed)


@pytest.mark.asyncio
async def test_create_access_token():
    """Test access token creation."""
    data = {"sub": "user123", "email": "test@example.com"}
    token = auth.create_access_token(data)

    assert token is not None
    assert isinstance(token, str)

    # Decode and verify
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm]
    )

    assert payload["sub"] == "user123"
    assert payload["email"] == "test@example.com"
    assert payload["type"] == "access"
    assert "exp" in payload
    assert "iat" in payload


@pytest.mark.asyncio
async def test_create_refresh_token():
    """Test refresh token creation."""
    data = {"sub": "user123", "email": "test@example.com"}
    token, jti = auth.create_refresh_token(data)

    assert token is not None
    assert jti is not None
    assert isinstance(token, str)
    assert isinstance(jti, str)

    # Decode and verify
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm]
    )

    assert payload["sub"] == "user123"
    assert payload["type"] == "refresh"
    assert payload["jti"] == jti


@pytest.mark.asyncio
async def test_verify_access_token():
    """Test access token verification."""
    data = {"sub": "user123", "email": "test@example.com"}
    token = auth.create_access_token(data)

    payload = auth.verify_access_token(token)

    assert payload is not None
    assert payload["sub"] == "user123"
    assert payload["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_verify_invalid_token():
    """Test verification of invalid token."""
    payload = auth.verify_access_token("invalid.token.here")
    assert payload is None


@pytest.mark.asyncio
async def test_register_user(db_session, user_create_data):
    """Test user registration."""
    response = await auth.register_user(db_session, user_create_data)

    assert response.access_token is not None
    assert response.refresh_token is not None
    assert response.token_type == "bearer"
    assert response.expires_in > 0

    # Verify user was created in database
    result = await db_session.execute(
        select(User).where(User.email == user_create_data.email)
    )
    user = result.scalar_one_or_none()

    assert user is not None
    assert user.email == user_create_data.email
    assert user.full_name == user_create_data.full_name
    assert user.password_hash is not None
    assert user.password_hash != user_create_data.password
    assert user.is_verified is False


@pytest.mark.asyncio
async def test_register_duplicate_email(db_session, user_create_data):
    """Test registration with duplicate email."""
    # Register first user
    await auth.register_user(db_session, user_create_data)

    # Try to register again with same email
    with pytest.raises(Exception) as exc_info:
        await auth.register_user(db_session, user_create_data)

    assert exc_info.value.status_code == 400
    assert "already registered" in str(exc_info.value.detail).lower()


@pytest.mark.asyncio
async def test_login_user(db_session, user_create_data):
    """Test user login."""
    # Register user first
    await auth.register_user(db_session, user_create_data)

    # Login
    credentials = UserLogin(
        email=user_create_data.email,
        password=user_create_data.password
    )
    response = await auth.login_user(db_session, credentials)

    assert response.access_token is not None
    assert response.refresh_token is not None
    assert response.token_type == "bearer"

    # Verify last_login_at was updated
    result = await db_session.execute(
        select(User).where(User.email == user_create_data.email)
    )
    user = result.scalar_one_or_none()
    assert user.last_login_at is not None


@pytest.mark.asyncio
async def test_login_wrong_password(db_session, user_create_data):
    """Test login with wrong password."""
    # Register user
    await auth.register_user(db_session, user_create_data)

    # Try to login with wrong password
    credentials = UserLogin(
        email=user_create_data.email,
        password="WrongPassword123!"
    )

    with pytest.raises(Exception) as exc_info:
        await auth.login_user(db_session, credentials)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(db_session):
    """Test login with non-existent email."""
    credentials = UserLogin(
        email="nonexistent@example.com",
        password="SomePassword123!"
    )

    with pytest.raises(Exception) as exc_info:
        await auth.login_user(db_session, credentials)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_refresh_access_token(db_session, user_create_data):
    """Test token refresh."""
    # Register and get initial tokens
    initial_response = await auth.register_user(db_session, user_create_data)
    initial_refresh_token = initial_response.refresh_token

    # Wait a moment to ensure new tokens are different
    import asyncio
    await asyncio.sleep(0.1)

    # Refresh tokens
    new_response = await auth.refresh_access_token(initial_refresh_token)

    assert new_response.access_token != initial_response.access_token
    assert new_response.refresh_token != initial_refresh_token

    # Old refresh token should be revoked
    with pytest.raises(Exception) as exc_info:
        await auth.refresh_access_token(initial_refresh_token)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_revoke_refresh_token(db_session, user_create_data):
    """Test token revocation (logout)."""
    # Register and get tokens
    response = await auth.register_user(db_session, user_create_data)

    # Revoke refresh token
    await auth.revoke_refresh_token(response.refresh_token)

    # Try to use revoked token
    with pytest.raises(Exception) as exc_info:
        await auth.refresh_access_token(response.refresh_token)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_password_reset_flow(db_session, user_create_data):
    """Test complete password reset flow."""
    # Register user
    await auth.register_user(db_session, user_create_data)

    # Token delivery is tested separately with a mocked provider.

    # In a real scenario, we'd extract the token from the email
    # For testing, we'll create a token manually
    reset_token = auth.create_password_reset_token(user_create_data.email)

    # Store it in Redis (simulate what send_password_reset_email does)
    result = await db_session.execute(
        select(User).where(User.email == user_create_data.email)
    )
    user = result.scalar_one_or_none()
    db_session.add(AuthSession(user_id=user.id,token_hash=auth.digest(reset_token),purpose="reset",expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
    await db_session.commit()

    # Reset password
    new_password = "NewSecurePass456!"
    await auth.reset_password(db_session, reset_token, new_password)

    # Try to login with new password
    credentials = UserLogin(
        email=user_create_data.email,
        password=new_password
    )
    response = await auth.login_user(db_session, credentials)

    assert response.access_token is not None

    # Old password should not work
    old_credentials = UserLogin(
        email=user_create_data.email,
        password=user_create_data.password
    )

    with pytest.raises(Exception) as exc_info:
        await auth.login_user(db_session, old_credentials)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_password_reset_token_one_time_use(db_session, user_create_data):
    """Test that reset tokens can only be used once."""
    # Register user
    await auth.register_user(db_session, user_create_data)

    # Create and store reset token
    reset_token = auth.create_password_reset_token(user_create_data.email)
    result = await db_session.execute(
        select(User).where(User.email == user_create_data.email)
    )
    user = result.scalar_one_or_none()
    db_session.add(AuthSession(user_id=user.id,token_hash=auth.digest(reset_token),purpose="reset",expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
    await db_session.commit()

    # Use token
    await auth.reset_password(db_session, reset_token, "NewPassword123!")

    # Try to use same token again
    with pytest.raises(Exception) as exc_info:
        await auth.reset_password(db_session, reset_token, "AnotherPassword456!")

    assert exc_info.value.status_code == 400
    assert "expired or already been used" in str(exc_info.value.detail).lower()
