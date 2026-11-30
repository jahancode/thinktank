from datetime import datetime, timedelta, timezone
from unittest.mock import patch, AsyncMock
from uuid import uuid4
import pytest
from fastapi import HTTPException
from sqlalchemy import select
from app.services import auth, report as reports
from app.models.release import AuthSession, AISpend
from app.models.translation_model import TranslationModel
from app.models.user import User, SubscriptionTier
from app.models.source import Source
from app.models.report import Report, ReportStatus
from app.schemas.user import UserCreate


async def register(db):
    data = UserCreate(email="release@example.com", password="ReleasePassword123!")
    tokens = await auth.register_user(db, data)
    user = (await db.execute(select(User).where(User.email == data.email))).scalar_one()
    return user, tokens


async def article(db):
    source = Source(
        name="Test Source",
        slug="release-test",
        base_url="https://example.org",
        crawler_config={},
    )
    db.add(source)
    await db.flush()
    report = Report(
        source_id=source.id,
        title_en="Test report",
        content_en="English body",
        title_fa="عنوان",
        content_fa="متن",
        original_url="https://example.org/report",
        status=ReportStatus.TRANSLATED,
    )
    db.add(report)
    await db.commit()
    return report


async def test_logout_and_single_use_refresh(db_session):
    user, tokens = await register(db_session)
    rotated = await auth.refresh_access_token(tokens.refresh_token)
    assert rotated.refresh_token != tokens.refresh_token
    with pytest.raises(HTTPException) as expired:
        await auth.refresh_access_token(tokens.refresh_token)
    assert expired.value.status_code == 401
    await auth.revoke_refresh_token(rotated.refresh_token)
    assert await auth.verify_refresh_token(rotated.refresh_token) is None


async def test_password_reset_consumes_token_and_revokes_sessions(db_session):
    user, tokens = await register(db_session)
    token = auth.create_password_reset_token(user.email)
    db_session.add(
        AuthSession(
            user_id=user.id,
            token_hash=auth.digest(token),
            purpose="reset",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
    )
    await db_session.commit()
    await auth.reset_password(db_session, token, "ReplacementPassword123!")
    assert await auth.verify_refresh_token(tokens.refresh_token) is None
    await db_session.refresh(user)
    assert user.auth_version == 1
    with pytest.raises(HTTPException):
        await auth.reset_password(db_session, token, "ReplacementPassword123!")


async def test_save_is_idempotent_and_survives_reload(db_session):
    from app.services.user import get_saved_reports

    user, _ = await register(db_session)
    row = await article(db_session)
    for _ in range(2):
        await reports.save_report(db_session, user.id, str(row.id), "default", "note")
    await db_session.refresh(row)
    assert row.save_count == 1
    saved = await get_saved_reports(db_session, user.id, 1, 20)
    assert saved["meta"]["total"] == 1
    for _ in range(2):
        await reports.unsave_report(db_session, user.id, str(row.id))
    assert (await get_saved_reports(db_session, user.id, 1, 20))["meta"]["total"] == 0


async def test_polling_counts_one_view_and_anonymous_has_preview(db_session):
    user, _ = await register(db_session)
    row = await article(db_session)
    preview = await reports.get_report(db_session, str(row.id))
    assert preview["data"].content_en is None
    for _ in range(3):
        result = await reports.get_report(db_session, str(row.id), user.id)
        assert result["data"].content_en == "English body"
    await db_session.refresh(user)
    assert user.reports_viewed_this_month == 1


async def test_paid_report_has_preview_for_free_user(db_session):
    user, _ = await register(db_session)
    row = await article(db_session)
    row.is_paid = True
    await db_session.commit()
    result = await reports.get_report(db_session, str(row.id), user.id)
    assert result["data"].content_en is None
    await db_session.refresh(user)
    assert user.reports_viewed_this_month == 0


async def test_alerts_are_scoped_and_persisted(db_session):
    from app.services import alert
    from app.schemas.alert import AlertCreate, AlertUpdate

    user, _ = await register(db_session)
    created = await alert.create_alert(
        db_session, user.id, AlertCreate(keyword="policy")
    )
    assert len(await alert.list_user_alerts(db_session, user.id)) == 1
    with pytest.raises(HTTPException) as denied:
        await alert.update_alert(
            db_session, created.id, uuid4(), AlertUpdate(is_active=False)
        )
    assert denied.value.status_code == 404
    for term in ("energy", "security"):
        await alert.create_alert(db_session, user.id, AlertCreate(keyword=term))
    with pytest.raises(HTTPException) as exceeded:
        await alert.create_alert(db_session, user.id, AlertCreate(keyword="economy"))
    assert exceeded.value.status_code == 429


async def test_spending_reserves_and_blocks_before_provider(db_session):
    from app.services.spending import reserve, settle, SpendingBlocked
    from app.config import settings

    db_session.add(
        TranslationModel(
            model_id="test/model",
            display_name="Test",
            provider="test",
            is_enabled=True,
            pricing_prompt=1,
            pricing_completion=2,
            is_free=False,
        )
    )
    await db_session.commit()
    with (
        patch.object(settings, "ai_enabled", True),
        patch.object(settings, "ai_budget_hard_limit_usd", 0.01),
    ):
        key, prices = await reserve("test/model", "hello", 1000)
        await settle(key, prices, 2, 3)
        with pytest.raises(SpendingBlocked):
            await reserve("test/disabled", "hello", 1000)
    with patch.object(settings, "ai_enabled", False):
        with pytest.raises(SpendingBlocked):
            await reserve("test/model", "hello", 1000)
    with (
        patch.object(settings, "ai_enabled", True),
        patch.object(settings, "ai_budget_hard_limit_usd", 0),
    ):
        with pytest.raises(SpendingBlocked):
            await reserve("test/model", "hello", 1000)


async def test_invalid_uuid_returns_validation_error(client):
    assert (await client.get("/api/v1/reports/not-an-id")).status_code == 422


async def test_limiter_initializes_and_outage_is_not_allowed():
    from app.middleware.rate_limit import RateLimitMiddleware
    from app.utils.redis_client import RedisClient

    store = RedisClient()
    with (
        patch("app.utils.redis_client.redis_client", store),
        patch.object(store, "connect", AsyncMock()),
    ):
        with pytest.raises(RuntimeError):
            await RateLimitMiddleware(None)._check_rate("test", 1)
        store.connect.assert_awaited_once()


async def test_concurrent_refresh_has_one_winner(db_session):
    import asyncio

    _, tokens = await register(db_session)
    outcomes = await asyncio.gather(
        auth.refresh_access_token(tokens.refresh_token),
        auth.refresh_access_token(tokens.refresh_token),
        return_exceptions=True,
    )
    assert sum(not isinstance(x, Exception) for x in outcomes) == 1
    assert (
        sum(isinstance(x, HTTPException) and x.status_code == 401 for x in outcomes)
        == 1
    )


async def test_parallel_reservations_cannot_exceed_cap(db_session):
    import asyncio
    from app.services.spending import reserve, SpendingBlocked
    from app.config import settings

    db_session.add(
        TranslationModel(
            model_id="race/model",
            display_name="Race",
            provider="test",
            is_enabled=True,
            pricing_prompt=1,
            pricing_completion=2,
            is_free=False,
        )
    )
    await db_session.commit()
    with (
        patch.object(settings, "ai_enabled", True),
        patch.object(settings, "ai_budget_hard_limit_usd", 0.004),
    ):
        outcomes = await asyncio.gather(
            reserve("race/model", "hello", 1000),
            reserve("race/model", "hello", 1000),
            return_exceptions=True,
        )
    assert sum(isinstance(x, SpendingBlocked) for x in outcomes) == 1


async def test_disabled_model_and_premium_requests_are_rejected(db_session):
    from app.config import settings

    user, _ = await register(db_session)
    row = await article(db_session)
    row.status = ReportStatus.PENDING
    db_session.add(
        TranslationModel(
            model_id="premium/model",
            display_name="Premium",
            provider="test",
            is_enabled=True,
            pricing_prompt=1,
            pricing_completion=2,
            is_free=False,
        )
    )
    await db_session.commit()
    with patch.object(settings, "ai_enabled", True):
        for model in ("unknown/model", "premium/model"):
            with pytest.raises(HTTPException) as rejected:
                await reports.request_translation(db_session, str(row.id), model, user)
            assert rejected.value.status_code == 403


async def test_notification_read_does_not_allow_other_users(db_session):
    from app.models.notification import Notification
    from app.models.alert import NotificationType
    from app.services.notification import mark_as_read, list_notifications

    user, _ = await register(db_session)
    row = Notification(user_id=user.id, type=NotificationType.IN_APP, title="Test")
    db_session.add(row)
    await db_session.commit()
    with pytest.raises(HTTPException):
        await mark_as_read(db_session, row.id, uuid4())
    await mark_as_read(db_session, row.id, user.id)
    assert (await list_notifications(db_session, user.id, 1, 20))["data"][0][
        "is_read"
    ] is True


async def test_webhook_rejects_unsigned_payload(db_session):
    from app.services.subscription import handle_webhook
    from app.config import settings

    with patch.object(settings, "stripe_enabled", True):
        with pytest.raises(HTTPException) as rejected:
            await handle_webhook(db_session, b"{}", "invalid")
        assert rejected.value.status_code == 400


async def test_provider_calls_settle_real_usage_in_ledger(db_session):
    from types import SimpleNamespace
    from decimal import Decimal
    from app.services.translation import TranslationService
    from app.config import settings

    db_session.add(
        TranslationModel(
            model_id="test/provider",
            display_name="Provider",
            provider="test",
            is_enabled=True,
            is_free=False,
            pricing_prompt=1,
            pricing_completion=1,
        )
    )
    await db_session.commit()
    service = TranslationService()
    response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="Translated text"), finish_reason="stop"
            )
        ],
        usage=SimpleNamespace(prompt_tokens=100, completion_tokens=100),
    )
    with (
        patch.object(settings, "ai_enabled", True),
        patch.object(settings, "ai_budget_hard_limit_usd", 1),
        patch.object(
            service.openai_client.chat.completions,
            "create",
            AsyncMock(return_value=response),
        ) as provider,
    ):
        result = await service.translate_report(
            "Title", "Article body", "Summary", model_override="test/provider"
        )
    assert result.success
    assert provider.await_count == 3
    assert result.cost_usd == Decimal("0.000600")
    assert result.input_tokens == 300 and result.output_tokens == 300
    rows = (await db_session.execute(select(AISpend))).scalars().all()
    assert len(rows) == 3 and all(r.status == "completed" for r in rows)
    await service.openai_client.close()
    if service.anthropic_client:
        await service.anthropic_client.close()


async def test_uncertain_provider_failures_keep_reservations(db_session):
    from app.services.translation import TranslationService
    from app.config import settings

    db_session.add(
        TranslationModel(
            model_id="test/provider",
            display_name="Provider",
            provider="test",
            is_enabled=True,
            is_free=False,
            pricing_prompt=1,
            pricing_completion=1,
        )
    )
    await db_session.commit()
    service = TranslationService()
    service.RETRY_DELAY_BASE = 0
    service.anthropic_client = None
    with (
        patch.object(settings, "ai_enabled", True),
        patch.object(settings, "ai_budget_hard_limit_usd", 1),
        patch.object(
            service.openai_client.chat.completions,
            "create",
            AsyncMock(side_effect=TimeoutError("Uncertain delivery")),
        ),
    ):
        result = await service.translate_report(
            "Title", None, None, model_override="test/provider"
        )
    assert not result.success
    rows = (await db_session.execute(select(AISpend))).scalars().all()
    assert len(rows) == 3 and all(
        r.status == "reserved" and r.charged_usd is None for r in rows
    )
    await service.openai_client.close()


async def test_admin_spending_view_includes_outstanding_reservations(client,db_session):
    from app.models.user import UserRole
    user,_=await register(db_session)
    token=auth.create_access_token({'sub':str(user.id),'ver':user.auth_version})
    headers={'Authorization':'Bearer '+token}
    assert (await client.get('/api/v1/admin/spending',headers=headers)).status_code==403
    user.role=UserRole.ADMIN
    db_session.add(AISpend(model='test/model',reserved_usd=0.25,status='reserved'))
    await db_session.commit()
    response=await client.get('/api/v1/admin/spending',headers=headers)
    assert response.status_code==200
    assert response.json()['month_committed_usd']==0.25
    assert response.json()['calls'][0]['charged_usd'] is None
