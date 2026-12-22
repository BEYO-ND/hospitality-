"""Optimistic concurrency helpers for editable records."""


class VersionConflict(Exception):
    """The client's version no longer matches the stored row."""

    def __init__(self, message: str = "The record was changed by someone else; reload and retry") -> None:
        super().__init__(message)


def ensure_version(row, expected_version: int | None) -> None:
    """Reject a write based on a stale copy of ``row``.

    ``version`` is optional so existing clients keep working; the mapper-level
    version column still stops lost updates on flush either way.
    """
    if expected_version is not None and row.version != expected_version:
        raise VersionConflict()
