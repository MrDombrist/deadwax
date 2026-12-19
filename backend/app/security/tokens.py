"""Access tokens are short JWTs, refresh tokens are random strings stored only as sha256"""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from app.core.errors import Unauthorized


def utcnow() -> datetime:
    return datetime.now(UTC)


def create_access_token(user_id: uuid.UUID, role: str) -> tuple[str, int]:
    s = get_settings()
    now = utcnow()
    ttl = s.access_token_ttl_min * 60
    claims = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iss": s.jwt_issuer,
        "aud": s.jwt_audience,
        "iat": now,
        "exp": now + timedelta(seconds=ttl),
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(claims, s.jwt_secret.get_secret_value(), algorithm=s.jwt_algorithm)
    return token, ttl


def decode_access_token(token: str) -> uuid.UUID:
    s = get_settings()
    try:
        # algorithm is pinned, so "alg": "none" or a swapped algorithm fails here
        claims = jwt.decode(
            token,
            s.jwt_secret.get_secret_value(),
            algorithms=[s.jwt_algorithm],
            audience=s.jwt_audience,
            issuer=s.jwt_issuer,
            options={"require": ["exp", "iat", "sub", "iss", "aud", "type"]},
        )
        if claims["type"] != "access":
            raise jwt.InvalidTokenError("wrong token type")
        return uuid.UUID(claims["sub"])
    except (jwt.PyJWTError, ValueError) as e:
        raise Unauthorized("Invalid or expired token") from e


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def new_refresh_token() -> tuple[str, str]:
    """(raw value for the cookie, hash for the database)"""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz"


def short_code(length: int = 8) -> str:
    """Share codes and order numbers: no 0/O or 1/l/I, easy to read out loud"""
    return "".join(secrets.choice(_ALPHABET) for _ in range(length))
