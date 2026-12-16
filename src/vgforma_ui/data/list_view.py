"""VirtualList: a QListView over a lazily fetched model, painted by a delegate (no widget per row).

    view = VirtualList(provider=MyProvider())
    view.item_activated.connect(lambda item: open_design(item.id))

M0 fetches pages synchronously on the GUI thread, which suits in-memory or fast local sources. Slow sources
(network, large databases) need the async provider planned in milestone F-08.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractListModel, QModelIndex, QPersistentModelIndex, QRect, QSize, Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QAbstractItemView, QListView, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.data.provider import ListItem, ListProvider
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

ItemRole = Qt.ItemDataRole.UserRole + 1     # the ListItem
IdRole = Qt.ItemDataRole.UserRole + 2       # its stable id
SubtitleRole = Qt.ItemDataRole.UserRole + 3

_Index = QModelIndex | QPersistentModelIndex


class LazyListModel(QAbstractListModel):
    """Fetches ``page_size`` rows at a time through Qt's canFetchMore / fetchMore."""

    def __init__(self, provider: ListProvider | None = None, *, page_size: int = 200, parent: Any = None) -> None:
        super().__init__(parent)
        if page_size < 1:
            raise ValueError("page_size must be at least 1")
        self._page = page_size
        self._provider: ListProvider | None = None
        self._rows: list[ListItem] = []
        self._done = True
        if provider is not None:
            self.set_provider(provider)

    def set_provider(self, provider: ListProvider | None) -> None:
        self.beginResetModel()
        self._provider = provider
        self._rows = []
        self._done = provider is None
        self.endResetModel()

    def provider(self) -> ListProvider | None:
        return self._provider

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
        return not parent.isValid() and not self._done

    def fetchMore(self, parent: _Index = QModelIndex()) -> None:  # noqa: B008
        if parent.isValid() or self._done or self._provider is None:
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


class ListItemDelegate(QStyledItemDelegate):
    """Paints title and optional subtitle with theme colours."""

    def sizeHint(self, option: QStyleOptionViewItem, index: _Index) -> QSize:
        t = current_theme()
        lines = 2 if index.data(SubtitleRole) else 1
        fm = QFontMetrics(option.font)
        return QSize(0, max(t.control_height("md"), lines * fm.height() + t.space(2) * 2))

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: _Index) -> None:
        t = current_theme()
        painter.save()
        rect = option.rect  # type: ignore[attr-defined]
        state = option.state  # type: ignore[attr-defined]
        selected = bool(state & QStyle.StateFlag.State_Selected)
        if selected:
            painter.fillRect(rect, to_qcolor(t.color("selection")))
        elif state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(rect, to_qcolor(t.color("elevated")))
        pad = t.space(3)
        inner = rect.adjusted(pad, 0, -pad, 0)
        title = index.data(Qt.ItemDataRole.DisplayRole) or ""
        subtitle = index.data(SubtitleRole) or ""
        fg = to_qcolor(t.color("selection_text" if selected else "text"))
        font = QFont(option.font)  # type: ignore[attr-defined]
        fm = QFontMetrics(font)
        if subtitle:
            block = fm.height() * 2
            top = QRect(inner.left(), inner.top() + (inner.height() - block) // 2, inner.width(), fm.height())
            bottom = QRect(inner.left(), top.bottom() + 1, inner.width(), fm.height())
            painter.setPen(fg)
            painter.drawText(top, Qt.AlignmentFlag.AlignVCenter, fm.elidedText(title, Qt.TextElideMode.ElideRight,
                                                                               top.width()))
            painter.setPen(to_qcolor(t.color("selection_text" if selected else "muted_text")))
            painter.drawText(bottom, Qt.AlignmentFlag.AlignVCenter,
                             fm.elidedText(subtitle, Qt.TextElideMode.ElideRight, bottom.width()))
        else:
            painter.setPen(fg)
            painter.drawText(inner, Qt.AlignmentFlag.AlignVCenter,
                             fm.elidedText(title, Qt.TextElideMode.ElideRight, inner.width()))
        if state & QStyle.StateFlag.State_HasFocus:
            painter.setPen(to_qcolor(t.color("focus")))
            painter.drawRect(rect.adjusted(1, 1, -2, -2))
        painter.restore()


class VirtualList(QListView):
    """A list that loads rows on demand and paints them; handles hundreds of thousands of rows."""

    item_activated = Signal(object)  # ListItem (Enter / double-click)

    def __init__(
        self,
        provider: ListProvider | None = None,
        parent: QWidget | None = None,
        *,
        page_size: int = 200,
        multi_select: bool = False,
    ) -> None:
        super().__init__(parent)
        set_props(self, vgf="list")
        self._model = LazyListModel(provider, page_size=page_size, parent=self)
        self.setModel(self._model)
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

    def set_provider(self, provider: ListProvider | None) -> None:
        self._model.set_provider(provider)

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
