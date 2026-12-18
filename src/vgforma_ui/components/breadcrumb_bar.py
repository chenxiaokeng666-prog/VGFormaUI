"""BreadcrumbBar: hierarchical navigation trail with chevron separators."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget

from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import Icon
from vgforma_ui.components.text import Text
from vgforma_ui.layouts.flow import FlowLayout


class BreadcrumbBar(QWidget):
    """Clickable breadcrumb path where the final segment marks the current location.

        crumbs = BreadcrumbBar([("root", "Library"), ("rings", "Rings"), ("gold", "Gold")])
        crumbs.item_clicked.connect(open_folder)
    """

    item_clicked = Signal(str)

    def __init__(
        self,
        items: Sequence[tuple[str, str]] = (),
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._items: list[tuple[str, str]] = []
        self._widgets: list[QWidget] = []
        self._layout = FlowLayout(self, gap=4)
        self.setAccessibleName(self.tr("Breadcrumb"))
        if items:
            self.set_items(items)

    def items(self) -> list[tuple[str, str]]:
        return list(self._items)

    def set_items(self, items: Sequence[tuple[str, str]]) -> None:
        cleaned = [(str(k), str(label)) for k, label in items]
        for key, label in cleaned:
            if not key.strip() or not label.strip():
                raise ValueError("each breadcrumb item needs a non-empty key and label")
        self._items = cleaned
        self._rebuild()

    def push(self, key: str, label: str) -> None:
        self.set_items([*self._items, (key, label)])

    def pop_to(self, key: str) -> None:
        for index, (item_key, _) in enumerate(self._items):
            if item_key == key:
                self.set_items(self._items[:index + 1])
                return
        raise KeyError(key)

    def _rebuild(self) -> None:
        for widget in self._widgets:
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()
        self._widgets.clear()

        chevron = "chevron-left" if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else "chevron-right"
        last = len(self._items) - 1
        for index, (key, label) in enumerate(self._items):
            if index > 0:
                sep = Icon(chevron, style={"size": 12}, parent=self)
                sep.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                self._layout.addWidget(sep)
                self._widgets.append(sep)
            if index < last:
                btn = Button(label, variant="ghost", size="sm", parent=self)
                btn.clicked.connect(lambda _=False, k=key: self.item_clicked.emit(k))
                self._layout.addWidget(btn)
                self._widgets.append(btn)
            else:
                current = Text(label, variant="heading", parent=self)
                current.setAccessibleName(label)
                self._layout.addWidget(current)
                self._widgets.append(current)
