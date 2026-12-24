"""Security guards: authorization on every route, headers and outbound URLs."""
import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.main import app
from app.security.urls import UnsafeUrl, validate_outbound_url

# Reachable without a tenant permission: public endpoints, authenticated-only
# endpoints (principal required) and tenant-settings reads (RLS-scoped to the
# caller's own tenant).
UNGUARDED_ROUTES = {
    "/health",
    "/health/live",
    "/health/ready",
    "/metrics",
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
    "/api/v1/auth/accept-invitation",
    "/api/v1/pos/sessions",
    "/api/v1/auth/logout",
    "/api/v1/auth/change-password",
    "/api/v1/me/permissions",
    "/api/v1/auth/my-tenants",
    "/api/v1/auth/switch-tenant",
    "/api/v1/search",
    "/api/v1/tenant-settings",
}


def _has_permission_guard(dependant) -> bool:
    for dependency in dependant.dependencies:
        if getattr(dependency.call, "permission_code", None):
            return True
        if _has_permission_guard(dependency):
            return True
    return False


def test_every_route_is_authorized() -> None:
    offenders = []
    for route in app.routes:
        if not isinstance(route, APIRoute) or route.path in UNGUARDED_ROUTES:
            continue
        if route.path.startswith("/api/v1/docs") or route.path in {"/api/v1/openapi.json", "/openapi.json"}:
            continue
        if not _has_permission_guard(route.dependant):
            offenders.append((sorted(route.methods), route.path))
    assert offenders == []


def test_security_headers_are_set() -> None:
    response = TestClient(app).get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/hook",
        "https://8.8.8.8/hook",
    ],
)
def test_public_outbound_urls_pass(url: str) -> None:
    assert validate_outbound_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/hook",
        "file:///etc/passwd",
        "ftp://example.com/hook",
        "https://localhost/hook",
        "https://127.0.0.1/hook",
        "https://10.0.0.5/hook",
        "https://169.254.169.254/latest/meta-data",
        "https://[::1]/hook",
        "https://metadata.google.internal/computeMetadata",
        "https://printer.local/hook",
        "https:///no-host",
    ],
)
def test_internal_or_unsafe_urls_are_rejected(url: str) -> None:
    with pytest.raises(UnsafeUrl):
        validate_outbound_url(url)


def test_http_is_allowed_only_when_explicitly_permitted() -> None:
    assert validate_outbound_url("http://example.com/hook", allow_http=True) == "http://example.com/hook"
