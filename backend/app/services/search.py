"""
Search service supporting PostgreSQL full-text search (English)
and ILIKE fallback (Persian).
"""

import logging
import re
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, and_, or_, desc, text, cast, String
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.report import Report, ReportStatus

logger = logging.getLogger(__name__)

# Unicode range for Persian/Arabic script
_PERSIAN_PATTERN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")


def _is_persian(text: str) -> bool:
    """Detect whether text contains Persian/Arabic script characters."""
    return bool(_PERSIAN_PATTERN.search(text))


class SearchService:
    """
    Two-tier search: PostgreSQL FTS for English, ILIKE for Persian.
    """

    @staticmethod
    async def search_reports(
        db: AsyncSession,
        query: str,
        page: int = 1,
        per_page: int = 20,
        source_id: Optional[str] = None,
        tag_ids: Optional[list[str]] = None,
        tag_slug: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> dict:
        """
        Search reports by query string.

        Uses ts_vector search for English queries and ILIKE for Persian.

        Args:
            db: Database session
            query: Search query string
            page: Page number (1-indexed)
            per_page: Results per page
            source_id: Optional source filter
            tag_ids: Optional tag filters
            date_from: Optional start date
            date_to: Optional end date

        Returns:
            Paginated search results dict
        """
        query = query.strip()
        if not query:
            return _empty_result(page, per_page)

        is_persian = _is_persian(query)

        if is_persian:
            search_stmt = SearchService._build_persian_query(query)
        else:
            search_stmt = SearchService._build_english_query(query)

        # Apply common filters
        search_stmt = search_stmt.where(
            Report.status == ReportStatus.TRANSLATED
        )

        if source_id:
            search_stmt = search_stmt.where(Report.source_id == UUID(source_id))

        if date_from:
            from datetime import datetime
            search_stmt = search_stmt.where(
                Report.published_at >= datetime.fromisoformat(date_from)
            )

        if date_to:
            from datetime import datetime
            search_stmt = search_stmt.where(
                Report.published_at <= datetime.fromisoformat(date_to)
            )

        if tag_slug:
            from app.models.tag import ReportTag, Tag
            search_stmt = search_stmt.join(ReportTag, ReportTag.report_id == Report.id).join(Tag, Tag.id == ReportTag.tag_id).where(Tag.slug == tag_slug)

        # Count total
        count_stmt = select(func.count()).select_from(search_stmt.subquery())
        total_result = await db.execute(count_stmt)
        total = total_result.scalar() or 0

        # Pagination
        offset = (page - 1) * per_page
        search_stmt = search_stmt.offset(offset).limit(per_page)

        # Eagerly load source relationship
        from sqlalchemy.orm import selectinload
        search_stmt = search_stmt.options(selectinload(Report.source))

        # Execute
        result = await db.execute(search_stmt)
        reports = result.scalars().all()

        from app.schemas.report import ReportResponse
        data = [ReportResponse.model_validate(report) for report in reports]

        total_pages = (total + per_page - 1) // per_page

        logger.info(
            f"Search '{query}' ({'fa' if is_persian else 'en'}) "
            f"returned {total} results"
        )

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

    @staticmethod
    def _build_english_query(query: str):
        """
        Build English search query using PostgreSQL FTS when search_vector
        is available, with ILIKE fallback.
        """
        # Try tsvector search first (requires populated search_vector column)
        try:
            ts_query = func.plainto_tsquery("english", query)
            rank = func.ts_rank(Report.search_vector, ts_query)

            stmt = (
                select(Report)
                .where(
                    or_(
                        Report.search_vector.op("@@")(ts_query),
                        # Fallback to ILIKE for cases where search_vector is null
                        Report.title_en.ilike(f"%{query}%"),
                        Report.summary_en.ilike(f"%{query}%"),
                    )
                )
                .order_by(desc(rank), desc(Report.published_at))
            )
            return stmt
        except Exception:
            # Full ILIKE fallback
            return SearchService._build_ilike_query(query, english=True)

    @staticmethod
    def _build_persian_query(query: str):
        """Build Persian search query using ILIKE on Persian columns."""
        safe_query = query.replace("%", "").replace("_", "")
        return (
            select(Report)
            .where(
                or_(
                    Report.title_fa.ilike(f"%{safe_query}%"),
                    Report.summary_fa.ilike(f"%{safe_query}%"),
                    Report.content_fa.ilike(f"%{safe_query}%"),
                )
            )
            .order_by(desc(Report.published_at))
        )

    @staticmethod
    def _build_ilike_query(query: str, english: bool = True):
        """Fallback ILIKE search for both languages."""
        safe_query = query.replace("%", "").replace("_", "")
        if english:
            return (
                select(Report)
                .where(
                    or_(
                        Report.title_en.ilike(f"%{safe_query}%"),
                        Report.summary_en.ilike(f"%{safe_query}%"),
                        Report.content_en.ilike(f"%{safe_query}%"),
                    )
                )
                .order_by(desc(Report.published_at))
            )
        else:
            return SearchService._build_persian_query(safe_query)


def _empty_result(page: int, per_page: int) -> dict:
    return {
        "success": True,
        "data": [],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": 0,
            "total_pages": 0,
        },
    }
