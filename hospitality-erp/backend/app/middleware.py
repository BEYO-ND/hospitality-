"""HTTP middleware."""
import logging
import time

from fastapi import Request

from app.errors import REQUEST_ID_HEADER, clean_request_id, error_response, new_request_id
from app.logging_config import (
    reset_correlation_id,
    reset_request_id,
    set_correlation_id,
    set_request_id,
)
from app.settings import get_settings

logger = logging.getLogger("app.request")

CORRELATION_ID_HEADER = "X-Correlation-ID"


async def body_size_limit_middleware(request: Request, call_next):
    """Reject oversized payloads before FastAPI parses or validates them."""
    limit = get_settings().max_request_body_bytes
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            declared = int(content_length)
        except ValueError:
            return error_response(request, 400, "Invalid Content-Length header")
        if declared > limit:
            return error_response(request, 413, f"Request body must be at most {limit} bytes")

    # Chunked bodies declare no length: buffer up to the limit and stop there,
    # then replay the body downstream.
    original_receive = request.receive
    chunks: list[bytes] = []
    total = 0
    while True:
        message = await original_receive()
        if message["type"] != "http.request":
            break
        chunk = message.get("body", b"")
        total += len(chunk)
        if total > limit:
            return error_response(request, 413, f"Request body must be at most {limit} bytes")
        chunks.append(chunk)
        if not message.get("more_body", False):
            break

    body = b"".join(chunks)
    sent = False

    async def receive() -> dict:
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return await original_receive()

    request._receive = receive
    return await call_next(request)


def _log_request(request: Request, request_id: str, status_code: int, started: float) -> None:
    logger.info(
        "request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": status_code,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        },
    )


async def request_id_middleware(request: Request, call_next):
    """Accept safe client ids or generate them, echo them back and log them."""
    request_id = clean_request_id(request.headers.get(REQUEST_ID_HEADER)) or new_request_id()
    # One correlation id spans the whole client operation (e.g. a sale and its
    # outbox events); the request id is unique per HTTP call.
    correlation_id = clean_request_id(request.headers.get(CORRELATION_ID_HEADER)) or request_id
    request.state.request_id = request_id
    request.state.correlation_id = correlation_id
    token = set_request_id(request_id)
    correlation_token = set_correlation_id(correlation_id)
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        _log_request(request, request_id, 500, started)
        raise
    finally:
        reset_correlation_id(correlation_token)
        reset_request_id(token)
    response.headers[REQUEST_ID_HEADER] = request_id
    response.headers[CORRELATION_ID_HEADER] = correlation_id
    _log_request(request, request_id, response.status_code, started)
    return response


SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    # The API only returns JSON and the docs page; nothing may be embedded.
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


async def security_headers_middleware(request: Request, call_next):
    """Apply the baseline browser security headers to every response."""
    response = await call_next(request)
    headers = dict(SECURITY_HEADERS)
    if request.url.path.startswith("/api/v1/docs"):
        # Swagger UI loads its assets from a CDN; keep it usable.
        headers.pop("Content-Security-Policy")
    for header, value in headers.items():
        response.headers.setdefault(header, value)
    if get_settings().environment != "local":
        # Only meaningful over HTTPS; TLS terminates in front of the app.
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response
