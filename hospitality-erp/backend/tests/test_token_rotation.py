"""Secret-key rotation: old keys stay valid during the overlap window."""
import uuid

import pytest

from app.services.tokens import InvalidToken, create_access_token, decode_access_token
from app.settings import get_settings

OLD_KEY = "old-secret-" + "o" * 32
NEW_KEY = "new-secret-" + "n" * 32


def _claim_token() -> tuple[str, uuid.UUID]:
    tenant_id = uuid.uuid4()
    token, _ = create_access_token(
        user_id=uuid.uuid4(),
        tenant_id=tenant_id,
        membership_id=uuid.uuid4(),
        session_id=uuid.uuid4(),
    )
    return token, tenant_id


def _configure(monkeypatch, *, current: str, previous: str | None) -> None:
    monkeypatch.setenv("HOSPITALITY_SECRET_KEY", current)
    if previous is None:
        monkeypatch.delenv("HOSPITALITY_SECRET_KEY_PREVIOUS", raising=False)
    else:
        monkeypatch.setenv("HOSPITALITY_SECRET_KEY_PREVIOUS", previous)
    get_settings.cache_clear()


def test_previous_key_is_accepted_then_retired(monkeypatch) -> None:
    try:
        _configure(monkeypatch, current=OLD_KEY, previous=None)
        token, tenant_id = _claim_token()

        # Rotation: new key signs, old key still verifies.
        _configure(monkeypatch, current=NEW_KEY, previous=OLD_KEY)
        claims = decode_access_token(token)
        assert claims["tid"] == str(tenant_id)

        # After the overlap window the old key is removed.
        _configure(monkeypatch, current=NEW_KEY, previous=None)
        with pytest.raises(InvalidToken):
            decode_access_token(token)
    finally:
        get_settings.cache_clear()


def test_previous_key_must_not_be_the_dev_default_outside_local(monkeypatch) -> None:
    from pydantic import ValidationError

    from app.settings import DEV_SECRET_KEY, Settings

    with pytest.raises(ValidationError, match="HOSPITALITY_SECRET_KEY_PREVIOUS"):
        Settings(environment="production", secret_key=NEW_KEY, secret_key_previous=DEV_SECRET_KEY)
    Settings(environment="local", secret_key=NEW_KEY, secret_key_previous=DEV_SECRET_KEY)
