import asyncpg
from loguru import logger


async def get_user_by_email(conn: asyncpg.Connection, email: str) -> asyncpg.Record | None:
    return await conn.fetchrow(
        "SELECT id, name, email, password,created_at FROM users WHERE email = $1",
        email,
    )


async def get_user_by_id(conn: asyncpg.Connection, user_id: str) -> asyncpg.Record | None:
    return await conn.fetchrow(
        "SELECT id, name, email, created_at FROM users WHERE id = $1::uuid",
        user_id,
    )


async def create_user(
    conn: asyncpg.Connection,
    name: str,
    email: str,
    hashed_password: str,
) -> asyncpg.Record:
    logger.debug("Inserting new user", email=email)
    return await conn.fetchrow(
        """
        INSERT INTO users (name, email, password)
        VALUES ($1, $2, $3)
        RETURNING id, name, email, created_at
        """,
        name,
        email,
        hashed_password,
    )