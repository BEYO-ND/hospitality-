"""Pluggable encryption with versioned envelopes.

A stored ciphertext records the method that produced it:

    enc:v1:<method>:<base64url payload>

so adding a new method never breaks data encrypted with an older one: decryption
always dispatches on the method recorded in the envelope. The active method for
new data is HOSPITALITY_ENCRYPTION_METHOD.

To add a method later: implement an object with `name`, `encrypt(bytes) -> bytes`
and `decrypt(bytes) -> bytes`, then call `register()` at startup. The `none`
method is the current default and stores the payload unchanged.
"""
from collections.abc import Callable
from typing import Protocol

from app.settings import get_settings

ENVELOPE_PREFIX = "enc:v1:"


class EncryptionError(Exception):
    """Base class for encryption failures."""


class UnknownMethod(EncryptionError):
    """Raised when no implementation is registered for a method name."""


class EncryptionMethod(Protocol):
    name: str

    def encrypt(self, plaintext: bytes) -> bytes: ...

    def decrypt(self, payload: bytes) -> bytes: ...


_REGISTRY: dict[str, EncryptionMethod] = {}
_decrypt_observer: Callable[[str], None] | None = None


def register(method: EncryptionMethod) -> None:
    if not getattr(method, "name", ""):
        raise ValueError("Encryption method needs a non-empty name")
    _REGISTRY[method.name] = method


def unregister(name: str) -> None:
    _REGISTRY.pop(name, None)


def get_method(name: str) -> EncryptionMethod:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise UnknownMethod(f"No encryption method registered as {name!r}") from None


def registered_methods() -> list[str]:
    return sorted(_REGISTRY)


def set_decrypt_observer(observer: Callable[[str], None] | None) -> None:
    """Hook called with the method name on every decrypt.

    The owner can wire this to an encryption-method usage model to count how often
    each method is used, without touching the crypto code.
    """
    global _decrypt_observer
    _decrypt_observer = observer


class NoneEncryption:
    """Current default: no data encryption, payload stored unchanged."""

    name = "none"

    def encrypt(self, plaintext: bytes) -> bytes:
        return plaintext

    def decrypt(self, payload: bytes) -> bytes:
        return payload


register(NoneEncryption())


def encrypt(plaintext: bytes | str, *, method: str | None = None) -> str:
    import base64

    active = method or get_settings().encryption_method
    implementation = get_method(active)
    raw = plaintext.encode() if isinstance(plaintext, str) else plaintext
    payload = implementation.encrypt(raw)
    return f"{ENVELOPE_PREFIX}{active}:{base64.urlsafe_b64encode(payload).decode()}"


def decrypt(envelope: str) -> str:
    import base64

    if not envelope.startswith(ENVELOPE_PREFIX):
        raise EncryptionError("Not an encryption envelope")
    method_name, _, encoded = envelope[len(ENVELOPE_PREFIX):].partition(":")
    if not method_name or not encoded:
        raise EncryptionError("Malformed encryption envelope")
    implementation = get_method(method_name)
    if _decrypt_observer is not None:
        _decrypt_observer(method_name)
    return implementation.decrypt(base64.urlsafe_b64decode(encoded.encode())).decode()
