import os
from sqlalchemy.ext.declarative import declarative_base
import asyncpg
from loguru import logger
from app.config.config import get_settings

settings = get_settings()

Base = declarative_base()

# Module-level pool references — initialised during lifespan startup
_write_pool: asyncpg.Pool | None = None
_read_pool: asyncpg.Pool | None = None

write_dsn = (
    f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)

#using the same as write for keeping it simple
read_dsn = (
    f"postgresql://{os.getenv('READ_DB_USER')}:{os.getenv('READ_DB_PASSWORD')}"
    f"@{os.getenv('READ_DB_HOST')}:{os.getenv('READ_DB_PORT')}/{os.getenv('READ_DB_NAME')}"
)

async def init_pools() -> None:
    """Create read and write connection pools.

    asyncpg pools:
    - Acquire a connection only for the duration of a query.
    - Release it immediately afterward — no idle connection held open.
    - max_inactive_connection_lifetime reaps connections idle longer than N seconds.
    """
    global _write_pool, _read_pool

    pool_kwargs = dict(
        min_size=settings.DB_POOL_MIN_SIZE,
        max_size=settings.DB_POOL_MAX_SIZE,
        max_inactive_connection_lifetime=settings.DB_POOL_MAX_INACTIVE_CONN_LIFETIME,
    )

    logger.info("Initialising database pools")

    _write_pool = await asyncpg.create_pool(
        dsn=write_dsn,
        ssl="disable",
        **pool_kwargs,
    )
    logger.info("Write pool ready", max_size=settings.DB_POOL_MAX_SIZE)

    _read_pool = await asyncpg.create_pool(
        dsn=read_dsn,
        ssl="disable",
        **pool_kwargs,
    )
    logger.info("Read pool ready", max_size=settings.DB_POOL_MAX_SIZE)


async def close_pools() -> None:
    """Gracefully close both pools — called on SIGTERM / lifespan shutdown."""
    global _write_pool, _read_pool

    if _write_pool:
        await _write_pool.close()
        logger.info("Write pool closed")

    if _read_pool:
        await _read_pool.close()
        logger.info("Read pool closed")


def get_write_pool() -> asyncpg.Pool:
    if _write_pool is None:
        raise RuntimeError("Write pool has not been initialised")
    return _write_pool


def get_read_pool() -> asyncpg.Pool:
    if _read_pool is None:
        raise RuntimeError("Read pool has not been initialised")
    return _read_pool
