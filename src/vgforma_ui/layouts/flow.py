"""A Qt layout that wraps items at the container's available width."""
from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QLayoutItem, QStyle, QWidget

from vgforma_ui.layouts.boxes import _check_step
from vgforma_ui.theme.manager import current_theme, on_theme_changed
from vgforma_ui.theme.tokens import ThemeSnapshot


class FlowLayout(QLayout):
    """Arrange small groups of items in rows, using theme spacing steps."""

    def __init__(self, parent: QWidget | None = None, *, gap: int = 2, padding: int = 0) -> None:
        self._gap = _check_step("gap", gap)
        self._padding = _check_step("padding", padding)
        self._items: list[QLayoutItem] = []
        super().__init__(parent)
        self._apply_theme(current_theme())
        on_theme_changed(self, self._apply_theme)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.setSpacing(theme.space(self._gap))
        padding = theme.space(self._padding)
        self.setContentsMargins(padding, padding, padding, padding)

    def addItem(self, item: QLayoutItem) -> None:
        self._items.append(item)
        self.invalidate()

    def addLayout(self, layout: QLayout) -> None:
        """Add an unowned child layout using Qt's layout ownership rules."""
        ancestor = self
        while ancestor is not None:
            if ancestor is layout:
                raise ValueError("cannot add this layout to itself or one of its descendants")
            ancestor = ancestor.parent()
        if layout.parent() is not None:
            raise ValueError("child layout already has a parent")
        self.addChildLayout(layout)
        self.addItem(layout)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QLayoutItem | None:
        if not 0 <= index < len(self._items):
            return None
        item = self._items.pop(index)
        layout = item.layout()
        if layout is not None and layout.parent() is self:
            layout.setParent(None)
        self.invalidate()
        return item

    def _visible_items(self) -> list[QLayoutItem]:
        # Qt includes widgets that retain size when hidden. Spacers have isEmpty() set by design.
        return [item for item in self._items if not item.isEmpty() or item.spacerItem() is not None]

    def minimumSize(self) -> QSize:
        sizes = [item.minimumSize() for item in self._visible_items()]
        left, top, right, bottom = self.getContentsMargins()
        return QSize(
            max((size.width() for size in sizes), default=0) + left + right,
            max((size.height() for size in sizes), default=0) + top + bottom,
        )

    def sizeHint(self) -> QSize:
        items = self._visible_items()
        left, _, right, _ = self.getContentsMargins()
        gap = max(0, self.spacing())
        width = sum(item.sizeHint().width() for item in items) + max(0, len(items) - 1) * gap
        width = max(width + left + right, self.minimumSize().width())
        return QSize(width, self.heightForWidth(width))

    def expandingDirections(self) -> Qt.Orientation:
        return Qt.Orientation.Horizontal

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._arrange(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._arrange(rect, apply=True)

    def _arrange(self, rect: QRect, *, apply: bool) -> int:
        left, top, right, bottom = self.getContentsMargins()
        available = max(0, rect.width() - left - right)
        bounds = QRect(rect.x() + left, rect.y() + top, available, max(0, rect.height() - top - bottom))
        parent = self.parentWidget()
        direction = parent.layoutDirection() if parent is not None else Qt.LayoutDirection.LeftToRight
        gap = max(0, self.spacing())
        x = y = row_height = 0
        for item in self._visible_items():
            minimum, hint = item.minimumSize(), item.sizeHint()
            width = max(minimum.width(), min(hint.width(), available))
            if x and x + width > available:
                x = 0
                y += row_height + gap
                row_height = 0
            height = item.heightForWidth(width) if item.hasHeightForWidth() else hint.height()
            height = max(minimum.height(), min(item.maximumSize().height(), height if height >= 0 else hint.height()))
            if apply:
                logical = QRect(bounds.x() + x, bounds.y() + y, width, height)
                item.setGeometry(QStyle.visualRect(direction, bounds, logical))
            x += width + gap
            row_height = max(row_height, height)
        return top + y + row_height + bottom
