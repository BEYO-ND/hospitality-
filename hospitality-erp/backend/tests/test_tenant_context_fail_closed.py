"""Tenant context fails closed: no default tenant, ever."""
import asyncio
import uuid

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.dependencies import get_principal, get_tenant_id
from app.tenant_context import tenant_session


def _request() -> Request:
    return Request({"type": "http", "method": "GET", "path": "/", "headers": []})


@pytest.mark.parametrize("claims", [{"sub": "x"}, {"tid": "not-a-uuid"}, {"tid": None}])
def test_invalid_tenant_claim_is_rejected(claims: dict) -> None:
    with pytest.raises(HTTPException) as excinfo:
        asyncio.run(get_tenant_id(_request(), x_tenant_id=None, claims=claims))
    assert excinfo.value.status_code == 401


def test_missing_context_is_rejected() -> None:
    with pytest.raises(HTTPException) as excinfo:
        asyncio.run(get_tenant_id(_request(), x_tenant_id=None, claims=None))
    assert excinfo.value.status_code == 401


def test_verified_claim_wins_over_the_local_header() -> None:
    tenant_id = uuid.uuid4()
    result = asyncio.run(
        get_tenant_id(_request(), x_tenant_id=str(uuid.uuid4()), claims={"tid": str(tenant_id)})
    )
    assert result == tenant_id


def test_principal_without_membership_claim_is_rejected() -> None:
    claims = {"tid": str(uuid.uuid4()), "sid": str(uuid.uuid4())}
    with pytest.raises(HTTPException) as excinfo:
        asyncio.run(get_principal(_request(), tenant_id=uuid.uuid4(), session=object(), claims=claims))
    assert excinfo.value.status_code == 401


def test_tenant_session_rejects_a_non_uuid() -> None:
    async def _run() -> None:
        async with tenant_session("tenant-1"):  # type: ignore[arg-type]
            pass

    with pytest.raises(ValueError, match="verified tenant UUID"):
        asyncio.run(_run())
