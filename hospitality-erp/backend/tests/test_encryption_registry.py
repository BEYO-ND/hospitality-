"""Tests for the pluggable encryption and password-hashing registries.

No database needed.
"""
import pytest

from app.security import encryption, passwords


class XorMethod:
    """Test-only encryption method."""

    name = "xor-test"

    def __init__(self, key: int = 0x5A):
        self.key = key

    def _apply(self, data: bytes) -> bytes:
        return bytes(byte ^ self.key for byte in data)

    def encrypt(self, plaintext: bytes) -> bytes:
        return self._apply(plaintext)

    def decrypt(self, payload: bytes) -> bytes:
        return self._apply(payload)


class PlainHasher:
    """Test-only password hasher."""

    name = "plain-test"

    def hash(self, password: str) -> str:
        return f"plain-test${password}"

    def verify(self, password: str, stored: str) -> bool:
        return stored == f"plain-test${password}"


def test_default_round_trip() -> None:
    assert "none" in encryption.registered_methods()
    envelope = encryption.encrypt("tenant data")
    assert envelope.startswith("enc:v1:none:")
    assert encryption.decrypt(envelope) == "tenant data"


def test_new_method_does_not_break_existing_ciphertext() -> None:
    method = XorMethod()
    encryption.register(method)
    try:
        old_envelope = encryption.encrypt("old data", method="none")
        new_envelope = encryption.encrypt("new data", method="xor-test")
        assert "xor-test" in new_envelope
        # Old data keeps decrypting with the method recorded in its envelope.
        assert encryption.decrypt(old_envelope) == "old data"
        assert encryption.decrypt(new_envelope) == "new data"
    finally:
        encryption.unregister("xor-test")


def test_unknown_and_malformed_envelopes() -> None:
    with pytest.raises(encryption.UnknownMethod):
        encryption.decrypt("enc:v1:not-registered:AAAA")
    with pytest.raises(encryption.EncryptionError):
        encryption.decrypt("plain text")
    with pytest.raises(encryption.EncryptionError):
        encryption.decrypt("enc:v1:none")
    with pytest.raises(encryption.UnknownMethod):
        encryption.encrypt("data", method="not-registered")


def test_decrypt_observer_receives_the_method_name() -> None:
    seen: list[str] = []
    encryption.set_decrypt_observer(seen.append)
    try:
        encryption.decrypt(encryption.encrypt("data"))
    finally:
        encryption.set_decrypt_observer(None)
    assert seen == ["none"]


def test_password_hasher_registry_keeps_legacy_hashes_valid() -> None:
    legacy = passwords.hash_password("secret", method="scrypt")
    assert legacy.startswith("scrypt$")
    assert passwords.verify_password("secret", legacy)
    assert not passwords.verify_password("wrong", legacy)

    passwords.register_hasher(PlainHasher())
    try:
        new_hash = passwords.hash_password("secret", method="plain-test")
        assert new_hash == "plain-test$secret"
        assert passwords.verify_password("secret", new_hash)
        # The legacy scrypt hash still verifies after the new hasher exists.
        assert passwords.verify_password("secret", legacy)
    finally:
        passwords.unregister_hasher("plain-test")

    assert not passwords.verify_password("secret", "unknown-scheme$value")
