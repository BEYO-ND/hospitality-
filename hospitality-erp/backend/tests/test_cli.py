"""Tests for the management CLI that do not need a database."""
import json

from app.cli import export_openapi


def test_export_openapi(tmp_path) -> None:
    output = tmp_path / "openapi.json"
    export_openapi(str(output))
    spec = json.loads(output.read_text(encoding="utf-8"))
    assert spec["info"]["title"] == "Hospitality Management ERP"
    assert spec["openapi"].startswith("3.")
    assert "/api/v1/reservations" in spec["paths"]
    assert "/api/v1/auth/login" in spec["paths"]
