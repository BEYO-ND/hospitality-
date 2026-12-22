"""Outbound URL validation (SSRF guard)."""
import ipaddress
from urllib.parse import urlsplit


class UnsafeUrl(ValueError):
    """The URL could reach an internal service or uses a non-http scheme."""


_BLOCKED_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal"}


def validate_outbound_url(url: str, *, allow_http: bool = False) -> str:
    """Validate a tenant-supplied outbound URL (webhooks, integrations).

    Hostnames are not resolved here - that would put DNS in every write. The
    sender must re-check the resolved address at delivery time to stop DNS
    rebinding; this catches literal internal addresses and obvious names.
    """
    value = url.strip()
    parts = urlsplit(value)
    allowed = {"http", "https"} if allow_http else {"https"}
    if parts.scheme not in allowed:
        raise UnsafeUrl("must be an https URL" if not allow_http else "must be an http(s) URL")
    host = (parts.hostname or "").lower()
    if not host:
        raise UnsafeUrl("must include a host")
    if host in _BLOCKED_HOSTS or host.endswith(".local") or host.endswith(".internal"):
        raise UnsafeUrl("host must be public")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return value
    if not address.is_global:
        raise UnsafeUrl("host must be public")
    return value
