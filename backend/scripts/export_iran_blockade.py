"""
One-off export: find reports about the April 2026 US naval blockade on Iran
and save them as PDFs to backend/exports/iran_blockade/.

Usage:
    docker-compose exec api python scripts/export_iran_blockade.py
    # or from backend/ with virtualenv:
    python scripts/export_iran_blockade.py
"""

import asyncio
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, or_, and_, func
from app.database import get_db
from app.models.report import Report, ReportStatus
from app.models.source import Source
from app.services.pdf_generator import PDFGeneratorService

OUTPUT_DIR = Path(__file__).parent.parent / "exports" / "iran_blockade"
DATE_CUTOFF = datetime(2026, 4, 1, tzinfo=timezone.utc)


def _slug(text: str, max_len: int = 60) -> str:
    """Turn a title into a safe filename slug."""
    s = re.sub(r"[^\w\s-]", "", text.lower())
    s = re.sub(r"[\s_-]+", "-", s).strip("-")
    return s[:max_len]


async def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_svc = PDFGeneratorService()

    async with get_db() as db:
        # Build keyword conditions
        keyword_conditions = or_(
            Report.title_en.ilike("%naval blockade%"),
            Report.content_en.ilike("%naval blockade%"),
            Report.title_en.ilike("%Islamabad Talks%"),
            Report.content_en.ilike("%Islamabad Talks%"),
            Report.title_en.ilike("%Iran war%"),
            Report.content_en.ilike("%Iran war%"),
            and_(
                or_(
                    Report.title_en.ilike("%blockade%"),
                    Report.content_en.ilike("%blockade%"),
                ),
                or_(
                    Report.title_en.ilike("%Iran%"),
                    Report.content_en.ilike("%Iran%"),
                ),
            ),
        )

        word_count_ok = or_(
            Report.word_count > 200,
            and_(
                Report.word_count.is_(None),
                func.array_length(
                    func.string_to_array(Report.content_en, " "), 1
                ) > 200,
            ),
        )

        stmt = (
            select(Report, Source.name.label("source_name"))
            .join(Source, Report.source_id == Source.id, isouter=True)
            .where(
                Report.published_at >= DATE_CUTOFF,
                keyword_conditions,
                word_count_ok,
                Report.status.in_([
                    ReportStatus.TRANSLATED,
                    ReportStatus.PENDING,
                    ReportStatus.PROCESSING,
                ]),
            )
            .order_by(Report.published_at.desc())
        )

        rows = (await db.execute(stmt)).all()

    print(f"\nFound {len(rows)} matching reports.\n")

    if not rows:
        print("No reports matched. Try loosening keywords or the date cutoff.")
        return

    exported, failed = 0, 0
    for i, (report, source_name) in enumerate(rows, start=1):
        slug = _slug(report.title_en or f"report-{report.id}")
        filename = f"{i:03d}_{slug}.pdf"
        out_path = OUTPUT_DIR / filename

        try:
            pdf_bytes = pdf_svc.generate_report_pdf(
                title_en=report.title_en or "",
                title_fa=report.title_fa,
                content_fa=report.content_fa,
                summary_fa=report.summary_fa,
                authors=report.authors,
                source_name=source_name,
                original_url=report.original_url,
                published_at=report.published_at,
            )
            out_path.write_bytes(pdf_bytes)
            print(f"  [{i:03d}] {filename}  ({len(pdf_bytes) // 1024} KB)")
            exported += 1
        except Exception as exc:
            print(f"  [{i:03d}] FAILED: {report.title_en!r}  — {exc}")
            failed += 1

    print(f"\nDone. Exported: {exported}  Failed: {failed}")
    print(f"Files saved to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    asyncio.run(main())
