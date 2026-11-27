from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import settings

# Check if connection URL points to a pooled host (e.g. Neon pgbouncer)
is_pooled = "pooler" in settings.DATABASE_URL or "-pooler" in settings.DATABASE_URL

connect_args: dict[str, Any] = {}
if is_pooled:
    # Disable prepared statements on pooled host for asyncpg
    connect_args["statement_cache_size"] = 0

engine_kwargs: dict[str, Any] = {
    "pool_pre_ping": True,
    "connect_args": connect_args,
    "echo": False,
}

if settings.APP_ENV == "test":
    engine_kwargs["poolclass"] = NullPool
else:
    engine_kwargs["pool_size"] = 5
    engine_kwargs["max_overflow"] = 10

engine: AsyncEngine = create_async_engine(
    settings.async_database_url,
    **engine_kwargs,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
