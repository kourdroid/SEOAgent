"""
F-05: Async database engine using asyncpg.

Replacing the synchronous SQLAlchemy engine with an async one is mandatory:
- FastAPI routes are async; sync DB calls block the event loop
- At ~10 concurrent requests, the sync engine causes head-of-line blocking
- pool_pre_ping keeps connections healthy across idle periods
"""
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import settings

# Convert psycopg URL to asyncpg (replace driver prefix)
# infra/.env uses postgresql+psycopg:// — asyncpg uses postgresql+asyncpg://
_async_url = settings.DATABASE_URL.replace(
    "postgresql+psycopg://", "postgresql+asyncpg://"
).replace(
    "postgresql://", "postgresql+asyncpg://"
)

engine = create_async_engine(
    _async_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.ENVIRONMENT == "development",
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async SQLAlchemy session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
