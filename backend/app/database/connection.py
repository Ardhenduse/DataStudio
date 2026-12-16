"""Database connections: SQLAlchemy async engine for app metadata & asyncpg pool for read-only analytics."""

import logging
from typing import AsyncGenerator, Optional

import asyncpg
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import text

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

app_engine: AsyncEngine = create_async_engine(
    settings.app_database_url,
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)

business_engine: AsyncEngine = create_async_engine(
    settings.business_inspector_url,
    echo=False,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=app_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

_readonly_pool: Optional[asyncpg.Pool] = None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async SQLAlchemy session for app metadata."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_readonly_pool() -> asyncpg.Pool:
    """Initialize the read-only asyncpg pool used for AI-generated & explorer queries."""
    global _readonly_pool
    if _readonly_pool is None:
        _readonly_pool = await asyncpg.create_pool(
            dsn=settings.readonly_dsn,
            min_size=1,
            max_size=10,
            command_timeout=settings.QUERY_TIMEOUT_MS / 1000.0,
        )
        logger.info("Initialized read-only PostgreSQL pool")
    return _readonly_pool


async def get_readonly_pool() -> asyncpg.Pool:
    if _readonly_pool is None:
        return await init_readonly_pool()
    return _readonly_pool


async def close_db_connections() -> None:
    global _readonly_pool
    if _readonly_pool is not None:
        await _readonly_pool.close()
        _readonly_pool = None
        logger.info("Closed read-only PostgreSQL pool")
    await business_engine.dispose()
    await app_engine.dispose()
    logger.info("Disposed SQLAlchemy engines")


async def check_postgres_health() -> dict:
    """Verify PostgreSQL connectivity for both app metadata DB and business analytics DB."""
    try:
        async with app_engine.connect() as conn:
            result = await conn.execute(text("SELECT version()"))
            version = result.scalar_one()
        async with business_engine.connect() as bconn:
            await bconn.execute(text("SELECT 1"))
        return {
            "status": "connected",
            "version": str(version).split(",")[0],
            "app_database": settings.DATABASE_NAME,
            "business_database": f"{settings.business_host}:{settings.business_port}/{settings.business_name}",
        }
    except Exception as exc:
        logger.error("PostgreSQL health check failed: %s", exc)
        sys_err = str(exc.__cause__ or exc).splitlines()[0]
        return {
            "status": "unavailable",
            "error": "Database connection failed",
            "system_error": sys_err,
        }
