from typing import Annotated

from app.config.config import get_settings
from app.config.database import get_read_pool, get_write_pool
from app.config.exceptions import UnauthorizedException
from app.modules.auth.utils import decode_access_token
import asyncpg
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)


def write_pool() -> asyncpg.Pool:
    return get_write_pool()


def read_pool() -> asyncpg.Pool:
    return get_read_pool()


WritePool = Annotated[asyncpg.Pool, Depends(write_pool)]
ReadPool  = Annotated[asyncpg.Pool, Depends(read_pool)]


# ── Auth dependency ───────────────────────────────────────────────────────────

async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    pool: ReadPool,
) -> dict:
    if not credentials:
        raise UnauthorizedException("unauthorized")

    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise UnauthorizedException("unauthorized")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("unauthorized")

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, email, created_at FROM users WHERE id = $1",
            user_id,
        )

    if not row:
        raise UnauthorizedException("unauthorised")

    return dict(row)


CurrentUser = Annotated[dict, Depends(get_current_user)]