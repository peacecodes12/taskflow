from datetime import datetime, timedelta, timezone
import hashlib
from typing import Any

import bcrypt
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config.config import get_settings


settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto",bcrypt__truncate_error=False)


def hash_password(password: str) -> str:
    # SHA-256 produces 64 hex chars (well under 72 bytes)
    pre_hashed = hashlib.sha256(password.encode()).hexdigest()
    return bcrypt.hashpw(pre_hashed.encode(), bcrypt.gensalt(rounds=12)).decode()

def verify_password(plain: str, hashed: str) -> bool:
    pre_hashed = hashlib.sha256(plain.encode()).hexdigest()
    return bcrypt.checkpw(pre_hashed.encode(), hashed.encode())


def create_access_token(user_id: str, email: str) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(hours=24)

    payload = {
        "sub": user_id,
        "email": email,
        "exp": expire,
        "iat": now,
    }

    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """Returns payload dict or None if invalid / expired."""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None