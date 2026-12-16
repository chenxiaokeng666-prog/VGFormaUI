"""Data providers feed lazy models one page at a time. The app owns the data source; the library never queries it."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class ListItem:
    """One row. ``id`` must be stable and unique: selection and lookups use it, not the row number."""

    id: object
    title: str
    subtitle: str = ""


@runtime_checkable
class ListProvider(Protocol):
    def total(self) -> int | None:
        """Number of items, or None when unknown (the list keeps fetching until a short page arrives)."""

    def fetch(self, offset: int, limit: int) -> Sequence[ListItem]:
        """Items ``offset`` .. ``offset + limit``. Return fewer than ``limit`` only at the end."""


class SequenceProvider:
    """Provider over an in-memory sequence."""

    def __init__(self, items: Sequence[ListItem]) -> None:
        self._items = items

    def total(self) -> int | None:
        return len(self._items)

    def fetch(self, offset: int, limit: int) -> Sequence[ListItem]:
        return self._items[offset:offset + limit]
