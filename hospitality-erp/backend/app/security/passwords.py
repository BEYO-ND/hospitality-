"""Pluggable password hashing.

The stored value starts with the hasher name (`scrypt$...`), so verification always
dispatches on the scheme that produced it and a new hasher never breaks old hashes.
`HOSPITALITY_PASSWORD_HASH_METHOD` selects the hasher for new hashes.
"""
import asyncio
import hashlib
import hmac
import secrets
from typing import Protocol

from app.settings import get_settings


class UnknownHasher(Exception):
    """Raised when no hasher is registered for a scheme."""


class PasswordHasher(Protocol):
    name: str

    def hash(self, password: str) -> str: ...

    def verify(self, password: str, stored: str) -> bool: ...


_HASHERS: dict[str, PasswordHasher] = {}


def register_hasher(hasher: PasswordHasher) -> None:
    if not getattr(hasher, "name", ""):
        raise ValueError("Password hasher needs a non-empty name")
    _HASHERS[hasher.name] = hasher


def unregister_hasher(name: str) -> None:
    _HASHERS.pop(name, None)


def get_hasher(name: str) -> PasswordHasher:
    try:
        return _HASHERS[name]
    except KeyError:
        raise UnknownHasher(f"No password hasher registered as {name!r}") from None


def registered_hashers() -> list[str]:
    return sorted(_HASHERS)


class ScryptHasher:
    name = "scrypt"
    _N = 2**14
    _R = 8
    _P = 1

    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.scrypt(
            password.encode(), salt=salt, n=self._N, r=self._R, p=self._P, dklen=32
        )
        return f"scrypt${self._N}${self._R}${self._P}${salt.hex()}${digest.hex()}"

    def verify(self, password: str, stored: str) -> bool:
        try:
            scheme, n, r, p, salt_hex, digest_hex = stored.split("$")
            if scheme != self.name:
                return False
            expected = bytes.fromhex(digest_hex)
            actual = hashlib.scrypt(
                password.encode(), salt=bytes.fromhex(salt_hex), n=int(n), r=int(r), p=int(p), dklen=len(expected)
            )
            return hmac.compare_digest(actual, expected)
        except (ValueError, TypeError):
            return False


register_hasher(ScryptHasher())


def hash_password(password: str, *, method: str | None = None) -> str:
    name = method or get_settings().password_hash_method
    return get_hasher(name).hash(password)


def verify_password(password: str, stored: str) -> bool:
    scheme = stored.split("$", 1)[0] if "$" in stored else ""
    try:
        hasher = get_hasher(scheme)
    except UnknownHasher:
        return False
    return hasher.verify(password, stored)


async def hash_password_async(password: str, *, method: str | None = None) -> str:
    """Hash off the event loop: scrypt is CPU-bound and would block every request."""
    return await asyncio.to_thread(hash_password, password, method=method)


async def verify_password_async(password: str, stored: str) -> bool:
    """Verify off the event loop (see hash_password_async)."""
    return await asyncio.to_thread(verify_password, password, stored)
