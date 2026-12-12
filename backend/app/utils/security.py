"""Password hashing (bcrypt) and JWT helpers. Secrets come from environment variables only."""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt

from app.config import get_settings


class TokenError(Exception):
    """Raised for any invalid, expired or malformed token."""


def hash_password(password: str) -> str:
    # bcrypt only uses the first 72 bytes; the schema caps passwords at 72 bytes so nothing is silently dropped.
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# A real bcrypt hash of a random value, used to keep login timing similar when the email is unknown.
DUMMY_HASH = bcrypt.hashpw(b"scamshield-timing-equaliser", bcrypt.gensalt()).decode("utf-8")


def create_access_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    s = get_settings()
    if not s.jwt_configured:
        raise RuntimeError("JWT_SECRET is missing or too short (use at least 32 characters).")
    now = datetime.now(timezone.utc)
    exp = now + (expires_delta if expires_delta is not None else timedelta(minutes=s.access_token_expire_minutes))
    return jwt.encode({"sub": subject, "iat": now, "exp": exp}, s.jwt_secret, algorithm=s.jwt_algorithm)


def decode_access_token(token: str) -> str:
    """Return the subject (user id) or raise TokenError."""
    s = get_settings()
    if not s.jwt_configured:
        raise TokenError("server not configured")
    try:
        payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError as exc:
        raise TokenError(type(exc).__name__) from exc
    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise TokenError("bad subject")
    return sub
