"""HTTP idempotency for write endpoints (``Idempotency-Key`` header).

The first response for a key is cached in Redis and replayed for retries, so a
client that times out can safely retry a money- or stock-moving call. Keys are
scoped to the authenticated tenant, and reusing a key with a different request
is rejected instead of returning a misleading response.
"""
import base64
import hashlib
import json
import logging
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.routing import APIRoute
from redis.asyncio import Redis
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.errors import error_response, http_exception_handler
from app.services.tokens import InvalidToken, decode_access_token
from app.settings import get_settings

logger = logging.getLogger(__name__)

_WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
_MAX_KEY_LENGTH = 200
_REPLAYED_HEADER = "Idempotent-Replayed"


def _tenant_id(request: Request) -> str | None:
    """Tenant from the bearer token, without trusting any request-supplied id."""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    try:
        return decode_access_token(token.strip()).get("tid")
    except InvalidToken:
        return None


def _storage_key(tenant_id: str, key: str) -> str:
    return f"idempotency:{tenant_id}:{hashlib.sha256(key.encode()).hexdigest()}"


def _fingerprint(request: Request, body: bytes) -> str:
    digest = hashlib.sha256()
    digest.update(request.method.encode())
    digest.update(request.url.path.encode())
    digest.update(request.url.query.encode())
    digest.update(body)
    return digest.hexdigest()


def _buffer_body_for_downstream(request: Request, body: bytes) -> None:
    """Re-inject the body we consumed so FastAPI can still parse it."""
    sent = False
    original_receive = request.receive

    async def receive() -> dict:
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return await original_receive()

    request._receive = receive


def _serialize(fingerprint: str, response: Response) -> str | None:
    body = getattr(response, "body", None)
    if body is None:
        return None
    return json.dumps(
        {
            "fingerprint": fingerprint,
            "status_code": response.status_code,
            "media_type": response.media_type,
            "body": base64.b64encode(body).decode(),
        }
    )


def _replay(stored: dict) -> Response:
    return Response(
        content=base64.b64decode(stored["body"]),
        status_code=int(stored["status_code"]),
        media_type=stored.get("media_type"),
        headers={_REPLAYED_HEADER: "true"},
    )


async def _load(redis: Redis, key: str) -> dict | None:
    raw = await redis.get(key)
    return json.loads(raw) if raw else None


async def _close(redis: Redis) -> None:
    try:
        await redis.aclose()
    except Exception:
        pass


class IdempotentRoute(APIRoute):
    """Route class that converts ``Idempotency-Key`` retries into replays."""

    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            settings = get_settings()
            key = request.headers.get("Idempotency-Key")
            if key and len(key) > _MAX_KEY_LENGTH:
                return error_response(request, 400, f"Idempotency-Key must be at most {_MAX_KEY_LENGTH} characters")
            tenant_id = _tenant_id(request) if key else None
            if (
                not settings.idempotency_enabled
                or not key
                or tenant_id is None
                or request.method not in _WRITE_METHODS
            ):
                return await original(request)

            body = await request.body()
            _buffer_body_for_downstream(request, body)
            fingerprint = _fingerprint(request, body)
            storage_key = _storage_key(tenant_id, key)
            lock_key = f"{storage_key}:lock"
            try:
                redis = Redis.from_url(
                    settings.redis_url,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
            except Exception as exc:
                logger.warning("Idempotency store unavailable (%s); executing request", type(exc).__name__)
                return await original(request)
            try:
                try:
                    stored = await _load(redis, storage_key)
                    if stored is not None:
                        if stored.get("fingerprint") != fingerprint:
                            return error_response(
                                request, 422, "Idempotency-Key was reused with a different request"
                            )
                        return _replay(stored)
                    locked = await redis.set(lock_key, "1", nx=True, ex=settings.idempotency_lock_seconds)
                    if not locked:
                        return error_response(
                            request, 409, "A request with this Idempotency-Key is already in progress"
                        )
                except Exception as exc:
                    # Losing the store must not block the business operation.
                    logger.warning("Idempotency store unavailable (%s); executing request", type(exc).__name__)
                    return await original(request)

                try:
                    try:
                        response = await original(request)
                    except StarletteHTTPException as exc:
                        response = await http_exception_handler(request, exc)
                    payload = _serialize(fingerprint, response)
                    if payload is not None:
                        try:
                            await redis.set(storage_key, payload, ex=settings.idempotency_ttl_hours * 3600)
                        except Exception as exc:
                            logger.warning("Could not store idempotent response (%s)", type(exc).__name__)
                    return response
                finally:
                    try:
                        await redis.delete(lock_key)
                    except Exception:
                        pass
            finally:
                await _close(redis)

        return handler
