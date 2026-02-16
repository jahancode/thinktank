"""
Critical path tests for Think Tank Platform.

Tests the core demo-ready flows:
1. Auth: register, login, token refresh
2. Report CRUD: create source+report, list, get detail, search
3. Search: English and Persian queries
4. PDF generation service (unit)
5. Cache service (unit)
6. Crawler utilities (unit)
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from unittest.mock import patch, MagicMock, AsyncMock

from sqlalchemy import select

from app.models.user import User, UserRole, SubscriptionTier
from app.models.report import Report, ReportStatus, ContentType
from app.models.source import Source, SourceCategory


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
async def test_source(db_session):
    """Create a test source in the database."""
    source = Source(
        id=uuid4(),
        name="Test Think Tank",
        slug="test-think-tank",
        base_url="https://example.com",
        category=SourceCategory.US_FOREIGN_POLICY,
        country="US",
        is_active=True,
        crawler_config={"type": "scrapy", "delay_seconds": 2},
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)
    return source


@pytest.fixture
async def test_report(db_session, test_source):
    """Create a translated test report in the database."""
    report = Report(
        id=uuid4(),
        source_id=test_source.id,
        original_url="https://example.com/report-1",
        title_en="Test Report on Cybersecurity",
        content_en="This is a comprehensive report on cybersecurity threats.",
        summary_en="A summary of cybersecurity threats in the region.",
        title_fa="گزارش آزمایشی درباره امنیت سایبری",
        content_fa="این یک گزارش جامع درباره تهدیدات امنیت سایبری است.",
        summary_fa="خلاصه‌ای از تهدیدات امنیت سایبری در منطقه.",
        authors=["John Doe", "Jane Smith"],
        status=ReportStatus.TRANSLATED,
        content_type=ContentType.FULL,
        published_at=datetime.utcnow() - timedelta(days=2),
        word_count=500,
        read_time_minutes=3,
    )
    db_session.add(report)
    await db_session.commit()
    await db_session.refresh(report)
    return report


@pytest.fixture
async def test_pending_report(db_session, test_source):
    """Create a pending (untranslated) report."""
    report = Report(
        id=uuid4(),
        source_id=test_source.id,
        original_url="https://example.com/report-pending",
        title_en="Pending Report on Trade Policy",
        content_en="This report on trade policy awaits translation.",
        summary_en="Trade policy analysis pending translation.",
        status=ReportStatus.PENDING,
        content_type=ContentType.FULL,
        published_at=datetime.utcnow() - timedelta(days=1),
    )
    db_session.add(report)
    await db_session.commit()
    await db_session.refresh(report)
    return report


@pytest.fixture
async def registered_user(db_session):
    """Create a user via the auth service and return (user, tokens)."""
    from app.services.auth import hash_password

    user = User(
        id=uuid4(),
        email="testuser@example.com",
        password_hash=hash_password("SecurePass123!"),
        full_name="Test User",
        is_verified=True,
        is_active=True,
        role=UserRole.USER,
        subscription_tier=SubscriptionTier.PRO,
        quota_reset_at=datetime.utcnow() + timedelta(days=30),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(registered_user):
    """Generate valid JWT auth headers for the registered user."""
    from app.services.auth import create_access_token

    token_data = {
        "sub": str(registered_user.id),
        "email": registered_user.email,
        "role": registered_user.role.value,
        "tier": registered_user.subscription_tier.value,
    }
    token = create_access_token(token_data)
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# 1. Authentication Tests
# ---------------------------------------------------------------------------


class TestAuth:
    """Test authentication flows."""

    @pytest.mark.asyncio
    async def test_register_user(self, client):
        """Test user registration returns tokens."""
        with patch("app.services.auth.get_redis", new_callable=AsyncMock) as mock_redis:
            mock_redis.return_value = AsyncMock()
            mock_redis.return_value.set = AsyncMock()

            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "newuser@example.com",
                    "password": "StrongPassword1!",
                    "full_name": "New User",
                },
            )

        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client):
        """Test registration with duplicate email fails."""
        with patch("app.services.auth.get_redis", new_callable=AsyncMock) as mock_redis:
            mock_redis.return_value = AsyncMock()
            mock_redis.return_value.set = AsyncMock()

            # Register first user
            await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "dup@example.com",
                    "password": "StrongPassword1!",
                    "full_name": "First User",
                },
            )

            # Try duplicate
            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "dup@example.com",
                    "password": "StrongPassword1!",
                    "full_name": "Second User",
                },
            )

        assert response.status_code == 400
        assert "already registered" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_login_valid_credentials(self, client, db_session):
        """Test login with correct credentials returns tokens."""
        from app.services.auth import hash_password

        # Create user directly
        user = User(
            email="login@example.com",
            password_hash=hash_password("TestPass123!"),
            full_name="Login User",
            is_active=True,
            quota_reset_at=datetime.utcnow() + timedelta(days=30),
        )
        db_session.add(user)
        await db_session.commit()

        with patch("app.services.auth.get_redis", new_callable=AsyncMock) as mock_redis:
            mock_redis.return_value = AsyncMock()
            mock_redis.return_value.set = AsyncMock()

            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "login@example.com", "password": "TestPass123!"},
            )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client, db_session):
        """Test login with wrong password returns 401."""
        from app.services.auth import hash_password

        user = User(
            email="wrongpw@example.com",
            password_hash=hash_password("CorrectPass1!"),
            full_name="Wrong PW User",
            is_active=True,
            quota_reset_at=datetime.utcnow() + timedelta(days=30),
        )
        db_session.add(user)
        await db_session.commit()

        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "wrongpw@example.com", "password": "WrongPassword1!"},
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client):
        """Test login for non-existent user returns 401."""
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "Whatever1!"},
        )

        assert response.status_code == 401


# ---------------------------------------------------------------------------
# 2. Token Tests (unit-level)
# ---------------------------------------------------------------------------


class TestTokens:
    """Test JWT token creation and verification."""

    def test_create_access_token(self):
        """Test access token can be created and verified."""
        from app.services.auth import create_access_token, verify_access_token

        token = create_access_token({"sub": "user-123", "email": "a@b.com"})
        payload = verify_access_token(token)

        assert payload is not None
        assert payload["sub"] == "user-123"
        assert payload["type"] == "access"

    def test_create_refresh_token(self):
        """Test refresh token creation returns token and jti."""
        from app.services.auth import create_refresh_token

        token, jti = create_refresh_token({"sub": "user-123", "email": "a@b.com"})

        assert isinstance(token, str)
        assert isinstance(jti, str)
        assert len(jti) > 0

    def test_invalid_token_returns_none(self):
        """Test that invalid tokens return None."""
        from app.services.auth import verify_access_token

        assert verify_access_token("invalid.token.here") is None
        assert verify_access_token("") is None

    def test_refresh_token_not_accepted_as_access(self):
        """Test that a refresh token is not accepted as an access token."""
        from app.services.auth import create_refresh_token, verify_access_token

        token, _ = create_refresh_token({"sub": "user-123", "email": "a@b.com"})
        payload = verify_access_token(token)

        assert payload is None  # Different token type


# ---------------------------------------------------------------------------
# 3. Report CRUD Tests
# ---------------------------------------------------------------------------


class TestReportCRUD:
    """Test report listing, retrieval, and filtering."""

    @pytest.mark.asyncio
    async def test_list_reports(self, client, test_report):
        """Test listing reports returns paginated results."""
        response = await client.get("/api/v1/reports")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "meta" in data
        assert data["meta"]["total"] >= 1

    @pytest.mark.asyncio
    async def test_list_reports_only_translated(self, client, test_report, test_pending_report):
        """Test that only translated reports appear in listing."""
        response = await client.get("/api/v1/reports")

        assert response.status_code == 200
        data = response.json()
        # Should include translated report but not pending
        report_ids = [r["id"] for r in data["data"]]
        assert str(test_report.id) in report_ids
        assert str(test_pending_report.id) not in report_ids

    @pytest.mark.asyncio
    async def test_get_report_detail(self, client, test_report, registered_user, auth_headers):
        """Test getting a single report by ID."""
        response = await client.get(
            f"/api/v1/reports/{test_report.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title_en"] == "Test Report on Cybersecurity"
        assert data["data"]["title_fa"] == "گزارش آزمایشی درباره امنیت سایبری"

    @pytest.mark.asyncio
    async def test_get_report_not_found(self, client):
        """Test getting a non-existent report returns 404."""
        fake_id = str(uuid4())
        response = await client.get(f"/api/v1/reports/{fake_id}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_reports_pagination(self, client, db_session, test_source):
        """Test pagination works correctly."""
        # Create 5 translated reports
        for i in range(5):
            report = Report(
                source_id=test_source.id,
                original_url=f"https://example.com/page-{i}",
                title_en=f"Report {i}",
                status=ReportStatus.TRANSLATED,
                content_type=ContentType.FULL,
                published_at=datetime.utcnow() - timedelta(days=i),
            )
            db_session.add(report)
        await db_session.commit()

        # Request page 1 with per_page=2
        response = await client.get("/api/v1/reports?page=1&per_page=2")
        data = response.json()

        assert response.status_code == 200
        assert len(data["data"]) == 2
        assert data["meta"]["total"] == 5
        assert data["meta"]["total_pages"] == 3

    @pytest.mark.asyncio
    async def test_list_reports_source_filter(self, client, db_session, test_report):
        """Test filtering reports by source_id."""
        response = await client.get(
            f"/api/v1/reports?source_id={test_report.source_id}"
        )
        data = response.json()

        assert response.status_code == 200
        assert data["meta"]["total"] >= 1
        for r in data["data"]:
            assert r["source_id"] == str(test_report.source_id)


# ---------------------------------------------------------------------------
# 4. Search Tests
# ---------------------------------------------------------------------------


class TestSearch:
    """Test search functionality for English and Persian."""

    @pytest.mark.asyncio
    async def test_search_english(self, client, test_report):
        """Test English search returns matching reports."""
        response = await client.get("/api/v1/reports/search?query=cybersecurity")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        # Should find the test report (via ILIKE fallback at minimum)
        assert data["meta"]["total"] >= 1

    @pytest.mark.asyncio
    async def test_search_persian(self, client, test_report):
        """Test Persian search returns matching reports."""
        response = await client.get("/api/v1/reports/search?query=امنیت سایبری")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["meta"]["total"] >= 1

    @pytest.mark.asyncio
    async def test_search_no_results(self, client, test_report):
        """Test search with no matches returns empty."""
        response = await client.get(
            "/api/v1/reports/search?query=xyznonexistentterm123"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["meta"]["total"] == 0
        assert len(data["data"]) == 0

    @pytest.mark.asyncio
    async def test_search_too_short(self, client):
        """Test search with query shorter than min_length fails."""
        response = await client.get("/api/v1/reports/search?query=x")

        assert response.status_code == 422  # Validation error

    def test_persian_detection(self):
        """Test Persian language detection helper."""
        from app.services.search import _is_persian

        assert _is_persian("امنیت") is True
        assert _is_persian("cybersecurity") is False
        assert _is_persian("mixed امنیت text") is True
        assert _is_persian("12345") is False


# ---------------------------------------------------------------------------
# 5. Cache Service Tests (unit)
# ---------------------------------------------------------------------------


class TestCacheService:
    """Test cache service with mocked Redis."""

    @pytest.mark.asyncio
    async def test_cache_set_and_get(self):
        """Test basic set/get through cache service."""
        from app.services.cache import CacheService

        service = CacheService()

        with patch.object(service, "_redis", new_callable=AsyncMock) as mock_redis:
            mock_redis.set = AsyncMock(return_value=True)
            mock_redis.get = AsyncMock(return_value='{"key": "value"}')

            result = await service.set("test:key", '{"key": "value"}', ttl=60)
            assert result is True

            value = await service.get("test:key")
            assert value == '{"key": "value"}'

    @pytest.mark.asyncio
    async def test_cache_get_json(self):
        """Test JSON deserialization from cache."""
        from app.services.cache import CacheService

        service = CacheService()

        with patch.object(service, "_redis", new_callable=AsyncMock) as mock_redis:
            mock_redis.get = AsyncMock(return_value='{"name": "test", "count": 42}')

            data = await service.get_json("test:json")
            assert data == {"name": "test", "count": 42}

    @pytest.mark.asyncio
    async def test_cache_graceful_failure(self):
        """Test cache returns None on Redis failure (fail-open)."""
        from app.services.cache import CacheService

        service = CacheService()

        with patch.object(service, "_redis", None):
            # Should not raise, should return None
            result = await service.get("any:key")
            assert result is None

    def test_cache_singleton(self):
        """Test that get_cache_service returns the same instance."""
        from app.services.cache import get_cache_service

        a = get_cache_service()
        b = get_cache_service()
        assert a is b


# ---------------------------------------------------------------------------
# 6. Crawler Utilities Tests (unit)
# ---------------------------------------------------------------------------


class TestCrawlerUtils:
    """Test crawler utility functions."""

    def test_clean_html(self):
        """Test HTML tag removal."""
        from app.crawler.utils import clean_html

        assert clean_html("<p>Hello <b>world</b></p>") == "Hello world"
        assert clean_html("") == ""
        assert clean_html("plain text") == "plain text"

    def test_calculate_word_count(self):
        """Test word count calculation."""
        from app.crawler.utils import calculate_word_count

        assert calculate_word_count("one two three") == 3
        assert calculate_word_count("") == 0
        assert calculate_word_count("single") == 1

    def test_calculate_read_time(self):
        """Test read time calculation."""
        from app.crawler.utils import calculate_read_time

        # 200 words at 200 wpm = 1 minute
        text = " ".join(["word"] * 200)
        assert calculate_read_time(text, wpm=200) == 1

        # Less than 1 minute rounds up to 1
        assert calculate_read_time("short text", wpm=200) == 1

    def test_parse_date_multiple_formats(self):
        """Test date parsing with various formats."""
        from app.crawler.utils import parse_date

        # ISO format
        result = parse_date("2024-01-15")
        assert result is not None
        assert result.year == 2024
        assert result.month == 1

        # US format
        result = parse_date("January 15, 2024")
        assert result is not None
        assert result.year == 2024

        # Invalid
        result = parse_date("not-a-date")
        assert result is None

    def test_normalize_url(self):
        """Test URL normalization."""
        from app.crawler.utils import normalize_url

        # Relative URL
        assert normalize_url("/report/1", "https://example.com") == "https://example.com/report/1"

        # Already absolute
        assert normalize_url("https://other.com/page", "https://example.com") == "https://other.com/page"


# ---------------------------------------------------------------------------
# 7. Quota Enforcement Tests
# ---------------------------------------------------------------------------


class TestQuotas:
    """Test quota checking and enforcement."""

    @pytest.mark.asyncio
    async def test_quota_allows_within_limit(self):
        """Test that quota check passes when under limit."""
        from app.services.quota import check_quota

        user = MagicMock()
        user.subscription_tier = SubscriptionTier.FREE
        user.reports_viewed_this_month = 5

        # Should not raise (5 < 10)
        await check_quota(user, "reports_viewed")

    @pytest.mark.asyncio
    async def test_quota_blocks_at_limit(self):
        """Test that quota check raises 429 when at limit."""
        from app.services.quota import check_quota
        from fastapi import HTTPException

        user = MagicMock()
        user.subscription_tier = SubscriptionTier.FREE
        user.reports_viewed_this_month = 10

        with pytest.raises(HTTPException) as exc_info:
            await check_quota(user, "reports_viewed")
        assert exc_info.value.status_code == 429

    @pytest.mark.asyncio
    async def test_pro_unlimited_quota(self):
        """Test that pro users have unlimited quota."""
        from app.services.quota import check_quota

        user = MagicMock()
        user.subscription_tier = SubscriptionTier.PRO
        user.reports_viewed_this_month = 99999

        # Should not raise (PRO is unlimited)
        await check_quota(user, "reports_viewed")

    @pytest.mark.asyncio
    async def test_increment_quota(self, db_session, registered_user):
        """Test quota increment updates the user record."""
        from app.services.quota import increment_quota

        initial = registered_user.reports_viewed_this_month
        await increment_quota(db_session, registered_user, "reports_viewed")

        assert registered_user.reports_viewed_this_month == initial + 1


# ---------------------------------------------------------------------------
# 8. Report Service Tests
# ---------------------------------------------------------------------------


class TestReportService:
    """Test report service business logic."""

    @pytest.mark.asyncio
    async def test_get_report_increments_view_count(
        self, db_session, test_report, registered_user
    ):
        """Test that viewing a report increments view_count."""
        from app.services.report import get_report

        initial_views = test_report.view_count
        await get_report(db_session, str(test_report.id), registered_user.id)

        result = await db_session.execute(
            select(Report).where(Report.id == test_report.id)
        )
        report = result.scalar_one()
        assert report.view_count == initial_views + 1

    @pytest.mark.asyncio
    async def test_save_report(self, db_session, test_report, registered_user):
        """Test saving a report increments save_count."""
        from app.services.report import save_report

        initial = test_report.save_count
        result = await save_report(
            db_session, registered_user.id, str(test_report.id), "default", None
        )

        assert result["success"] is True
        result = await db_session.execute(
            select(Report).where(Report.id == test_report.id)
        )
        report = result.scalar_one()
        assert report.save_count == initial + 1

    @pytest.mark.asyncio
    async def test_download_pdf_requires_pdf_path(
        self, db_session, test_report, registered_user
    ):
        """Test that PDF download fails if no pdf_path exists."""
        from app.services.report import download_pdf
        from fastapi import HTTPException

        # test_report has no pdf_path
        with pytest.raises(HTTPException) as exc_info:
            await download_pdf(db_session, str(test_report.id), registered_user.id)
        assert exc_info.value.status_code == 404
        assert "PDF not generated" in exc_info.value.detail


# ---------------------------------------------------------------------------
# 9. PDF Generator Tests (unit)
# ---------------------------------------------------------------------------


class TestPDFGenerator:
    """Test PDF generator service (unit tests with mocking)."""

    def test_jalali_date_format(self):
        """Test Jalali date formatting."""
        from app.services.pdf_generator import PDFGeneratorService

        service = PDFGeneratorService.__new__(PDFGeneratorService)
        # Test with a known date
        dt = datetime(2024, 3, 20)  # Nowruz
        result = service._format_jalali(dt)
        # Should return a Persian date string
        assert isinstance(result, str)
        assert len(result) > 0


# ---------------------------------------------------------------------------
# 10. Health Check Tests
# ---------------------------------------------------------------------------


class TestHealthCheck:
    """Test basic API health."""

    @pytest.mark.asyncio
    async def test_health_endpoint(self, client):
        """Test health check returns healthy."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Test root returns API info."""
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert data["status"] == "operational"
