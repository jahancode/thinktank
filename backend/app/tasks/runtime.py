"""One engine and async client lifecycle per Celery invocation."""

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from app.config import settings


def run(factory):
    async def execute():
        engine = create_async_engine(settings.database_url, poolclass=NullPool)
        session = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with session() as db:
                result = await factory(db)
                await db.commit()
                return result
        finally:
            await engine.dispose()

    return asyncio.run(execute())
