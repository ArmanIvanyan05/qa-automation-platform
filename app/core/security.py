from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return password_hash.verify(password, encoded)


def create_token(subject: str, token_type: Literal["access", "refresh"], settings: Settings) -> str:
    now = datetime.now(UTC)
    delta = (
        timedelta(minutes=settings.access_token_minutes)
        if token_type == "access"
        else timedelta(days=settings.refresh_token_days)
    )
    return jwt.encode(
        {"sub": subject, "type": token_type, "iat": now, "exp": now + delta},
        settings.secret_key,
        algorithm="HS256",
    )


def decode_token(
    token: str, expected_type: Literal["access", "refresh"], settings: Settings
) -> str:
    payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    if payload.get("type") != expected_type or not isinstance(payload.get("sub"), str):
        raise jwt.InvalidTokenError("Invalid token type")
    return str(payload["sub"])
