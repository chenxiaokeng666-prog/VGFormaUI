"""TreeView: hierarchical tree with lazy child loading and optional checkboxes."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QModelIndex, Qt, Signal
from PySide6.QtGui import QIcon, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QTreeView, QWidget

from vgforma_ui.components._base import mark_scrollbars, set_props, themed
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.theme.tokens import ThemeSnapshot

_KEY_ROLE = Qt.ItemDataRole.UserRole + 1
_LAZY_ROLE = Qt.ItemDataRole.UserRole + 2
_PLACEHOLDER_ROLE = Qt.ItemDataRole.UserRole + 3


@dataclass
class TreeNode:
    """Node definition for :class:`TreeView`."""

    key: str
    label: str
    icon: str | QIcon | None = None
    checkable: bool = False
    checked: bool = False
    children: Sequence[TreeNode] = ()
    lazy_loader: Callable[[TreeNode], Sequence[TreeNode]] | None = None
    data: Any = None


class TreeView(QTreeView):
    """Hierarchical tree view supporting lazy child loading and checkboxes.

        tree = TreeView()
        tree.set_nodes([TreeNode("root", "Folders", lazy_loader=load_subfolders)])
        tree.item_activated.connect(open_folder)
    """

    item_activated = Signal(str)
    selection_changed = Signal(str)
    checked_changed = Signal(str, bool)

    def __init__(self, parent: QWidget | None = None, *, show_header: bool = False) -> None:
        super().__init__(parent)
        set_props(self, vgf="tree-view")
        mark_scrollbars(self)
        self._model = QStandardItemModel(self)
        self._model.itemChanged.connect(self._on_item_changed)
        self.setModel(self._model)
        self.setHeaderHidden(not show_header)
        self.setUniformRowHeights(True)
        self.expanded.connect(self._on_expanded)
        self.activated.connect(self._on_activated)
        self.selectionModel().currentChanged.connect(self._on_current_changed)
        self._apply_theme(themed(self))

    def set_nodes(self, nodes: Sequence[TreeNode]) -> None:
        self._model.clear()
        root = self._model.invisibleRootItem()
        for node in nodes:
            root.appendRow(self._build_item(node))

    def current_key(self) -> str | None:
        idx = self.currentIndex()
        if not idx.isValid():
            return None
        key = idx.data(_KEY_ROLE)
        return str(key) if key is not None else None

    def _build_item(self, node: TreeNode) -> QStandardItem:
        if not node.key.strip() or not node.label.strip():
            raise ValueError("TreeNode requires a non-empty key and label")
        item = QStandardItem(node.label)
        item.setEditable(False)
        item.setData(node.key, _KEY_ROLE)
        if isinstance(node.icon, str):
            item.setIcon(themed_icon(node.icon))
        elif isinstance(node.icon, QIcon):
            item.setIcon(node.icon)
        if node.checkable:
            item.setCheckable(True)
            item.setCheckState(Qt.CheckState.Checked if node.checked else Qt.CheckState.Unchecked)
        for child in node.children:
            item.appendRow(self._build_item(child))
        if node.lazy_loader is not None and not node.children:
            item.setData((node, False), _LAZY_ROLE)
            placeholder = QStandardItem("")
            placeholder.setEditable(False)
            placeholder.setData(True, _PLACEHOLDER_ROLE)
            item.appendRow(placeholder)
        return item

    def _on_expanded(self, index: QModelIndex) -> None:
        item = self._model.itemFromIndex(index)
        if item is None:
            return
        lazy = item.data(_LAZY_ROLE)
        if not lazy:
            return
        node, loaded = lazy
        if loaded:
            return
        item.setData((node, True), _LAZY_ROLE)
        if item.rowCount() == 1 and item.child(0).data(_PLACEHOLDER_ROLE):
            item.removeRow(0)
        for child in node.lazy_loader(node):
            item.appendRow(self._build_item(child))

    def _on_activated(self, index: QModelIndex) -> None:
        key = index.data(_KEY_ROLE)
        if key is not None:
            self.item_activated.emit(str(key))

    def _on_current_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        key = current.data(_KEY_ROLE)
        if key is not None:
            self.selection_changed.emit(str(key))

    def _on_item_changed(self, item: QStandardItem) -> None:
        if item.isCheckable() and item.data(_KEY_ROLE) is not None:
            self.checked_changed.emit(str(item.data(_KEY_ROLE)), item.checkState() == Qt.CheckState.Checked)

    def _apply_theme(self, _theme: ThemeSnapshot) -> None:
        self.viewport().update()
