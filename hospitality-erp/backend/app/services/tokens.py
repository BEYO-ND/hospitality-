"""Access-token creation and verification (R-11).

Short-lived HS256 JWTs carrying the tenant, membership and session. The
refresh token stays opaque and is stored only as a hash in user_session.
"""
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.settings import get_settings

ALGORITHM = "HS256"
PAIRING_TOKEN_TYPE = "pos_pair"


class InvalidToken(Exception):
    pass


def create_access_token(
    *,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    session_id: uuid.UUID,
) -> tuple[str, str]:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    jti = uuid.uuid4().hex
    payload = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "mid": str(membership_id),
        "sid": str(session_id),
        "jti": jti,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM), jti


def _verification_keys() -> list[str]:
    """Current key first, then the previous one during a rotation window."""
    settings = get_settings()
    keys = [settings.secret_key]
    if settings.secret_key_previous and settings.secret_key_previous not in keys:
        keys.append(settings.secret_key_previous)
    return keys


def decode_access_token(token: str) -> dict:
    last_error: Exception | None = None
    for key in _verification_keys():
        try:
            return jwt.decode(token, key, algorithms=[ALGORITHM])
        except jwt.PyJWTError as exc:
            last_error = exc
    raise InvalidToken("Invalid or expired access token") from last_error


def create_pos_pairing_token(*, tenant_id: uuid.UUID, terminal_id: uuid.UUID, minutes: int = 15) -> str:
    """Short-lived token that binds a shared tablet to one terminal."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "typ": PAIRING_TOKEN_TYPE,
        "tid": str(tenant_id),
        "term": str(terminal_id),
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_pos_pairing_token(token: str) -> dict:
    """Verify a pairing token (same key-rotation support as access tokens)."""
    last_error: Exception | None = None
    for key in _verification_keys():
        try:
            claims = jwt.decode(token, key, algorithms=[ALGORITHM])
        except jwt.PyJWTError as exc:
            last_error = exc
            continue
        if claims.get("typ") != PAIRING_TOKEN_TYPE or not claims.get("tid") or not claims.get("term"):
            raise InvalidToken("Invalid pairing token")
        return claims
    raise InvalidToken("Invalid or expired pairing token") from last_error
