"""Request size limits: the body is capped before parsing, strings are capped per field."""
import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import create_app
from app.schemas.auth import ChangePasswordRequest, LoginRequest
from app.schemas.base import ApiModel
from app.settings import get_settings


@pytest.fixture
def client_with_small_limit(monkeypatch):
    monkeypatch.setenv("HOSPITALITY_MAX_REQUEST_BODY_BYTES", "16")
    get_settings.cache_clear()
    test_app = create_app()

    @test_app.post("/echo")
    async def echo(request: Request) -> dict:
        return {"size": len(await request.body())}

    try:
        yield TestClient(test_app)
    finally:
        get_settings.cache_clear()


def test_small_body_passes(client_with_small_limit) -> None:
    response = client_with_small_limit.post("/echo", content=b"small")
    assert response.status_code == 200
    assert response.json() == {"size": 5}


def test_declared_content_length_is_rejected_before_reading(client_with_small_limit) -> None:
    response = client_with_small_limit.post("/echo", content=b"x" * 32)
    assert response.status_code == 413
    assert response.json()["code"] == "payload_too_large"
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_chunked_body_is_rejected_while_reading(client_with_small_limit) -> None:
    def chunks():
        yield b"x" * 10
        yield b"x" * 10

    response = client_with_small_limit.post("/echo", content=chunks())
    assert response.status_code == 413
    assert response.json()["code"] == "payload_too_large"


def test_schema_base_caps_string_fields() -> None:
    assert ApiModel.model_config["str_max_length"] == 10_000
    with pytest.raises(ValidationError):
        LoginRequest(email="a@example.com", password="x" * 10_001, tenant_code="demo")
    LoginRequest(email="a@example.com", password="x" * 100, tenant_code="demo")


def test_explicit_field_caps_still_apply() -> None:
    with pytest.raises(ValidationError):
        ChangePasswordRequest(current_password="x", new_password="short")
