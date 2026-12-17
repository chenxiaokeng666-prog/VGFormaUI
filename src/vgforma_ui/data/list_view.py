"""VirtualList: a QListView over a lazily fetched model, painted by a delegate (no widget per row).

    view = VirtualList(provider=MyProvider())
    view.item_activated.connect(lambda item: open_design(item.id))

A ``ListProvider`` is fetched synchronously on the GUI thread, which suits in-memory or fast local sources. An
``AsyncListProvider`` is fetched on a worker thread, for slow sources such as a network or a large database.
"""
from __future__ import annotations

import queue
import threading
from dataclasses import dataclass, field
from typing import Any

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QPersistentModelIndex,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QAbstractItemView, QListView, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QWidget

from vgforma_ui.components._base import mark_scrollbars, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.data._empty import EmptySlot
from vgforma_ui.data.provider import AsyncListProvider, CancelToken, ListItem, ListProvider, PageResult
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot

ItemRole = Qt.ItemDataRole.UserRole + 1     # the ListItem
IdRole = Qt.ItemDataRole.UserRole + 2       # its stable id
SubtitleRole = Qt.ItemDataRole.UserRole + 3

_Index = QModelIndex | QPersistentModelIndex

# The current request, plus one superseded request whose provider has not noticed the cancellation yet.
_MAX_RUNNING = 2
_POLL_MS = 15


@dataclass(eq=False)
class _Request:
    offset: int
    limit: int
    token: CancelToken = field(default_factory=CancelToken)


def _run(provider: AsyncListProvider, request: _Request, results: queue.SimpleQueue) -> None:
    # Worker thread. Touches no Qt object: the model drains `results` on the GUI thread.
    try:
        page = provider.fetch_page(request.offset, request.limit, request.token)
        if not isinstance(page, PageResult):
            raise TypeError(f"fetch_page must return a PageResult, got {type(page).__name__}")
        outcome: PageResult | Exception = PageResult(list(page.items)[:request.limit], page.total)
    except Exception as error:  # reported to the app through load_failed
        outcome = error
    results.put((request, outcome))


class LazyListModel(QAbstractListModel):
    """Fetches ``page_size`` rows at a time through Qt's canFetchMore / fetchMore."""

    loading_changed = Signal(bool)
    load_failed = Signal(object)  # the exception an AsyncListProvider raised
    total_changed = Signal(object)  # int, or None while unknown

    def __init__(
        self, provider: ListProvider | AsyncListProvider | None = None, *, page_size: int = 200, parent: Any = None,
    ) -> None:
        super().__init__(parent)
        if page_size < 1:
            raise ValueError("page_size must be at least 1")
        self._page = page_size
        self._provider: ListProvider | AsyncListProvider | None = None
        self._rows: list[ListItem] = []
        self._done = True
        self._total: int | None = None
        self._request: _Request | None = None
        self._waiting = False  # a fetch is wanted, but too many superseded requests are still running
        self._loading = False
        self._error: Exception | None = None
        self._results: queue.SimpleQueue = queue.SimpleQueue()
        self._running: set[_Request] = set()
        self._poll = QTimer(self)
        self._poll.setInterval(_POLL_MS)
        self._poll.timeout.connect(self._drain)
        running = self._running  # not self: this runs while the model is being destroyed
        self.destroyed.connect(lambda: [request.token.cancel() for request in running])
        if provider is not None:
            self.set_provider(provider)

    def set_provider(self, provider: ListProvider | AsyncListProvider | None) -> None:
        if self._request is not None:
            self._request.token.cancel()
            self._request = None
        self._waiting = False
        self._error = None
        self.beginResetModel()
        self._provider = provider
        self._rows = []
        self._done = provider is None
        had_total, self._total = self._total is not None, None
        self.endResetModel()
        if had_total:
            self.total_changed.emit(None)
        self._sync_loading()

    def provider(self) -> ListProvider | AsyncListProvider | None:
        return self._provider

    def total(self) -> int | None:
        """How many rows the current provider has in all, loaded or not. None until that is known."""
        return self._total

    def _update_total(self, reported: int | None) -> None:
        total = len(self._rows) if self._done else reported if reported is not None else self._total
        if total != self._total:
            self._total = total
            self.total_changed.emit(total)

    def is_loading(self) -> bool:
        """True while rows are being fetched in the background."""
        return self._loading

    def error(self) -> Exception | None:
        """What the last background fetch raised, until ``retry`` or a new provider."""
        return self._error

    def retry(self) -> None:
        """Ask again for the page that failed. Does nothing if nothing failed."""
        if self._error is not None:
            self._error = None
            self.fetchMore()

    def _sync_loading(self) -> None:
        loading = self._request is not None or self._waiting
        if loading != self._loading:
            self._loading = loading
            self.loading_changed.emit(loading)

    def _start_request(self, provider: AsyncListProvider) -> None:
        if self._request is not None:
            return
        self._waiting = len(self._running) >= _MAX_RUNNING
        if not self._waiting:
            request = _Request(len(self._rows), self._page)
            self._request = request
            self._running.add(request)
            threading.Thread(target=_run, args=(provider, request, self._results),
                             name="vgforma-fetch", daemon=True).start()
            self._poll.start()
        self._sync_loading()

    def _drain(self) -> None:
        while not self._results.empty():
            request, outcome = self._results.get()
            self._running.discard(request)
            if request is not self._request:  # superseded: drop it, and start whatever was waiting for the slot
                if self._waiting:
                    self._waiting = False
                    self.fetchMore()
                continue
            self._request = None
            if isinstance(outcome, Exception):
                self._error = outcome
                self._sync_loading()
                self.load_failed.emit(outcome)
                continue
            batch = outcome.items
            loaded = len(self._rows) + len(batch)
            self._done = len(batch) < request.limit or (outcome.total is not None and loaded >= outcome.total)
            if batch:
                start = len(self._rows)
                self.beginInsertRows(QModelIndex(), start, loaded - 1)
                self._rows.extend(batch)
                self.endInsertRows()
            self._update_total(outcome.total)
            self._sync_loading()
        if not self._running:
            self._poll.stop()

    def item(self, row: int) -> ListItem:
        return self._rows[row]

    def loaded_count(self) -> int:
        return len(self._rows)

    # Qt model API
    def rowCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not 0 <= index.row() < len(self._rows):
            return None
        item = self._rows[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole):
            return item.title
        if role == Qt.ItemDataRole.ToolTipRole:
            return f"{item.title}\n{item.subtitle}" if item.subtitle else item.title
        if role == SubtitleRole:
            return item.subtitle
        if role == IdRole:
            return item.id
        if role == ItemRole:
            return item
        return None

    def canFetchMore(self, parent: _Index = QModelIndex()) -> bool:  # noqa: B008
        return not parent.isValid() and not self._done and self._error is None

    def fetchMore(self, parent: _Index = QModelIndex()) -> None:  # noqa: B008
        if parent.isValid() or self._done or self._error is not None or self._provider is None:
            return
        if isinstance(self._provider, AsyncListProvider):
            self._start_request(self._provider)
            return
        start = len(self._rows)
        total = self._provider.total()
        limit = self._page if total is None else min(self._page, max(total - start, 0))
        batch = list(self._provider.fetch(start, limit)) if limit else []
        if batch:
            self.beginInsertRows(QModelIndex(), start, start + len(batch) - 1)
            self._rows.extend(batch)
            self.endInsertRows()
        if len(batch) < self._page or (total is not None and len(self._rows) >= total):
            self._done = True
        self._update_total(total)


class ListItemDelegate(QStyledItemDelegate):
    """Paints title and optional subtitle with theme colours."""

    def sizeHint(self, option: QStyleOptionViewItem, index: _Index) -> QSize:
        t = control_tokens(self, "virtual_list")
        lines = 2 if index.data(SubtitleRole) else 1
        fm = QFontMetrics(option.font)
        return QSize(0, max(t.metric("row_height"), lines * fm.height() + t.metric("vertical_padding") * 2))

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: _Index) -> None:
        t = control_tokens(self, "virtual_list")
        painter.save()
        rect = option.rect  # type: ignore[attr-defined]
        state = option.state  # type: ignore[attr-defined]
        selected = bool(state & QStyle.StateFlag.State_Selected)
        inset = min(t.metric("row_inset"), max(0, (rect.width() - 1) / 2), max(0, rect.height() - 1))
        shape = QRectF(rect).adjusted(inset, inset / 2, -inset, -inset / 2)
        radius = t.metric("row_radius")
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if selected or state & QStyle.StateFlag.State_MouseOver:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(t.color("selected_background" if selected else "hover")))
            painter.drawRoundedRect(shape, radius, radius)
        pad = t.metric("horizontal_padding")
        inner = rect.adjusted(pad, 0, -pad, 0)
        title = index.data(Qt.ItemDataRole.DisplayRole) or ""
        subtitle = index.data(SubtitleRole) or ""
        fg = to_qcolor(t.color("selected_foreground" if selected else "foreground"))
        font = QFont(option.font)  # type: ignore[attr-defined]
        fm = QFontMetrics(font)
        if subtitle:
            block = fm.height() * 2
            top = QRect(inner.left(), inner.top() + (inner.height() - block) // 2, inner.width(), fm.height())
            bottom = QRect(inner.left(), top.bottom() + 1, inner.width(), fm.height())
            painter.setPen(fg)
            painter.drawText(top, Qt.AlignmentFlag.AlignVCenter, fm.elidedText(title, Qt.TextElideMode.ElideRight,
                                                                               top.width()))
            painter.setPen(to_qcolor(t.color("selected_foreground" if selected else "subtitle")))
            painter.drawText(bottom, Qt.AlignmentFlag.AlignVCenter,
                             fm.elidedText(subtitle, Qt.TextElideMode.ElideRight, bottom.width()))
        else:
            painter.setPen(fg)
            painter.drawText(inner, Qt.AlignmentFlag.AlignVCenter,
                             fm.elidedText(title, Qt.TextElideMode.ElideRight, inner.width()))
        if state & QStyle.StateFlag.State_HasFocus:
            width = t.metric("focus_width")
            inset = width / 2
            if width:
                painter.setPen(QPen(to_qcolor(t.color("focus")), width))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(shape.adjusted(inset, inset, -inset, -inset), radius, radius)
        painter.restore()


@styleable
class VirtualList(QListView):
    """A list that loads rows on demand and paints them; handles hundreds of thousands of rows."""

    item_activated = Signal(object)  # ListItem (Enter / double-click)
    loading_changed = Signal(bool)
    load_failed = Signal(object)  # the exception an AsyncListProvider raised
    total_changed = Signal(object)  # int, or None while unknown

    def __init__(
        self,
        provider: ListProvider | AsyncListProvider | None = None,
        parent: QWidget | None = None,
        *,
        page_size: int = 200,
        multi_select: bool = False,
    ) -> None:
        super().__init__(parent)
        set_props(self, vgf="list")
        mark_scrollbars(self)
        self._model = LazyListModel(provider, page_size=page_size, parent=self)
        self._model.loading_changed.connect(self.loading_changed)
        self._model.load_failed.connect(self.load_failed)
        self._model.total_changed.connect(self.total_changed)
        self.setModel(self._model)
        self._empty = EmptySlot(self, self._model)
        self.setItemDelegate(ListItemDelegate(self))
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection if multi_select
                              else QAbstractItemView.SelectionMode.SingleSelection)
        self.activated.connect(self._activate_item)
        self._apply_theme(themed(self))

    def list_model(self) -> LazyListModel:
        return self._model

    def set_provider(self, provider: ListProvider | AsyncListProvider | None) -> None:
        self._model.set_provider(provider)

    def total(self) -> int | None:
        """How many results there are in all, loaded or not. None until the provider has said."""
        return self._model.total()

    def empty_widget(self) -> QWidget | None:
        return self._empty.widget()

    def set_empty_widget(self, widget: QWidget | None) -> None:
        """Show ``widget``, such as an ``EmptyState``, when loading has finished with no results."""
        self._empty.set_widget(widget)

    def is_loading(self) -> bool:
        return self._model.is_loading()

    def error(self) -> Exception | None:
        return self._model.error()

    def retry(self) -> None:
        self._model.retry()

    @staticmethod
    def _item_at(index: QModelIndex) -> ListItem | None:
        # A proxy's row number need not match the source. Read its forwarded role.
        item = index.data(ItemRole)
        return item if isinstance(item, ListItem) else None

    def _activate_item(self, index: QModelIndex) -> None:
        if (item := self._item_at(index)) is not None:
            self.item_activated.emit(item)

    def current_item(self) -> ListItem | None:
        return self._item_at(self.currentIndex())

    def selected_items(self) -> list[ListItem]:
        indexes = sorted(self.selectedIndexes(), key=lambda i: i.row())
        return [item for index in indexes if (item := self._item_at(index)) is not None]

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        # Row height comes from tokens; with uniform sizes Qt caches it, so re-layout on theme change.
        self.scheduleDelayedItemsLayout()
        self.viewport().update()
