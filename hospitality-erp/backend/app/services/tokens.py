"""Access-token creation and verification (R-11).

Short-lived HS256 JWTs carrying the tenant, membership and session. The
refresh token stays opaque and is stored only as a hash in user_session.
"""
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.settings import get_settings

ALGORITHM = "HS256"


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


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
    except jwt.PyJWTError as exc:
        raise InvalidToken("Invalid or expired access token") from exc
