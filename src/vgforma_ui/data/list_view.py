"""VirtualList: a QListView over a lazily fetched model, painted by a delegate (no widget per row).

    view = VirtualList(provider=MyProvider())
    view.item_activated.connect(lambda item: open_design(item.id))

A ``ListProvider`` is fetched synchronously on the GUI thread, which suits in-memory or fast local sources. An
``AsyncListProvider`` is fetched on a worker thread, for slow sources such as a network or a large database.
"""
from __future__ import annotations

import math
import queue
import sys
import threading
from collections.abc import Hashable
from dataclasses import dataclass, field
from typing import Any

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QPersistentModelIndex,
    QPoint,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QFont, QFontMetrics, QHideEvent, QKeyEvent, QPainter, QPainterPath, QPaintEvent, QPen, QPixmap
from PySide6.QtWidgets import QAbstractItemView, QListView, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QWidget

from vgforma_ui.components._base import check_choice, mark_scrollbars, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.data._empty import EmptySlot
from vgforma_ui.data._thumbnails import Decoder, Thumbnails, decode_image
from vgforma_ui.data.provider import (
    AsyncListProvider,
    CancelToken,
    DetailedListItem,
    ItemBadge,
    ListItem,
    ListProvider,
    PageResult,
)
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ControlTokens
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
    rows_evicted = Signal(int)

    def __init__(
        self, provider: ListProvider | AsyncListProvider | None = None, *, page_size: int = 200,
        max_cached_rows: int | None = None, parent: Any = None,
    ) -> None:
        super().__init__(parent)
        if page_size < 1:
            raise ValueError("page_size must be at least 1")
        if max_cached_rows is not None and max_cached_rows < 1:
            raise ValueError("max_cached_rows must be at least 1")
        self._page = page_size
        self._max_cached_rows = max_cached_rows
        self._evicted_count = 0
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
        self._evicted_count = 0
        self._done = provider is None
        had_total, self._total = self._total is not None, None
        self.endResetModel()
        if had_total:
            self.total_changed.emit(None)
        self._sync_loading()

    def provider(self) -> ListProvider | AsyncListProvider | None:
        return self._provider

    def evicted_count(self) -> int:
        """Number of leading rows evicted under ``max_cached_rows``."""
        return self._evicted_count

    def max_cached_rows(self) -> int | None:
        return self._max_cached_rows

    def set_max_cached_rows(self, limit: int | None) -> None:
        if limit is not None and limit < 1:
            raise ValueError("max_cached_rows must be at least 1")
        self._max_cached_rows = limit
        self._evict_excess()

    def _evict_excess(self) -> None:
        if self._max_cached_rows is None or len(self._rows) <= self._max_cached_rows:
            return
        excess = len(self._rows) - self._max_cached_rows
        self.beginRemoveRows(QModelIndex(), 0, excess - 1)
        del self._rows[:excess]
        self._evicted_count += excess
        self.endRemoveRows()
        self.rows_evicted.emit(excess)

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
            request = _Request(self._evicted_count + len(self._rows), self._page)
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
            total_seen = self._evicted_count + len(self._rows) + len(batch)
            self._done = len(batch) < request.limit or (outcome.total is not None and total_seen >= outcome.total)
            if batch:
                start = len(self._rows)
                self.beginInsertRows(QModelIndex(), start, start + len(batch) - 1)
                self._rows.extend(batch)
                self.endInsertRows()
                self._evict_excess()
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
        if role in (Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.AccessibleDescriptionRole):
            parts = [item.subtitle]
            if isinstance(item, DetailedListItem):
                parts.extend((item.detail, *(badge.text for badge in item.badges)))
            if role == Qt.ItemDataRole.AccessibleDescriptionRole:
                return ", ".join(part for part in parts if part)
            return "\n".join(part for part in (item.title, *parts) if part)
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
        offset = self._evicted_count + len(self._rows)
        total = self._provider.total()
        limit = self._page if total is None else min(self._page, max(total - offset, 0))
        batch = list(self._provider.fetch(offset, limit)) if limit else []
        if batch:
            start = len(self._rows)
            self.beginInsertRows(QModelIndex(), start, start + len(batch) - 1)
            self._rows.extend(batch)
            self.endInsertRows()
            self._evict_excess()
        if len(batch) < self._page or (total is not None and self._evicted_count + len(self._rows) >= total):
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
        self._paint_content(painter, option, index, inner, t, selected)
        if state & QStyle.StateFlag.State_HasFocus:
            width = t.metric("focus_width")
            inset = width / 2
            if width:
                painter.setPen(QPen(to_qcolor(t.color("focus")), width))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(shape.adjusted(inset, inset, -inset, -inset), radius, radius)
        painter.restore()

    def _paint_content(
        self, painter: QPainter, option: QStyleOptionViewItem, index: _Index, inner: QRect, t: ControlTokens,
        selected: bool,
    ) -> None:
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


class _DetailedListDelegate(ListItemDelegate):
    def __init__(self, view: VirtualList) -> None:
        super().__init__(view)
        self._view = view

    @staticmethod
    def _caption(font: QFont, tokens: ControlTokens) -> QFont:
        caption = QFont(font)
        caption.setPixelSize(tokens.metric("caption_size"))
        return caption

    @staticmethod
    def _title(font: QFont, tokens: ControlTokens) -> QFont:
        title = QFont(font)
        title.setWeight(QFont.Weight(tokens.metric("title_weight")))
        return title

    def sizeHint(self, option: QStyleOptionViewItem, index: _Index) -> QSize:
        t = control_tokens(self, "virtual_list")
        caption = QFontMetrics(self._caption(option.font, t))
        title = QFontMetrics(self._title(option.font, t))
        block = title.height() + 2 * caption.height()
        height = max(t.metric("media_size"), block) + 2 * t.metric("vertical_padding")
        return QSize(0, max(t.metric("row_height"), height))

    def _paint_content(
        self, painter: QPainter, option: QStyleOptionViewItem, index: _Index, inner: QRect, t: ControlTokens,
        selected: bool,
    ) -> None:
        item = index.data(ItemRole)
        font = self._title(option.font, t)
        title_metrics = QFontMetrics(font)
        caption = self._caption(option.font, t)
        caption_metrics = QFontMetrics(caption)
        direction = option.direction
        rtl = direction == Qt.LayoutDirection.RightToLeft
        alignment = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignAbsolute | (
            Qt.AlignmentFlag.AlignRight if rtl else Qt.AlignmentFlag.AlignLeft
        )
        gap = t.metric("detail_gap")
        area = QRect(inner)
        detail = ""
        if isinstance(item, DetailedListItem):
            if item.icon or item.thumbnail is not None:
                side = min(t.metric("media_size"), area.width() // 3)
                if side > 0:
                    media = QRect(area.left(), area.center().y() - side // 2, side, side)
                    self._paint_media(painter, QStyle.visualRect(direction, inner, media), item, t)
                    area.adjust(side + gap, 0, 0, 0)
            painter.setFont(caption)
            badge_width = self._paint_badges(painter, option, inner, area, item.badges, caption_metrics, t)
            if badge_width:
                area.adjust(0, 0, -badge_width - gap, 0)
            detail = item.detail

        title = index.data(Qt.ItemDataRole.DisplayRole) or ""
        extra = [line for line in (index.data(SubtitleRole), detail) if line]
        if area.width() <= 0:
            return
        area = QStyle.visualRect(direction, inner, area)
        y = area.y() + (area.height() - title_metrics.height() - len(extra) * caption_metrics.height()) // 2
        painter.setFont(font)
        painter.setPen(to_qcolor(t.color("selected_foreground" if selected else "foreground")))
        box = QRect(area.x(), y, area.width(), title_metrics.height())
        painter.drawText(box, alignment, title_metrics.elidedText(title, Qt.TextElideMode.ElideRight, box.width()))
        y += title_metrics.height()
        painter.setFont(caption)
        painter.setPen(to_qcolor(t.color("selected_foreground" if selected else "subtitle")))
        for line in extra:
            box = QRect(area.x(), y, area.width(), caption_metrics.height())
            painter.drawText(box, alignment, caption_metrics.elidedText(line, Qt.TextElideMode.ElideRight, box.width()))
            y += box.height()

    def _paint_media(self, painter: QPainter, rect: QRect, item: DetailedListItem, t: ControlTokens) -> None:
        radius = t.metric("media_radius")
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(rect), radius, radius)
        painter.fillPath(clip, to_qcolor(t.color("media_background")))
        pixmap = self._view._thumbnail(item.thumbnail)
        if pixmap is None:
            side = min(t.metric("icon_size"), rect.width())
            icon_rect = QRect(QPoint(), QSize(side, side))
            icon_rect.moveCenter(rect.center())
            try:
                icon = themed_icon(item.icon or "image", role="virtual_list.media_icon")
            except ValueError:
                icon = themed_icon("image", role="virtual_list.media_icon")
            icon.paint(painter, icon_rect)
            return

        target = QRect(QPoint(), pixmap.size().scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatio))
        target.moveCenter(rect.center())
        painter.save()
        painter.setClipPath(clip)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(target, pixmap)
        painter.restore()

    def _paint_badges(
        self, painter: QPainter, option: QStyleOptionViewItem, bounds: QRect, area: QRect,
        badges: tuple[ItemBadge, ...], metrics: QFontMetrics, t: ControlTokens,
    ) -> int:
        gap, pad = t.metric("detail_gap"), t.metric("badge_padding")
        remaining = max(0, area.width() // 2 - gap)
        height = metrics.height() + gap
        offset = 0
        badge_tokens = control_tokens(self._view, "badge")
        for badge in badges:
            natural_width = metrics.horizontalAdvance(badge.text) + 2 * pad
            width = min(natural_width, remaining - offset)
            if width < min(natural_width, 2 * pad + metrics.horizontalAdvance("…")):
                break
            pill = QRect(area.right() + 1 - offset - width, area.center().y() - height // 2, width, height)
            pill = QStyle.visualRect(option.direction, bounds, pill)
            ink = to_qcolor(badge_tokens.color(badge.tone))
            painter.setPen(QPen(ink, t.metric("border_width")))
            painter.setBrush(to_qcolor(t.color("background")))
            painter.drawRoundedRect(pill, height / 2, height / 2)
            text = metrics.elidedText(badge.text, Qt.TextElideMode.ElideRight, width - 2 * pad)
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, text)
            offset += width + gap
        return max(0, offset - gap)


@styleable
class VirtualList(QListView):
    """A paged list with a compact default and a detailed item template.

    Use ``item_template="detailed"`` with DetailedListItem records for thumbnails, icons and status labels.
    A custom thumbnail decoder runs on a worker thread, receives a source and maximum side, and returns a QImage.
    """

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
        item_template: str = "default",
        thumbnail_cache_mb: int = 32,
        thumbnail_decoder: Decoder = decode_image,
    ) -> None:
        check_choice("item_template", item_template, ("default", "detailed"))
        if thumbnail_cache_mb < 1:
            raise ValueError("thumbnail_cache_mb must be at least 1")
        super().__init__(parent)
        self._thumbnail_request: QTimer | None = None
        self._thumbnails: Thumbnails | None = None
        if item_template == "detailed":
            self._thumbnail_request = QTimer(self)
            self._thumbnail_request.setSingleShot(True)
            self._thumbnail_request.timeout.connect(self._request_thumbnails)
            self._thumbnails = Thumbnails(thumbnail_decoder, thumbnail_cache_mb * 1024 * 1024, self)
            self._thumbnails.changed.connect(self.viewport().update)
        set_props(self, vgf="list")
        mark_scrollbars(self)
        self._model = LazyListModel(provider, page_size=page_size, parent=self)
        self._model.loading_changed.connect(self.loading_changed)
        self._model.load_failed.connect(self.load_failed)
        self._model.total_changed.connect(self.total_changed)
        self.setModel(self._model)
        self._empty = EmptySlot(self, self._model)
        self.setItemDelegate(_DetailedListDelegate(self) if self._thumbnails is not None else ListItemDelegate(self))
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

    def evicted_count(self) -> int:
        """Number of leading rows evicted under ``max_cached_rows``."""
        return self._evicted_count

    def max_cached_rows(self) -> int | None:
        return self._max_cached_rows

    def set_max_cached_rows(self, limit: int | None) -> None:
        if limit is not None and limit < 1:
            raise ValueError("max_cached_rows must be at least 1")
        self._max_cached_rows = limit
        self._evict_excess()

    def _evict_excess(self) -> None:
        if self._max_cached_rows is None or len(self._rows) <= self._max_cached_rows:
            return
        excess = len(self._rows) - self._max_cached_rows
        self.beginRemoveRows(QModelIndex(), 0, excess - 1)
        del self._rows[:excess]
        self._evicted_count += excess
        self.endRemoveRows()
        self.rows_evicted.emit(excess)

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

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if sys.platform == "darwin" and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not event.isAutoRepeat() and self.currentIndex().isValid():
                self.activated.emit(self.currentIndex())
                event.accept()
                return
        super().keyPressEvent(event)

    def current_item(self) -> ListItem | None:
        return self._item_at(self.currentIndex())

    def selected_items(self) -> list[ListItem]:
        indexes = sorted(self.selectedIndexes(), key=lambda i: i.row())
        return [item for index in indexes if (item := self._item_at(index)) is not None]

    def _thumbnail_side(self) -> int:
        side = control_tokens(self, "virtual_list").metric("media_size")
        return max(1, math.ceil(side * self.devicePixelRatioF()))

    def _thumbnail(self, source: Hashable | None) -> QPixmap | None:
        if self._thumbnails is not None and source is not None:
            return self._thumbnails.get(source, self._thumbnail_side())
        return None

    def _request_thumbnails(self) -> None:
        thumbs = self._thumbnails
        if thumbs is None:
            return
        side = self._thumbnail_side()
        model = self.model()
        if not self.isVisible() or not isinstance(self.itemDelegate(), _DetailedListDelegate) or model is None:
            thumbs.want((), side)
            return

        viewport = self.viewport().rect()
        stride = max(1, self.sizeHintForRow(0) + 2 * self.spacing())
        x = viewport.center().x()
        first = next((index for y in range(min(stride, viewport.height()))
                      if (index := self.indexAt(QPoint(x, y))).isValid()), QModelIndex())
        sources: dict[Hashable, None] = {}
        limit = thumbs.limit // (side * side * 4)
        if first.isValid() and limit > 0:
            parent = first.parent()
            end = min(model.rowCount(parent), first.row() + math.ceil(viewport.height() / stride) + 1)
            for row in range(first.row(), end):
                index = model.index(row, first.column(), parent)
                if self.visualRect(index).intersects(viewport):
                    item = self._item_at(index)
                    if isinstance(item, DetailedListItem) and item.thumbnail is not None:
                        sources[item.thumbnail] = None
                        if len(sources) == limit:
                            break
        thumbs.want(list(sources), side)

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if self._thumbnail_request is not None and not self._thumbnail_request.isActive():
            self._thumbnail_request.start(0)

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        if self._thumbnail_request is not None:
            self._thumbnail_request.stop()
            self._request_thumbnails()

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        # Row height comes from tokens; with uniform sizes Qt caches it, so re-layout on theme change.
        self.scheduleDelayedItemsLayout()
        self.viewport().update()
