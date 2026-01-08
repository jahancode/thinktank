"""
Seed script for tags (topics, regions, policy areas).
Populates the database with predefined tags for categorization.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import get_db
from app.models.tag import Tag


TAGS_DATA = [
    # Regions
    {"name_en": "Middle East", "name_fa": "خاورمیانه", "slug": "middle-east", "category": "region"},
    {"name_en": "Iran", "name_fa": "ایران", "slug": "iran", "category": "region"},
    {"name_en": "China", "name_fa": "چین", "slug": "china", "category": "region"},
    {"name_en": "Russia", "name_fa": "روسیه", "slug": "russia", "category": "region"},
    {"name_en": "Europe", "name_fa": "اروپا", "slug": "europe", "category": "region"},
    {"name_en": "United States", "name_fa": "ایالات متحده", "slug": "us-domestic", "category": "region"},
    {"name_en": "Israel", "name_fa": "اسرائیل", "slug": "israel", "category": "region"},
    {"name_en": "Gulf States", "name_fa": "کشورهای خلیج", "slug": "gulf-states", "category": "region"},
    {"name_en": "Afghanistan", "name_fa": "افغانستان", "slug": "afghanistan", "category": "region"},
    {"name_en": "Pakistan", "name_fa": "پاکستان", "slug": "pakistan", "category": "region"},
    {"name_en": "India", "name_fa": "هند", "slug": "india", "category": "region"},
    {"name_en": "Latin America", "name_fa": "آمریکای لاتین", "slug": "latin-america", "category": "region"},
    {"name_en": "Africa", "name_fa": "آفریقا", "slug": "africa", "category": "region"},
    {"name_en": "Asia Pacific", "name_fa": "آسیا-اقیانوسیه", "slug": "asia-pacific", "category": "region"},

    # Topics
    {"name_en": "Nuclear", "name_fa": "هسته‌ای", "slug": "nuclear", "category": "topic"},
    {"name_en": "Sanctions", "name_fa": "تحریم‌ها", "slug": "sanctions", "category": "topic"},
    {"name_en": "Energy", "name_fa": "انرژی", "slug": "energy", "category": "topic"},
    {"name_en": "Security", "name_fa": "امنیت", "slug": "security", "category": "topic"},
    {"name_en": "Economy", "name_fa": "اقتصاد", "slug": "economy", "category": "topic"},
    {"name_en": "Human Rights", "name_fa": "حقوق بشر", "slug": "human-rights", "category": "topic"},
    {"name_en": "Technology", "name_fa": "فناوری", "slug": "technology", "category": "topic"},
    {"name_en": "Climate Change", "name_fa": "تغییرات اقلیمی", "slug": "climate", "category": "topic"},
    {"name_en": "Migration", "name_fa": "مهاجرت", "slug": "migration", "category": "topic"},
    {"name_en": "Terrorism", "name_fa": "تروریسم", "slug": "terrorism", "category": "topic"},
    {"name_en": "Democracy", "name_fa": "دموکراسی", "slug": "democracy", "category": "topic"},
    {"name_en": "Trade", "name_fa": "تجارت", "slug": "trade", "category": "topic"},
    {"name_en": "Healthcare", "name_fa": "بهداشت و درمان", "slug": "healthcare", "category": "topic"},
    {"name_en": "Education", "name_fa": "آموزش", "slug": "education", "category": "topic"},
    {"name_en": "Cybersecurity", "name_fa": "امنیت سایبری", "slug": "cyber", "category": "topic"},
    {"name_en": "Artificial Intelligence", "name_fa": "هوش مصنوعی", "slug": "ai", "category": "topic"},
    {"name_en": "Nuclear Proliferation", "name_fa": "گسترش هسته‌ای", "slug": "proliferation", "category": "topic"},
    {"name_en": "Military", "name_fa": "نظامی", "slug": "military", "category": "topic"},

    # Policy Areas
    {"name_en": "Defense", "name_fa": "دفاع", "slug": "defense", "category": "policy_area"},
    {"name_en": "Diplomacy", "name_fa": "دیپلماسی", "slug": "diplomacy", "category": "policy_area"},
    {"name_en": "Foreign Policy", "name_fa": "سیاست خارجی", "slug": "foreign-policy", "category": "policy_area"},
    {"name_en": "Domestic Policy", "name_fa": "سیاست داخلی", "slug": "domestic-policy", "category": "policy_area"},
    {"name_en": "Intelligence", "name_fa": "اطلاعات", "slug": "intelligence", "category": "policy_area"},
    {"name_en": "Arms Control", "name_fa": "کنترل تسلیحات", "slug": "arms-control", "category": "policy_area"},
    {"name_en": "Conflict Resolution", "name_fa": "حل و فصل منازعات", "slug": "conflict-resolution", "category": "policy_area"},
    {"name_en": "Development", "name_fa": "توسعه", "slug": "development", "category": "policy_area"},
    {"name_en": "Governance", "name_fa": "حکمرانی", "slug": "governance", "category": "policy_area"},
    {"name_en": "International Law", "name_fa": "حقوق بین‌الملل", "slug": "international-law", "category": "policy_area"},
    {"name_en": "Public Health", "name_fa": "بهداشت عمومی", "slug": "public-health", "category": "policy_area"},
    {"name_en": "Environmental Policy", "name_fa": "سیاست محیط زیست", "slug": "environment", "category": "policy_area"},
    {"name_en": "Economic Policy", "name_fa": "سیاست اقتصادی", "slug": "economic-policy", "category": "policy_area"},
    {"name_en": "Social Policy", "name_fa": "سیاست اجتماعی", "slug": "social-policy", "category": "policy_area"},
]


async def seed_tags():
    """Seed the database with predefined tags."""
    async with get_db() as db:
        print("Seeding tags...")

        for tag_data in TAGS_DATA:
            # Check if tag already exists
            from sqlalchemy import select
            result = await db.execute(
                select(Tag).where(Tag.slug == tag_data["slug"])
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"  ✓ {tag_data['name_en']} already exists")
                continue

            # Create new tag
            tag = Tag(**tag_data)
            db.add(tag)
            print(f"  + Added {tag_data['name_en']} ({tag_data['category']})")

        await db.commit()

        # Print summary
        regions = sum(1 for t in TAGS_DATA if t["category"] == "region")
        topics = sum(1 for t in TAGS_DATA if t["category"] == "topic")
        policy_areas = sum(1 for t in TAGS_DATA if t["category"] == "policy_area")

        print(f"\n✅ Successfully seeded {len(TAGS_DATA)} tags:")
        print(f"   - {regions} regions")
        print(f"   - {topics} topics")
        print(f"   - {policy_areas} policy areas")


if __name__ == "__main__":
    asyncio.run(seed_tags())
