"""Tests require an explicit, disposable database. Never derive a URL from production."""
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from unittest.mock import AsyncMock, patch
from app.main import app
from app.database import Base, get_db_session

@pytest_asyncio.fixture
async def db_session():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('Set TEST_DATABASE_URL to a migrated disposable database ending in _test')
    parsed = make_url(url)
    if not parsed.database or not parsed.database.endswith('_test'):
        raise RuntimeError('Refusing to reset a database without the _test suffix')
    engine = create_async_engine(url, poolclass=NullPool)
    async with engine.begin() as conn:
        tables = ', '.join('"'+t.name+'"' for t in Base.metadata.sorted_tables)
        await conn.execute(text('TRUNCATE ' + tables + ' RESTART IDENTITY CASCADE'))
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()

@pytest_asyncio.fixture
async def client(db_session):
    async def override():
        yield db_session
    app.dependency_overrides[get_db_session] = override
    try:
        with patch('app.middleware.rate_limit.RateLimitMiddleware._check_rate', AsyncMock(return_value=(True,50,0))):
            async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as ac:
                yield ac
    finally:
        app.dependency_overrides.clear()

@pytest.fixture
def sample_user_data():
    return {'email':'test@example.com','password':'TestPassword123!','full_name':'Test User'}
