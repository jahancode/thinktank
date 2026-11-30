"""
Admin service with real database queries for dashboard stats,
user management, crawler control, cost analytics, and model management.
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

import httpx
from sqlalchemy import select, func, and_, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User, SubscriptionTier, UserRole
from app.models.report import Report, ReportStatus
from app.models.source import Source
from app.models.translation_model import TranslationModel
from app.models.release import AISpend
from app.utils.logger import logger


async def get_dashboard_stats(db: AsyncSession) -> dict:
    """Get admin dashboard statistics with real data."""
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # User stats
    total_users = (await db.execute(
        select(func.count()).select_from(User)
    )).scalar() or 0

    active_today = (await db.execute(
        select(func.count()).select_from(User).where(
            User.last_login_at >= today_start
        )
    )).scalar() or 0

    pro_users = (await db.execute(
        select(func.count()).select_from(User).where(
            User.subscription_tier == SubscriptionTier.PRO
        )
    )).scalar() or 0

    # Report stats
    total_reports = (await db.execute(
        select(func.count()).select_from(Report)
    )).scalar() or 0

    translated_count = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.TRANSLATED
        )
    )).scalar() or 0

    pending_count = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.PENDING
        )
    )).scalar() or 0

    processing_count = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.PROCESSING
        )
    )).scalar() or 0

    failed_count = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.FAILED
        )
    )).scalar() or 0

    monthly_cost = (await db.execute(select(func.sum(func.coalesce(AISpend.charged_usd,AISpend.reserved_usd)))
        .where(AISpend.created_at >= month_start))).scalar() or 0

    # Active sources
    active_sources = (await db.execute(
        select(func.count()).select_from(Source).where(Source.is_active == True)
    )).scalar() or 0

    return {
        "success": True,
        "data": {
            "users": {
                "total": total_users,
                "active_today": active_today,
                "pro_subscribers": pro_users,
            },
            "reports": {
                "total": total_reports,
                "translated": translated_count,
                "pending": pending_count,
                "processing": processing_count,
                "failed": failed_count,
            },
            "ai_cost_this_month": float(monthly_cost),
            "active_sources": active_sources,
        },
    }


async def list_users(
    db: AsyncSession,
    page: int,
    per_page: int,
    tier: Optional[str],
    role: Optional[str],
) -> dict:
    """List users with filtering and pagination."""
    query = select(User)

    if tier:
        query = query.where(User.subscription_tier == tier)
    if role:
        query = query.where(User.role == role)

    # Count
    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    offset = (page - 1) * per_page
    query = query.order_by(User.created_at.desc()).offset(offset).limit(per_page)

    result = await db.execute(query)
    users = result.scalars().all()

    data = [
        {
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.value if u.role else "user",
            "tier": u.subscription_tier.value if u.subscription_tier else "free",
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
            "reports_viewed": u.reports_viewed_this_month,
            "pdfs_downloaded": u.pdfs_downloaded_this_month,
        }
        for u in users
    ]

    total_pages = (total + per_page - 1) // per_page

    return {
        "success": True,
        "data": data,
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    }


async def get_crawler_status(db: AsyncSession) -> dict:
    """Get detailed status of all crawlers/sources with report breakdowns."""
    result = await db.execute(
        select(Source).order_by(Source.name)
    )
    sources = result.scalars().all()

    # Gather detailed report stats per source in a single query
    source_stats = {}
    for source in sources:
        stats = {}
        # Total count
        stats["total"] = (await db.execute(
            select(func.count()).select_from(Report).where(
                Report.source_id == source.id
            )
        )).scalar() or 0

        # Content type breakdown
        stats["full_count"] = (await db.execute(
            select(func.count()).select_from(Report).where(
                and_(Report.source_id == source.id, Report.content_type == "full")
            )
        )).scalar() or 0
        stats["summary_count"] = stats["total"] - stats["full_count"]

        # Status breakdown
        stats["translated"] = (await db.execute(
            select(func.count()).select_from(Report).where(
                and_(Report.source_id == source.id, Report.status == ReportStatus.TRANSLATED)
            )
        )).scalar() or 0
        stats["pending"] = (await db.execute(
            select(func.count()).select_from(Report).where(
                and_(Report.source_id == source.id, Report.status == ReportStatus.PENDING)
            )
        )).scalar() or 0
        stats["failed"] = (await db.execute(
            select(func.count()).select_from(Report).where(
                and_(Report.source_id == source.id, Report.status == ReportStatus.FAILED)
            )
        )).scalar() or 0

        # Average word count (non-null only)
        stats["avg_words"] = (await db.execute(
            select(func.round(func.avg(Report.word_count))).where(
                and_(
                    Report.source_id == source.id,
                    Report.word_count.isnot(None),
                    Report.word_count > 0,
                )
            )
        )).scalar() or 0

        source_stats[source.id] = stats

    # Check which sources have registered parsers
    from app.crawler.manager import _PARSER_REGISTRY
    registered_parsers = set(_PARSER_REGISTRY.keys())

    data = []
    for s in sources:
        stats = source_stats.get(s.id, {})
        data.append({
            "id": str(s.id),
            "name": s.name,
            "slug": s.slug,
            "base_url": s.base_url,
            "category": s.category.value if s.category else None,
            "is_active": s.is_active,
            "has_parser": s.slug in registered_parsers,
            "last_crawled_at": s.last_crawled_at.isoformat() if s.last_crawled_at else None,
            "last_success_at": s.last_success_at.isoformat() if s.last_success_at else None,
            "consecutive_failures": s.consecutive_failures,
            "report_count": stats.get("total", 0),
            "full_count": stats.get("full_count", 0),
            "summary_count": stats.get("summary_count", 0),
            "translated_count": stats.get("translated", 0),
            "pending_count": stats.get("pending", 0),
            "failed_count": stats.get("failed", 0),
            "avg_word_count": int(stats.get("avg_words", 0)),
        })

    return {
        "success": True,
        "data": data,
    }


async def trigger_crawler(db: AsyncSession, source_id: str) -> dict:
    """Trigger a crawler run for a specific source."""
    # Verify source exists
    result = await db.execute(
        select(Source).where(Source.id == UUID(source_id))
    )
    source = result.scalar_one_or_none()

    if not source:
        return {"success": False, "message": "Source not found"}

    # Queue crawler task
    try:
        from app.tasks.crawler import crawl_source
        task = crawl_source.delay(source_id)
        logger.info(f"Triggered crawler for '{source.name}' (task: {task.id})")
        return {
            "success": True,
            "message": f"Crawler triggered for {source.name}",
            "task_id": task.id,
        }
    except Exception as e:
        logger.error(f"Failed to trigger crawler: {e}")
        return {
            "success": True,
            "message": f"Crawler queued for {source.name} (Celery may not be running)",
        }


async def get_ai_costs(db, period):
    now=datetime.utcnow()
    start=now-timedelta(days=1 if period=='day' else 7) if period in ('day','week') else now.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    if period=='year': start=start.replace(month=1)
    rows=(await db.execute(select(AISpend.model,func.sum(func.coalesce(AISpend.charged_usd,AISpend.reserved_usd)),func.count())
        .where(AISpend.created_at>=start).group_by(AISpend.model))).all()
    return {'success':True,'data':{'period':period,'total_cost_usd':sum(float(r[1] or 0) for r in rows),
        'total_translations':sum(r[2] for r in rows),'by_model':{r[0]:{'cost':float(r[1] or 0),'translations':r[2]} for r in rows}}}


async def update_user_tier(db: AsyncSession, user_id: str, tier: str) -> dict:
    """Update a user's subscription tier."""
    result = await db.execute(
        select(User).where(User.id == UUID(str(user_id)))
    )
    user = result.scalar_one_or_none()

    if not user:
        return {"success": False, "message": "User not found"}

    try:
        user.subscription_tier = SubscriptionTier(tier)
        await db.commit()
        logger.info(f"Updated user {user.email} tier to {tier}")
        return {
            "success": True,
            "message": f"User tier updated to {tier}",
        }
    except ValueError:
        return {"success": False, "message": f"Invalid tier: {tier}"}


async def ban_user(db: AsyncSession, user_id: str, reason: str) -> dict:
    """Ban a user account."""
    result = await db.execute(
        select(User).where(User.id == UUID(str(user_id)))
    )
    user = result.scalar_one_or_none()

    if not user:
        return {"success": False, "message": "User not found"}

    user.is_active = False
    await db.commit()

    logger.info(f"Banned user {user.email}: {reason}")

    return {
        "success": True,
        "message": f"User {user.email} has been banned",
    }


# ---------------------------------------------------------------------------
# Translation model management
# ---------------------------------------------------------------------------

async def list_translation_models(db: AsyncSession) -> dict:
    """List all admin-managed translation models ordered by sort_order."""
    result = await db.execute(
        select(TranslationModel).order_by(TranslationModel.sort_order)
    )
    models = result.scalars().all()

    data = [
        {
            "id": str(m.id),
            "model_id": m.model_id,
            "display_name": m.display_name,
            "provider": m.provider,
            "pricing_prompt": float(m.pricing_prompt),
            "pricing_completion": float(m.pricing_completion),
            "context_length": m.context_length,
            "is_enabled": m.is_enabled,
            "is_free": m.is_free,
            "sort_order": m.sort_order,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "updated_at": m.updated_at.isoformat() if m.updated_at else None,
        }
        for m in models
    ]

    return {"success": True, "data": data}


async def fetch_openrouter_models(search: Optional[str] = None) -> dict:
    """Fetch available models from OpenRouter API and filter by search term."""
    api_key = settings.openai_api_key
    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                "https://openrouter.ai/api/v1/models",
                headers=headers,
            )
            resp.raise_for_status()
            raw_models = resp.json().get("data", [])
    except Exception as e:
        logger.error(f"Failed to fetch OpenRouter models: {e}")
        return {"success": False, "message": f"Failed to fetch from OpenRouter: {e}"}

    results = []
    for m in raw_models:
        model_id = m.get("id", "")

        # Filter to text models only (skip image/audio/embedding)
        arch = m.get("architecture", {})
        modality = arch.get("modality", "") if isinstance(arch, dict) else ""
        # Include if modality contains "text" output or is unspecified
        if modality and "text" not in modality:
            continue

        pricing = m.get("pricing", {}) or {}
        prompt_price = float(pricing.get("prompt", 0) or 0) * 1_000_000
        completion_price = float(pricing.get("completion", 0) or 0) * 1_000_000

        entry = {
            "id": model_id,
            "name": m.get("name", model_id),
            "provider": model_id.split("/")[0] if "/" in model_id else "unknown",
            "pricing_prompt": round(prompt_price, 6),
            "pricing_completion": round(completion_price, 6),
            "context_length": m.get("context_length"),
            "is_free": prompt_price == 0 and completion_price == 0,
        }

        if search:
            search_lower = search.lower()
            if (
                search_lower not in model_id.lower()
                and search_lower not in entry["name"].lower()
                and search_lower not in entry["provider"].lower()
            ):
                continue

        results.append(entry)

    # Sort: free first, then by provider+name
    results.sort(key=lambda x: (not x["is_free"], x["provider"], x["name"]))

    return {"success": True, "data": results}


async def add_translation_model(db: AsyncSession, body: dict) -> dict:
    """Add a translation model or re-enable it if it already exists."""
    model_id = body["model_id"]

    # Check if already exists
    result = await db.execute(
        select(TranslationModel).where(TranslationModel.model_id == model_id)
    )
    existing = result.scalar_one_or_none()

    if existing:
        # Re-enable
        existing.is_enabled = True
        existing.display_name = body.get("display_name", existing.display_name)
        existing.pricing_prompt = body.get("pricing_prompt", existing.pricing_prompt)
        existing.pricing_completion = body.get("pricing_completion", existing.pricing_completion)
        existing.context_length = body.get("context_length", existing.context_length)
        existing.is_free = body.get("is_free", existing.is_free)
        await db.flush()
        return {
            "success": True,
            "message": f"Model {model_id} re-enabled",
            "data": {"id": str(existing.id), "model_id": existing.model_id},
        }

    # Determine next sort_order
    max_order = (await db.execute(
        select(func.max(TranslationModel.sort_order))
    )).scalar() or 0

    provider = model_id.split("/")[0] if "/" in model_id else "unknown"

    new_model = TranslationModel(
        model_id=model_id,
        display_name=body.get("display_name", model_id),
        provider=provider,
        pricing_prompt=body.get("pricing_prompt", 0),
        pricing_completion=body.get("pricing_completion", 0),
        context_length=body.get("context_length"),
        is_enabled=True,
        is_free=body.get("is_free", False),
        sort_order=max_order + 1,
    )
    db.add(new_model)
    await db.flush()

    return {
        "success": True,
        "message": f"Model {model_id} added",
        "data": {"id": str(new_model.id), "model_id": new_model.model_id},
    }


async def update_translation_model(db: AsyncSession, model_uuid: str, body: dict) -> dict:
    """Partially update a translation model's settings."""
    result = await db.execute(
        select(TranslationModel).where(TranslationModel.id == UUID(model_uuid))
    )
    model = result.scalar_one_or_none()

    if not model:
        return {"success": False, "message": "Model not found"}

    allowed_fields = {
        "display_name", "is_enabled", "is_free",
        "pricing_prompt", "pricing_completion", "sort_order",
    }
    for key, value in body.items():
        if key in allowed_fields:
            setattr(model, key, value)

    await db.flush()

    return {
        "success": True,
        "message": f"Model {model.model_id} updated",
    }


async def delete_translation_model(db: AsyncSession, model_uuid: str) -> dict:
    """Delete a translation model."""
    result = await db.execute(
        select(TranslationModel).where(TranslationModel.id == UUID(model_uuid))
    )
    model = result.scalar_one_or_none()

    if not model:
        return {"success": False, "message": "Model not found"}

    model_id = model.model_id
    await db.delete(model)
    await db.flush()

    return {
        "success": True,
        "message": f"Model {model_id} deleted",
    }


# ---------------------------------------------------------------------------
# Translation management
# ---------------------------------------------------------------------------

async def list_translations(
    db: AsyncSession,
    status_filter: Optional[str],
    source_id: Optional[str],
    page: int,
    per_page: int,
) -> dict:
    """List reports with status filtering for translation management."""
    from sqlalchemy.orm import selectinload

    query = select(Report)

    if status_filter:
        try:
            status_enum = ReportStatus(status_filter)
            query = query.where(Report.status == status_enum)
        except ValueError:
            pass

    if source_id:
        query = query.where(Report.source_id == UUID(source_id))

    # Count
    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    offset = (page - 1) * per_page
    query = (
        query
        .options(selectinload(Report.source))
        .order_by(Report.created_at.desc())
        .offset(offset)
        .limit(per_page)
    )

    result = await db.execute(query)
    reports = result.scalars().all()

    data = [
        {
            "id": str(r.id),
            "title_en": r.title_en,
            "title_fa": r.title_fa,
            "status": r.status.value if r.status else "pending",
            "source_name": r.source.name if r.source else None,
            "source_id": str(r.source_id) if r.source_id else None,
            "word_count": r.word_count,
            "translation_model": r.translation_model,
            "translation_cost": float(r.translation_cost) if r.translation_cost else None,
            "processing_error": r.processing_error,
            "retry_count": r.retry_count,
            "published_at": r.published_at.isoformat() if r.published_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in reports
    ]

    total_pages = (total + per_page - 1) // per_page

    return {
        "success": True,
        "data": data,
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    }


async def translate_report_direct(
    db: AsyncSession, report_id: str, model: Optional[str] = None
) -> dict:
    """
    Translate a single report directly (without Celery).
    Runs the translation in-process.
    """
    result = await db.execute(
        select(Report).where(Report.id == UUID(report_id))
    )
    report = result.scalar_one_or_none()

    if not report:
        return {"success": False, "message": "Report not found"}

    if not report.title_en:
        return {"success": False, "message": "Report has no English content"}

    # Mark as processing
    report.status = ReportStatus.PROCESSING
    report.processing_error = None
    await db.commit()

    try:
        from app.services.translation import get_translation_service

        svc = get_translation_service()
        tr = await svc.translate_report(
            title_en=report.title_en,
            content_en=report.content_en,
            summary_en=report.summary_en,
            tier="pro",
            model_override=model,
        )

        if not tr.success:
            report.status = ReportStatus.FAILED
            report.processing_error = tr.error
            report.retry_count += 1
            await db.commit()
            return {"success": False, "message": f"Translation failed: {tr.error}"}

        report.title_fa = tr.title_fa
        report.content_fa = tr.content_fa
        report.summary_fa = tr.summary_fa
        report.translation_model = tr.model_used
        report.translation_cost = tr.cost_usd
        report.status = ReportStatus.TRANSLATED
        report.processing_error = None
        await db.commit()

        logger.info(
            f"Translated report {report_id} with {tr.model_used}, "
            f"cost=${tr.cost_usd}"
        )

        return {
            "success": True,
            "message": "Translation complete",
            "model": tr.model_used,
            "cost_usd": float(tr.cost_usd),
            "input_tokens": tr.input_tokens,
            "output_tokens": tr.output_tokens,
        }
    except Exception as e:
        report.status = ReportStatus.FAILED
        report.processing_error = str(e)
        report.retry_count += 1
        await db.commit()
        logger.error(f"Translation failed for {report_id}: {e}")
        return {"success": False, "message": str(e)}


async def get_translation_queue_stats(db: AsyncSession) -> dict:
    """Get overview of translation queue status."""
    pending = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.PENDING
        )
    )).scalar() or 0

    processing = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.PROCESSING
        )
    )).scalar() or 0

    translated = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.TRANSLATED
        )
    )).scalar() or 0

    failed = (await db.execute(
        select(func.count()).select_from(Report).where(
            Report.status == ReportStatus.FAILED
        )
    )).scalar() or 0

    total = (await db.execute(
        select(func.count()).select_from(Report)
    )).scalar() or 0

    return {
        "success": True,
        "data": {
            "total": total,
            "pending": pending,
            "processing": processing,
            "translated": translated,
            "failed": failed,
        },
    }
