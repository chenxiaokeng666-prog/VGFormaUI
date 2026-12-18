"""Data providers feed lazy models one page at a time. The app owns the data source; the library never queries it."""
from __future__ import annotations

import threading
from collections.abc import Hashable, Sequence
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class ListItem:
    """One row. ``id`` must be stable and unique: selection and lookups use it, not the row number."""

    id: object
    title: str
    subtitle: str = ""


@dataclass(frozen=True)
class ItemBadge:
    """A short, passive status label for a data item."""

    text: str
    tone: str = "neutral"

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise ValueError("text must not be empty")
        tones = ("neutral", "accent", "info", "success", "warning", "danger")
        if self.tone not in tones:
            raise ValueError(f"tone must be one of {', '.join(tones)}; got {self.tone!r}")


@dataclass(frozen=True)
class DetailedListItem(ListItem):
    """Plain data for a detailed row. A named icon can stand in for a missing thumbnail."""

    detail: str = field(default="", kw_only=True)
    icon: str = field(default="", kw_only=True)
    thumbnail: Hashable | None = field(default=None, kw_only=True)
    badges: tuple[ItemBadge, ...] = field(default=(), kw_only=True)

    def __post_init__(self) -> None:
        if self.thumbnail is not None:
            hash(self.thumbnail)
        object.__setattr__(self, "badges", tuple(self.badges))


@runtime_checkable
class ListProvider(Protocol):
    def total(self) -> int | None:
        """Number of items, or None when unknown (the list keeps fetching until a short page arrives)."""

    def fetch(self, offset: int, limit: int) -> Sequence[ListItem]:
        """Items ``offset`` .. ``offset + limit``. Return fewer than ``limit`` only at the end."""


@dataclass(frozen=True)
class PageResult:
    """One batch from an ``AsyncListProvider``. ``total`` is the full row count, if the source knows it."""

    items: Sequence[ListItem]
    total: int | None = None


class CancelToken:
    """Tells a background fetch that nobody wants its result any more. Safe to read from any thread."""

    def __init__(self) -> None:
        self._event = threading.Event()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def cancel(self) -> None:
        self._event.set()

    def wait(self, seconds: float) -> bool:
        """Sleep up to ``seconds``, returning early if cancelled. True means cancelled."""
        return self._event.wait(seconds)


@runtime_checkable
class AsyncListProvider(Protocol):
    def fetch_page(self, offset: int, limit: int, cancel: CancelToken) -> PageResult:
        """Items ``offset`` .. ``offset + limit``, called on a worker thread. Don't touch widgets here.

        A short page means the end. Check ``cancel.cancelled`` in slow loops. After the query changes, one older
        call may still be finishing, so two calls can overlap.
        """


class SequenceProvider:
    """Provider over an in-memory sequence."""

    def __init__(self, items: Sequence[ListItem]) -> None:
        self._items = items

    def total(self) -> int | None:
        return len(self._items)

    def fetch(self, offset: int, limit: int) -> Sequence[ListItem]:
        return self._items[offset:offset + limit]
