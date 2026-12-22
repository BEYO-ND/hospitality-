"""Shared list pagination (limit/offset with a validated bound)."""
from dataclasses import dataclass

from fastapi import Query


@dataclass(frozen=True)
class Page:
    limit: int
    offset: int


def pagination(default_limit: int = 100, max_limit: int = 500):
    """FastAPI dependency: `?limit=&offset=` with sane bounds."""

    def dependency(
        limit: int = Query(default_limit, ge=1, le=max_limit),
        offset: int = Query(0, ge=0),
    ) -> Page:
        return Page(limit=limit, offset=offset)

    return dependency
