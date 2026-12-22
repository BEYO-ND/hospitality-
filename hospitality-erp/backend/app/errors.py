"""Consistent API error envelope and exception handlers.

Every error leaves the API as ``{"code", "message", "request_id"}`` (plus
``errors`` for validation failures) and carries the same id in the
``X-Request-ID`` response header, so a user report can be traced in the logs.
"""
import logging
import uuid

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm.exc import StaleDataError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.concurrency import VersionConflict

logger = logging.getLogger(__name__)

REQUEST_ID_HEADER = "X-Request-ID"
_MAX_REQUEST_ID_LENGTH = 64
_ALLOWED_REQUEST_ID_CHARS = set("-_.")

_STATUS_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    422: "validation_error",
    429: "too_many_requests",
    500: "internal_error",
    503: "service_unavailable",
}

# One place for the "what do I do next" part of every error message.
_STATUS_HINTS = {
    400: "Check the submitted values and try again.",
    401: "Sign in again, or check the credentials and tenant code.",
    403: "Ask a tenant administrator to grant you access.",
    404: "Refresh the list: the record may have been removed.",
    405: "This action is not supported for this resource.",
    409: "Reload the record to get its latest state, then retry.",
    413: "Send a smaller request body.",
    422: "Correct the highlighted fields and resubmit.",
    429: "Wait a moment before retrying.",
    500: "Try again; if it persists, contact support with the request id.",
    503: "A dependency is unavailable; try again shortly.",
}
_DEFAULT_HINT = "Check the request and try again; quote the request id if it persists."


def clean_request_id(value: str | None) -> str | None:
    """Keep a client-supplied id only when it is short and log-safe."""
    if not value:
        return None
    value = value.strip()
    if not value or len(value) > _MAX_REQUEST_ID_LENGTH:
        return None
    if not all(character.isalnum() or character in _ALLOWED_REQUEST_ID_CHARS for character in value):
        return None
    return value


def new_request_id() -> str:
    return uuid.uuid4().hex


def request_id_of(request: Request) -> str:
    return getattr(request.state, "request_id", None) or new_request_id()


def error_response(
    request: Request,
    status_code: int,
    message: str,
    *,
    code: str | None = None,
    errors: list[dict[str, object]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = request_id_of(request)
    body: dict[str, object] = {
        "code": code or _STATUS_CODES.get(status_code, "error"),
        "message": message,
        "hint": _STATUS_HINTS.get(status_code, _DEFAULT_HINT),
        "request_id": request_id,
    }
    if errors is not None:
        body["errors"] = errors
    response = JSONResponse(status_code=status_code, content=body, headers=headers)
    response.headers[REQUEST_ID_HEADER] = request_id
    return response


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else _STATUS_CODES.get(exc.status_code, "Request failed")
    return error_response(request, exc.status_code, message, headers=exc.headers)


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [
        {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]} for error in exc.errors()
    ]
    return error_response(
        request,
        422,
        "Request validation failed",
        code="validation_error",
        errors=errors,
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Log the traceback with the request id, never the exception text in the response.
    logger.exception(
        "Unhandled error on %s %s",
        request.method,
        request.url.path,
        extra={"request_id": request_id_of(request)},
    )
    return error_response(
        request,
        500,
        "An unexpected error occurred. Quote the request id when contacting support.",
    )


async def version_conflict_handler(request: Request, exc: VersionConflict) -> JSONResponse:
    return error_response(request, 409, str(exc), code="conflict")


async def stale_data_handler(request: Request, exc: StaleDataError) -> JSONResponse:
    # Two writers edited the same row: the loser is told to reload instead of
    # silently overwriting the winner.
    logger.warning(
        "Stale write rejected on %s %s",
        request.method,
        request.url.path,
        extra={"request_id": request_id_of(request)},
    )
    return error_response(
        request,
        409,
        "The record was changed by someone else; reload and retry",
        code="conflict",
    )


async def database_unavailable_handler(request: Request, exc: OperationalError) -> JSONResponse:
    """A dead or unreachable database is a 503 with guidance, never a hang or a 500."""
    logger.error(
        "Database unavailable on %s %s",
        request.method,
        request.url.path,
        extra={"request_id": request_id_of(request)},
    )
    return error_response(
        request,
        503,
        "The database is unavailable right now. Try again shortly.",
        code="service_unavailable",
    )
