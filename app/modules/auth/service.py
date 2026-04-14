from app.config.exceptions import ConflictException, UnauthorizedException
from app.modules.auth.utils import create_access_token, hash_password, verify_password
import asyncpg
from loguru import logger

from app.modules.auth import dbRepository as repo

async def register_user(pool: asyncpg.Pool, name: str, email: str, password: str) -> dict:
    async with pool.acquire() as conn:
        existing = await repo.get_user_by_email(conn, email)
        if existing:
            logger.warning("Registration attempted with existing email", email=email)
            raise ConflictException("An account with this email already exists")

        hashed = hash_password(password)
        user = await repo.create_user(conn, name, email, hashed)

        token = create_access_token(
            user_id=str(user["id"]),
            email=user["email"],
        )

    logger.info("New user registered", user_id=str(user["id"]), email=email)

    return {
        "token": token,
        "user": {
            "id": str(user["id"]),
            "name": user["name"],
            "email": user["email"],
        },
        "message":"New user registered successfully"
    }


async def login_user(pool: asyncpg.Pool, email: str, password: str) -> dict:
    async with pool.acquire() as conn:
        user = await repo.get_user_by_email(conn, email)

    # Same error for wrong email or wrong password — no enumeration
    if not user or not verify_password(password, user["password"]):
        logger.warning("Failed login attempt", email=email)
        raise UnauthorizedException("unauthorised")

    token = create_access_token(
    user_id=str(user["id"]),
    email=user["email"],
)

    logger.info("User logged in", user_id=str(user["id"]))
    return {
        "token": token,
        # "token_type": "bearer",
        "user": {
            "id": str(user["id"]),
            "name": user["name"],
            "email": user["email"],
            "created_at": user["created_at"].isoformat(),
        },
         "message":"User logged in successfully"
    }