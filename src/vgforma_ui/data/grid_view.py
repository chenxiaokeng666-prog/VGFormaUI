"""VirtualGrid: painted image tiles over the same lazy model as VirtualList, with thumbnails decoded in the background.

    grid = VirtualGrid(DesignSource(), tile_width=200)
    grid.item_activated.connect(lambda item: open_design(item.id))
"""
from __future__ import annotations

import math
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import (
    QEvent,
    QMimeData,
    QModelIndex,
    QPersistentModelIndex,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QContextMenuEvent,
    QDrag,
    QFont,
    QFontMetrics,
    QHideEvent,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListView,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QToolTip,
    QWidget,
)

from vgforma_ui.components._base import check_choice, mark_scrollbars, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.data._empty import EmptySlot
from vgforma_ui.data._thumbnails import Decoder, Thumbnails, decode_image
from vgforma_ui.data.list_view import ItemRole, LazyListModel
from vgforma_ui.data.provider import AsyncListProvider, ItemBadge, ListItem, ListProvider
from vgforma_ui.theme.colors import contrast_ratio, is_hex_color, to_qcolor
from vgforma_ui.theme.controls import ControlTokens
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_Index = QModelIndex | QPersistentModelIndex

_CORNERS = ("start", "end")
# Thumbnails are requested in steps of this many pixels, so resizing the window a little does not decode again.
_SIDE_STEP = 64


@dataclass(frozen=True)
class TileBadge(ItemBadge):
    """A short label painted in a top corner of a tile's picture.

    ``color`` is for meanings of your own that the tones do not cover: an opaque ``#RRGGBB`` fill, with black or white
    text chosen for contrast. High-contrast themes ignore it and draw the badge in its ``tone``.
    """

    corner: str = "end"
    color: str = ""

    def __post_init__(self) -> None:
        super().__post_init__()
        check_choice("corner", self.corner, _CORNERS)
        if self.color and not (is_hex_color(self.color) and len(self.color) == 7):
            raise ValueError(f"color must be an opaque #RRGGBB colour; got {self.color!r}")


def _badge_colors(badge: TileBadge, theme: ThemeSnapshot, owner: object = None) -> tuple[str, str, str]:
    """(fill, text, border) for a badge."""
    if badge.color and not (theme.high_contrast or theme.theme_id == "high-contrast"):
        text = max(("#FFFFFF", "#000000"), key=lambda ink: contrast_ratio(ink, badge.color))
        return badge.color, text, badge.color
    tone = (control_tokens(owner, "badge") if owner is not None else theme.control("badge")).color(badge.tone)
    surface = (control_tokens(owner, "virtual_grid") if owner is not None else theme.control("virtual_grid"))
    return surface.color("background"), tone, tone


@dataclass(frozen=True)
class GridItem(ListItem):
    """One tile. ``source`` is handed to the grid's decoder; ``file`` is a path the tile can be dragged out as."""

    source: object = None
    badges: tuple[TileBadge, ...] = ()
    file: str = ""
    tooltip: str = ""


class _GridModel(LazyListModel):
    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if role in (Qt.ItemDataRole.AccessibleDescriptionRole, Qt.ItemDataRole.ToolTipRole):
            item = super().data(index, ItemRole)
            if item is not None:
                if role == Qt.ItemDataRole.AccessibleDescriptionRole:
                    parts = [item.subtitle, *(badge.text for badge in getattr(item, "badges", ()))]
                    return ", ".join(part for part in parts if part)
                if isinstance(item, GridItem) and item.tooltip:
                    return item.tooltip
        return super().data(index, role)

    def flags(self, index: _Index) -> Qt.ItemFlag:
        flags = super().flags(index)
        if index.isValid() and getattr(self.item(index.row()), "file", ""):
            flags |= Qt.ItemFlag.ItemIsDragEnabled
        return flags


def _well_rect(t: ControlTokens, rect: QRect, aspect: float) -> QRect:
    half, pad = t.metric("gap") // 2, t.metric("tile_padding")
    width = max(1, rect.width() - 2 * (half + pad))
    return QRect(rect.left() + half + pad, rect.top() + half + pad, width, max(1, round(width * aspect)))


class _TileDelegate(QStyledItemDelegate):
    def __init__(self, grid: VirtualGrid) -> None:
        super().__init__(grid)
        self._grid = grid

    def sizeHint(self, option: QStyleOptionViewItem, index: _Index) -> QSize:
        return self._grid.gridSize()

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: _Index) -> None:
        grid = self._grid
        t = control_tokens(grid, "virtual_grid")
        item = grid._item_at(index)
        if item is None:
            return
        state = option.state  # type: ignore[attr-defined]
        rect: QRect = option.rect  # type: ignore[attr-defined]
        selected = bool(state & QStyle.StateFlag.State_Selected)
        hovered = bool(state & QStyle.StateFlag.State_MouseOver)
        rtl = grid.layoutDirection() == Qt.LayoutDirection.RightToLeft
        half = t.metric("gap") // 2
        tile = QRectF(rect.adjusted(half, half, -half, -half))
        radius = t.metric("tile_radius")

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if selected or hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(t.color("selected_background" if selected else "hover")))
            painter.drawRoundedRect(tile, radius, radius)
        ring = 0
        if state & QStyle.StateFlag.State_HasFocus:
            ring, edge = t.metric("focus_width"), t.color("focus")
        elif selected:
            ring, edge = t.metric("border_width"), t.color("selected_border")
        if ring:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(to_qcolor(edge), ring))
            painter.drawRoundedRect(tile.adjusted(ring / 2, ring / 2, -ring / 2, -ring / 2), radius, radius)

        well = _well_rect(t, rect, grid._aspect)
        self._paint_picture(painter, t, well, item)
        self._paint_badges(painter, t, well, getattr(item, "badges", ()), rtl)
        if selected:
            self._paint_check(painter, t, well, rtl)
        if hovered:
            for key, button in grid._action_rects(rect, item):
                self._paint_action(painter, t, button, grid._actions[key][1])

        ink = "selected_foreground" if selected else "foreground"
        font = QFont(option.font)  # type: ignore[attr-defined]
        font.setPixelSize(t.metric("font_size"))
        font.setWeight(QFont.Weight.Medium)
        metrics = QFontMetrics(font)
        line = QRect(well.left(), well.bottom() + 1 + t.metric("text_gap"), well.width(), metrics.height())
        align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeading
        painter.setFont(font)
        painter.setPen(to_qcolor(t.color(ink)))
        painter.drawText(line, align, metrics.elidedText(item.title, Qt.TextElideMode.ElideMiddle, line.width()))
        if item.subtitle:
            font.setPixelSize(t.metric("caption_font_size"))
            font.setWeight(QFont.Weight.Normal)
            small = QFontMetrics(font)
            line = QRect(line.left(), line.bottom() + 1, line.width(), small.height())
            painter.setFont(font)
            painter.setPen(to_qcolor(t.color(ink if selected else "subtitle")))
            painter.drawText(line, align, small.elidedText(item.subtitle, Qt.TextElideMode.ElideRight, line.width()))
        painter.restore()

    def _paint_picture(self, painter: QPainter, t: ControlTokens, well: QRect, item: ListItem) -> None:
        grid = self._grid
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(well), t.metric("image_radius"), t.metric("image_radius"))
        painter.fillPath(shape, to_qcolor(t.color("well")))
        source = getattr(item, "source", None)
        pixmap = grid._thumbs.get(source, grid._side()) if source is not None else None
        if pixmap is None:
            unavailable = source is None or grid._thumbs.failed(source)
            font = QFont(grid.font())
            font.setPixelSize(t.metric("caption_font_size"))
            painter.setFont(font)
            painter.setPen(to_qcolor(t.color("placeholder")))
            painter.drawText(well, Qt.AlignmentFlag.AlignCenter,
                             grid.tr("No preview") if unavailable else grid.tr("Loading…"))
            return
        size = QSize(pixmap.size()).scaled(well.size(), Qt.AspectRatioMode.KeepAspectRatio)
        target = QRect(QPoint(), size)
        target.moveCenter(well.center())
        painter.save()
        painter.setClipPath(shape)
        painter.drawPixmap(target, pixmap)
        painter.restore()

    def _paint_badges(
        self, painter: QPainter, t: ControlTokens, well: QRect, badges: tuple[TileBadge, ...], rtl: bool,
    ) -> None:
        if not badges:
            return
        theme = current_theme()
        font = QFont(self._grid.font())
        font.setPixelSize(t.metric("caption_font_size"))
        font.setWeight(QFont.Weight.DemiBold)
        metrics = QFontMetrics(font)
        inset, pad = t.metric("overlay_inset"), t.metric("tile_padding")
        height = metrics.height() + inset
        next_top = dict.fromkeys(_CORNERS, well.top() + inset)
        painter.setFont(font)
        for badge in badges:
            top = next_top[badge.corner]
            if top + height > well.bottom():
                continue
            next_top[badge.corner] = top + height + inset // 2
            room = max(1, well.width() - 2 * inset)
            width = min(room, metrics.horizontalAdvance(badge.text) + 2 * pad)
            on_left = (badge.corner == "start") != rtl
            left = well.left() + inset if on_left else well.right() + 1 - inset - width
            pill = QRectF(left, top, width, height)
            fill, ink, edge = _badge_colors(badge, theme, self._grid)
            painter.setPen(QPen(to_qcolor(edge), t.metric("border_width")))
            painter.setBrush(to_qcolor(fill))
            painter.drawRoundedRect(pill, height / 2, height / 2)
            painter.setPen(to_qcolor(ink))
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter,
                             metrics.elidedText(badge.text, Qt.TextElideMode.ElideRight, int(width - pad)))

    def _paint_check(self, painter: QPainter, t: ControlTokens, well: QRect, rtl: bool) -> None:
        size, inset = t.metric("check_size"), t.metric("overlay_inset")
        left = well.right() + 1 - inset - size if rtl else well.left() + inset
        box = QRectF(left, well.bottom() + 1 - inset - size, size, size)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(t.color("check")))
        painter.drawEllipse(box)
        pen = QPen(to_qcolor(t.color("check_mark")), max(1.5, size / 10))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        x, y = box.left(), box.top()
        painter.drawPolyline([QPointF(x + size * 0.28, y + size * 0.52), QPointF(x + size * 0.44, y + size * 0.68),
                              QPointF(x + size * 0.73, y + size * 0.36)])

    def _paint_action(self, painter: QPainter, t: ControlTokens, button: QRect, icon: str) -> None:
        radius = t.metric("image_radius")
        painter.setPen(QPen(to_qcolor(t.color("action_border")), t.metric("border_width")))
        painter.setBrush(to_qcolor(t.color("action_background")))
        painter.drawRoundedRect(QRectF(button), radius, radius)
        inset = button.width() // 4
        glyph = themed_icon(icon, role=t.color("action_foreground"))
        glyph.paint(painter, button.adjusted(inset, inset, -inset, -inset))


@styleable
class VirtualGrid(QListView):
    """A grid of image tiles that loads rows on demand and decodes only the pictures near the screen.

    Takes the same providers as ``VirtualList``. ``decoder(source, side, cancel)`` runs on a worker thread and returns
    a ``QImage`` or None; the default reads image files.
    """

    item_activated = Signal(object)              # ListItem (Enter / double-click)
    preview_requested = Signal(object)           # ListItem (Space)
    context_requested = Signal(object, QPoint)   # ListItem, global position (right-click / Menu key)
    action_triggered = Signal(str, object)       # hover action key, ListItem
    loading_changed = Signal(bool)
    load_failed = Signal(object)                 # the exception an AsyncListProvider raised
    total_changed = Signal(object)               # int, or None while unknown

    def __init__(
        self,
        provider: ListProvider | AsyncListProvider | None = None,
        parent: QWidget | None = None,
        *,
        tile_width: int = 200,
        aspect: float = 1.0,
        cache_mb: int = 128,
        decoder: Decoder = decode_image,
        page_size: int = 500,
        multi_select: bool = False,
    ) -> None:
        if tile_width < 1:
            raise ValueError("tile_width must be at least 1")
        if not aspect > 0:
            raise ValueError("aspect must be greater than 0")
        if cache_mb < 1:
            raise ValueError("cache_mb must be at least 1")
        super().__init__(parent)
        self._tile_width = tile_width
        self._aspect = aspect
        self._actions: dict[str, tuple[str, str]] = {}  # key -> (label, icon name)
        self._action_filter: Callable[[str, ListItem], bool] | None = None
        self._drag_filter: Callable[[ListItem], bool] | None = None
        self._pressed: tuple[str, QPersistentModelIndex] | None = None
        set_props(self, vgf="grid")
        mark_scrollbars(self)

        self._thumbs = Thumbnails(decoder, cache_mb * 1024 * 1024, self)
        self._sync = QTimer(self)
        self._sync.setSingleShot(True)
        self._sync.timeout.connect(self._request_thumbnails)
        self._thumbs.changed.connect(self._thumbnails_changed)

        self._model = _GridModel(provider, page_size=page_size, parent=self)
        self._model.loading_changed.connect(self.loading_changed)
        self._model.load_failed.connect(self.load_failed)
        self._model.total_changed.connect(self.total_changed)
        self._model.rowsInserted.connect(self._schedule)
        self._model.modelReset.connect(self._schedule)
        self.setModel(self._model)
        self.setItemDelegate(_TileDelegate(self))
        self._empty = EmptySlot(self, self._model)

        self.setFlow(QListView.Flow.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setUniformItemSizes(True)
        self.setLayoutMode(QListView.LayoutMode.Batched)
        self.setBatchSize(2000)
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection if multi_select
                              else QAbstractItemView.SelectionMode.SingleSelection)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.activated.connect(self._activate_item)
        self.verticalScrollBar().valueChanged.connect(self._schedule)
        self.verticalScrollBar().rangeChanged.connect(self._schedule)
        self._apply_theme(themed(self))

    # ---- data ---------------------------------------------------------------------------------------------------
    def list_model(self) -> LazyListModel:
        return self._model

    def set_provider(self, provider: ListProvider | AsyncListProvider | None) -> None:
        self._pressed = None
        self._model.set_provider(provider)
        self.scrollToTop()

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
    def _item_at(index: _Index) -> ListItem | None:
        item = index.data(ItemRole)  # a proxy's row number need not match the source
        return item if isinstance(item, ListItem) else None

    def current_item(self) -> ListItem | None:
        return self._item_at(self.currentIndex())

    def selected_items(self) -> list[ListItem]:
        indexes = sorted(self.selectedIndexes(), key=lambda i: i.row())
        return [item for index in indexes if (item := self._item_at(index)) is not None]

    def _activate_item(self, index: QModelIndex) -> None:
        if (item := self._item_at(index)) is not None:
            self.item_activated.emit(item)

    # ---- options ------------------------------------------------------------------------------------------------
    def tile_width(self) -> int:
        return self._tile_width

    def set_tile_width(self, pixels: int) -> None:
        if pixels < 1:
            raise ValueError("tile_width must be at least 1")
        self._tile_width = pixels
        self._relayout()

    def reload_thumbnails(self) -> None:
        """Forget every decoded picture, including the ones that could not be read, and ask for them again."""
        self._thumbs.reload()
        self._thumbnails_changed()

    def add_hover_action(self, key: str, label: str, *, icon: str) -> None:
        """Show a button on the tile under the mouse. Offer the same action in your context menu, for the keyboard."""
        if not key.strip() or key in self._actions or not label.strip():
            raise ValueError("Each hover action requires a unique key and a label")
        themed_icon(icon)  # raises for an unknown name
        self._actions[key] = (label, icon)
        self.viewport().update()

    def set_action_filter(self, predicate: Callable[[str, ListItem], bool] | None) -> None:
        """Show only hover actions where ``predicate(key, item)`` returns true."""
        self._action_filter = predicate
        self.viewport().update()

    def set_drag_filter(self, predicate: Callable[[ListItem], bool] | None) -> None:
        """Include only selected items where ``predicate(item)`` returns true in drag MIME data."""
        self._drag_filter = predicate

    # ---- layout -------------------------------------------------------------------------------------------------
    def _relayout(self) -> None:
        t = control_tokens(self, "virtual_grid")
        gap, pad = t.metric("gap"), t.metric("tile_padding")
        # Reserve the scrollbar whether or not it shows, so its appearing cannot change the column count.
        room = self.width() - 2 * self.frameWidth() - self.verticalScrollBar().sizeHint().width()
        columns = max(1, room // (self._tile_width + gap))
        cell = max(gap + 2 * pad + 1, (room - 1) // columns)  # Qt wraps a row that would exactly fill the width
        font = QFont(self.font())
        font.setPixelSize(t.metric("font_size"))
        lines = QFontMetrics(font).height()
        font.setPixelSize(t.metric("caption_font_size"))
        lines += QFontMetrics(font).height()
        well = _well_rect(t, QRect(0, 0, cell, 1), self._aspect)
        size = QSize(cell, well.height() + gap + 2 * pad + t.metric("text_gap") + lines)
        if size != self.gridSize():
            self.setGridSize(size)
        self._schedule()

    def _side(self) -> int:
        t = control_tokens(self, "virtual_grid")
        well = _well_rect(t, QRect(QPoint(), self.gridSize()), self._aspect)
        pixels = max(well.width(), well.height()) * self.devicePixelRatioF()
        return max(1, math.ceil(pixels / _SIDE_STEP)) * _SIDE_STEP

    # ---- thumbnails ---------------------------------------------------------------------------------------------
    def _schedule(self) -> None:
        if not self._sync.isActive():
            self._sync.start(0)

    def _thumbnails_changed(self) -> None:
        self.viewport().update()
        self._schedule()

    def _columns(self, count: int) -> int:
        # Asked of the layout rather than computed: being off by one puts "on screen" thousands of tiles away
        # once the view is scrolled far down.
        model, parent = self.model(), self.rootIndex()
        top = self.visualRect(model.index(0, self.modelColumn(), parent)).top()
        for row in range(1, min(count, 512)):
            if self.visualRect(model.index(row, self.modelColumn(), parent)).top() != top:
                return row
        return min(count, 512)

    def _request_thumbnails(self) -> None:
        side = self._side()
        cell = self.gridSize()
        model, parent = self.model(), self.rootIndex()
        count = model.rowCount(parent) if model is not None else 0
        if not self.isVisible() or not count or cell.isEmpty():
            self._thumbs.want((), side)
            return
        columns = self._columns(count)
        top = self.verticalScrollBar().value()
        first = min(count, top // cell.height() * columns)
        last = min(count, ((top + self.viewport().height() - 1) // cell.height() + 1) * columns)
        room = max(0, self._thumbs.limit // (side * side * 4) - (last - first))
        end = min(count, last + min(last - first, room))
        sources = [source for row in range(first, end)
                   if (source := getattr(self._item_at(model.index(row, self.modelColumn(), parent)),
                                         "source", None)) is not None]
        self._thumbs.want(sources, side)

    # ---- events -------------------------------------------------------------------------------------------------
    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._relayout()
        self.viewport().update()

    def resizeEvent(self, event: QResizeEvent) -> None:
        self._relayout()
        super().resizeEvent(event)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._relayout()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        self._schedule()

    def _action_rects(self, item_rect: QRect, item: ListItem | None = None) -> list[tuple[str, QRect]]:
        if not self._actions:
            return []
        keys = [k for k in self._actions if self._action_filter is None or item is None or self._action_filter(k, item)]
        if not keys:
            return []
        t = control_tokens(self, "virtual_grid")
        well = _well_rect(t, item_rect, self._aspect)
        size, inset = t.metric("action_size"), t.metric("overlay_inset")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        result = []
        for place, key in enumerate(reversed(keys)):
            offset = inset + place * (size + inset)
            left = well.left() + offset if rtl else well.right() + 1 - offset - size
            result.append((key, QRect(left, well.bottom() + 1 - inset - size, size, size)))
        return result[::-1]

    def _action_at(self, pos: QPoint) -> tuple[str, QModelIndex] | None:
        index = self.indexAt(pos)
        if index.isValid():
            item = self._item_at(index)
            for key, button in self._action_rects(self.visualRect(index), item):
                if button.contains(pos):
                    return key, index
        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and (hit := self._action_at(event.position().toPoint())):
            self._pressed = (hit[0], QPersistentModelIndex(hit[1]))
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._pressed is None:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        pressed, self._pressed = self._pressed, None
        if pressed is None:
            super().mouseReleaseEvent(event)
            return
        event.accept()
        hit = self._action_at(event.position().toPoint())
        if hit and hit[0] == pressed[0] and pressed[1] == hit[1] and (item := self._item_at(hit[1])) is not None:
            self.action_triggered.emit(hit[0], item)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self._action_at(event.position().toPoint()):
            self.mousePressEvent(event)
            return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        plain = event.modifiers() in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier)
        if event.key() == Qt.Key.Key_Space and plain and (item := self.current_item()) is not None:
            if not event.isAutoRepeat():
                self.preview_requested.emit(item)
            event.accept()
            return
        if sys.platform == "darwin" and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not event.isAutoRepeat() and self.currentIndex().isValid():
                self.activated.emit(self.currentIndex())
                event.accept()
                return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        if event.reason() == QContextMenuEvent.Reason.Keyboard:
            index = self.currentIndex()
            where = self.viewport().mapToGlobal(self.visualRect(index).center())
        else:
            index = self.indexAt(event.pos())
            where = event.globalPos()
            if index.isValid() and not self.selectionModel().isSelected(index):
                self.setCurrentIndex(index)
        if (item := self._item_at(index)) is not None:
            event.accept()
            self.context_requested.emit(item, where)
            return
        super().contextMenuEvent(event)

    def viewportEvent(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Paint and self.model() is not self._model:
            # A proxy can reorder visible rows without moving the scrollbar.
            self._schedule()
        if event.type() == QEvent.Type.ToolTip and (hit := self._action_at(event.pos())):
            QToolTip.showText(event.globalPos(), self._actions[hit[0]][0], self)
            return True
        return super().viewportEvent(event)

    # ---- drag out -----------------------------------------------------------------------------------------------
    def _drag_data(self) -> QMimeData | None:
        items = self.selected_items()
        if self._drag_filter is not None:
            items = [item for item in items if self._drag_filter(item)]
        files = [path for item in items if (path := getattr(item, "file", ""))]
        if not files:
            return None
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(path) for path in files])
        return data

    def startDrag(self, supported: Qt.DropAction) -> None:
        data = self._drag_data()
        if data is None:
            return
        drag = QDrag(self)
        drag.setMimeData(data)
        drag.exec(Qt.DropAction.CopyAction)
