"""Synthetic browser fixtures; refuses to touch a non-browser-test database."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from sqlalchemy.engine import make_url
from app.config import settings
from app.database import get_db
from app.models.user import User, UserRole
from app.models.source import Source
from app.models.report import Report, ReportStatus
from app.services.auth import hash_password


async def main():
    if not make_url(settings.database_url).database.endswith('_browser_test'):
        raise RuntimeError('Only a disposable _browser_test database is permitted')
    async with get_db() as db:
        source=(await db.execute(select(Source).where(Source.slug=='smoke-test'))).scalar_one_or_none()
        if not source:
            source=Source(name='Browser Test Source',slug='smoke-test',base_url='https://example.org')
            db.add(source)
            await db.flush()
        if not (await db.execute(select(Report.id).where(Report.original_url=='https://example.org/smoke-browser'))).first():
            db.add(Report(source_id=source.id,title_en='Release browser acceptance report',title_fa='Release browser test',
                content_en='Synthetic research content. '*100,content_fa='این یک متن فارسی برای آزمون رابط کاربری است. '*100,
                summary_en='Acceptance test summary.',status=ReportStatus.TRANSLATED,
                original_url='https://example.org/smoke-browser',published_at=datetime.now(timezone.utc)))
        if not (await db.execute(select(User.id).where(User.email=='admin-browser@example.com'))).first():
            db.add(User(email='admin-browser@example.com',password_hash=hash_password('TestAdminPassword123!'),role=UserRole.ADMIN))
    print('Synthetic browser fixtures ready')


if __name__=='__main__':
    asyncio.run(main())
