"""
Seed script for think tank sources.
Populates the database with the 26+ international think tanks.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import get_db
from app.models.source import Source, SourceCategory


SOURCES_DATA = [
    # US Domestic Think Tanks
    {
        "name": "Brookings Institution",
        "slug": "brookings",
        "base_url": "https://www.brookings.edu",
        "category": SourceCategory.US_DOMESTIC,
        "country": "USA",
        "description": "Leading think tank on domestic and foreign policy",
        "crawler_config": {
            "type": "scrapy",
            "list_url": "https://www.brookings.edu/research/",
            "selectors": {
                "list_items": "article.archive-post",
                "item_link": "a.archive-post__title-link",
                "title": "h1.report-title",
                "content": "div.post-body",
                "authors": "a.author-link",
                "date": "time[datetime]",
            },
            "pagination": {"type": "query_param", "param": "page", "max_pages": 5},
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "RAND Corporation",
        "slug": "rand",
        "base_url": "https://www.rand.org",
        "category": SourceCategory.US_DOMESTIC,
        "country": "USA",
        "description": "Research and analysis organization",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Heritage Foundation",
        "slug": "heritage",
        "base_url": "https://www.heritage.org",
        "category": SourceCategory.US_DOMESTIC,
        "country": "USA",
        "description": "Conservative public policy research institute",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Center for American Progress",
        "slug": "americanprogress",
        "base_url": "https://www.americanprogress.org",
        "category": SourceCategory.US_DOMESTIC,
        "country": "USA",
        "description": "Progressive policy institute",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "American Enterprise Institute",
        "slug": "aei",
        "base_url": "https://www.aei.org",
        "category": SourceCategory.US_DOMESTIC,
        "country": "USA",
        "description": "Conservative think tank",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Cato Institute",
        "slug": "cato",
        "base_url": "https://www.cato.org",
        "category": SourceCategory.US_DOMESTIC,
        "country": "USA",
        "description": "Libertarian think tank",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    # US Foreign Policy Think Tanks
    {
        "name": "Center for Strategic and International Studies",
        "slug": "csis",
        "base_url": "https://www.csis.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "International policy research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Carnegie Endowment for International Peace",
        "slug": "carnegie",
        "base_url": "https://carnegieendowment.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "Global policy research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Council on Foreign Relations",
        "slug": "cfr",
        "base_url": "https://www.cfr.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "Foreign policy think tank",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Peterson Institute for International Economics",
        "slug": "piie",
        "base_url": "https://www.piie.com",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "International economics research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Wilson Center",
        "slug": "wilson",
        "base_url": "https://www.wilsoncenter.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "Nonpartisan policy forum",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 3,
        },
    },
    {
        "name": "Center for a New American Security",
        "slug": "cnas",
        "base_url": "https://www.cnas.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "National security research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Atlantic Council",
        "slug": "atlantic-council",
        "base_url": "https://www.atlanticcouncil.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "International affairs think tank",
        "crawler_config": {
            "type": "playwright",
            "requires_js": True,
            "delay_seconds": 3,
        },
    },
    {
        "name": "Stimson Center",
        "slug": "stimson",
        "base_url": "https://www.stimson.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "Peace and security research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Hudson Institute",
        "slug": "hudson",
        "base_url": "https://www.hudson.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "Conservative foreign policy think tank",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Foundation for Defense of Democracies",
        "slug": "fdd",
        "base_url": "https://www.fdd.org",
        "category": SourceCategory.US_FOREIGN_POLICY,
        "country": "USA",
        "description": "Foreign policy and national security",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    # European Think Tanks
    {
        "name": "Chatham House",
        "slug": "chatham-house",
        "base_url": "https://www.chathamhouse.org",
        "rss_url": "https://www.chathamhouse.org/path/83/feed.xml",
        "category": SourceCategory.EUROPEAN,
        "country": "UK",
        "description": "International affairs institute",
        "crawler_config": {
            "type": "rss",
            "rss_url": "https://www.chathamhouse.org/path/83/feed.xml",
            "max_items": 50,
            "extract_full_content": True,
            "content_selector": "div.article-content, div.field--name-body, div.content-body",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Carnegie Europe",
        "slug": "carnegie-europe",
        "base_url": "https://carnegieeurope.eu",
        "category": SourceCategory.EUROPEAN,
        "country": "Belgium",
        "description": "European policy research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "International Institute for Strategic Studies",
        "slug": "iiss",
        "base_url": "https://www.iiss.org",
        "category": SourceCategory.EUROPEAN,
        "country": "UK",
        "description": "Global security research",
        "crawler_config": {
            "type": "playwright",
            "requires_js": True,
            "delay_seconds": 3,
        },
    },
    {
        "name": "European Council on Foreign Relations",
        "slug": "ecfr",
        "base_url": "https://ecfr.eu",
        "rss_url": "https://ecfr.eu/feed/?post_type=publication",
        "category": SourceCategory.EUROPEAN,
        "country": "EU",
        "description": "Pan-European think tank",
        "crawler_config": {
            "type": "rss",
            "rss_url": "https://ecfr.eu/feed/?post_type=publication",
            "additional_feeds": [
                "https://ecfr.eu/feed/?post_type=post"
            ],
            "max_items": 50,
            "extract_full_content": True,
            "content_selector": "div.article-content, div.publication-content, article.post-content",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "International Crisis Group",
        "slug": "crisisgroup",
        "base_url": "https://www.crisisgroup.org",
        "category": SourceCategory.OTHER,
        "country": "Belgium",
        "description": "Conflict prevention organization",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    # Israeli Think Tanks
    {
        "name": "Mitvim Institute",
        "slug": "mitvim",
        "base_url": "https://mitvim.org.il",
        "category": SourceCategory.ISRAELI,
        "country": "Israel",
        "description": "Israeli foreign policy think tank",
        "crawler_config": {
            "type": "playwright",
            "requires_js": True,
            "delay_seconds": 3,
        },
    },
    {
        "name": "Jerusalem Institute for Strategy and Security",
        "slug": "jiss",
        "base_url": "https://jiss.org.il",
        "category": SourceCategory.ISRAELI,
        "country": "Israel",
        "description": "Israeli security research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Jerusalem Center for Public Affairs",
        "slug": "jcpa",
        "base_url": "https://jcpa.org",
        "category": SourceCategory.ISRAELI,
        "country": "Israel",
        "description": "Israeli policy research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "Israel Council on Foreign Relations",
        "slug": "icfr",
        "base_url": "https://israelcfr.com",
        "category": SourceCategory.ISRAELI,
        "country": "Israel",
        "description": "Israeli foreign relations",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
    {
        "name": "International Institute for Counter-Terrorism",
        "slug": "ict",
        "base_url": "https://www.ict.org.il",
        "category": SourceCategory.ISRAELI,
        "country": "Israel",
        "description": "Counter-terrorism research",
        "crawler_config": {
            "type": "scrapy",
            "requires_js": False,
            "delay_seconds": 2,
        },
    },
]


async def seed_sources():
    """Seed the database with think tank sources."""
    async with get_db() as db:
        print("Seeding sources...")

        for source_data in SOURCES_DATA:
            # Check if source already exists
            from sqlalchemy import select
            result = await db.execute(
                select(Source).where(Source.slug == source_data["slug"])
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"  ✓ {source_data['name']} already exists")
                continue

            # Create new source
            source = Source(**source_data)
            db.add(source)
            print(f"  + Added {source_data['name']}")

        await db.commit()
        print(f"\n✅ Successfully seeded {len(SOURCES_DATA)} sources")


if __name__ == "__main__":
    asyncio.run(seed_sources())
