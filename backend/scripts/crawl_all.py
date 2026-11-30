"""
Crawl all sources that don't have reports yet.
Per-source timeout of 120 seconds. Skips sources that already have data.
"""

import asyncio
import sys
import os
import logging

# Reduce SQLAlchemy noise
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
logging.basicConfig(level=logging.INFO, format="%(message)s")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.crawler.manager import CrawlerManager, _PARSER_REGISTRY
from app.database import get_db
from sqlalchemy import select, func
from app.models.source import Source
from app.models.report import Report


async def crawl_source_with_timeout(source_id, source_name, timeout=120):
    """Crawl a single source with a timeout."""
    try:
        stats = await asyncio.wait_for(
            CrawlerManager.crawl_source(source_id),
            timeout=timeout,
        )
        return stats
    except asyncio.TimeoutError:
        print(f"    TIMEOUT after {timeout}s")
        return {"status": "timeout"}
    except Exception as e:
        print(f"    ERROR: {e}")
        return {"status": "error", "error": str(e)}


async def main():
    async with get_db() as db:
        # Get all sources
        result = await db.execute(select(Source).where(Source.is_active == True))
        sources = result.scalars().all()

        # Get report counts per source
        count_result = await db.execute(
            select(Report.source_id, func.count(Report.id))
            .group_by(Report.source_id)
        )
        report_counts = dict(count_result.all())

    # Filter to sources without reports (or with few)
    to_crawl = []
    already_has = []
    for source in sources:
        count = report_counts.get(source.id, 0)
        if count >= 3:
            already_has.append((source, count))
        else:
            to_crawl.append((source, count))

    print(f"Total sources: {len(sources)}")
    print(f"Already have reports: {len(already_has)}")
    print(f"Need crawling: {len(to_crawl)}")

    if already_has:
        print("\n--- Already populated ---")
        for source, count in already_has:
            print(f"  {source.slug:20s} {count} reports")

    print(f"\n--- Crawling {len(to_crawl)} sources ---\n")

    results = {}
    for i, (source, count) in enumerate(to_crawl, 1):
        slug = source.slug
        if slug not in _PARSER_REGISTRY:
            print(f"[{i}/{len(to_crawl)}] SKIP {slug} - no parser registered")
            continue

        print(f"[{i}/{len(to_crawl)}] {source.name} ({slug})...")
        stats = await crawl_source_with_timeout(source.id, source.name, timeout=120)
        status = stats.get("status", "unknown")
        saved = stats.get("saved", 0)
        total = stats.get("total_found", 0)
        print(f"    -> {status}: {saved} saved / {total} found")
        results[slug] = stats

    # Summary
    print("\n" + "=" * 60)
    print("CRAWL SUMMARY")
    print("=" * 60)
    success = sum(1 for r in results.values() if r.get("status") == "success")
    errors = sum(1 for r in results.values() if r.get("status") in ("error", "timeout"))
    total_saved = sum(r.get("saved", 0) for r in results.values())
    print(f"Success: {success}, Errors: {errors}, Total new reports: {total_saved}")

    for slug, stats in sorted(results.items()):
        status = stats.get("status", "?")
        saved = stats.get("saved", 0)
        total = stats.get("total_found", 0)
        err = stats.get("error", "")
        line = f"  {slug:20s} {status:12s} {saved:3d} saved / {total:3d} found"
        if err:
            line += f"  ({err[:60]})"
        print(line)


if __name__ == "__main__":
    asyncio.run(main())
