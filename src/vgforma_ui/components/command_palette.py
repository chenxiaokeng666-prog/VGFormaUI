"""CommandPalette: Ctrl+K searchable command launcher dialog."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import QDialog, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from vgforma_ui.components._base import set_props
from vgforma_ui.components.text_input import TextInput


@dataclass(frozen=True)
class CommandEntry:
    """One command shown inside :class:`CommandPalette`."""

    key: str
    title: str
    category: str = ""
    shortcut: str = ""
    callback: Callable[[], None] | None = None


class CommandPalette(QDialog):
    """Keyboard-driven Ctrl+K command palette with instant filtering.

        palette = CommandPalette(window)
        palette.set_commands([CommandEntry("reindex", "Reindex library", category="Catalog")])
        palette.bind_shortcut(window)
    """

    command_triggered = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        set_props(self, vgf="command-palette")
        self.setMinimumWidth(460)
        self._commands: list[CommandEntry] = []
        self._shortcut: QShortcut | None = None

        self._search = TextInput(placeholder=self.tr("Type a command…"), clearable=True, parent=self)
        self._search.textChanged.connect(self._filter)
        self._search.installEventFilter(self)

        self._list = QListWidget(self)
        self._list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._list.itemActivated.connect(self._activate_item)
        self._list.itemClicked.connect(self._activate_item)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        layout.addWidget(self._search)
        layout.addWidget(self._list, 1)

    def set_commands(self, commands: Sequence[CommandEntry]) -> None:
        self._commands = list(commands)
        self._filter(self._search.text())

    def bind_shortcut(self, owner: QWidget, sequence: str = "Ctrl+K") -> QShortcut:
        self._shortcut = QShortcut(QKeySequence(sequence), owner)
        self._shortcut.activated.connect(self.open_palette)
        return self._shortcut

    def open_palette(self) -> None:
        self._search.clear()
        self._filter("")
        parent = self.parentWidget()
        if parent is not None:
            center = parent.mapToGlobal(parent.rect().center())
            self.move(center.x() - self.width() // 2, parent.mapToGlobal(parent.rect().topLeft()).y() + 64)
        self.show()
        self._search.setFocus()

    def _filter(self, query: str) -> None:
        q = query.strip().lower()
        self._list.clear()
        for cmd in self._commands:
            haystack = f"{cmd.category} {cmd.title}".lower()
            if q and q not in haystack:
                continue
            label = f"{cmd.category}: {cmd.title}" if cmd.category else cmd.title
            if cmd.shortcut:
                label = f"{label}  [{cmd.shortcut}]"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, cmd)
            self._list.addItem(item)
        if self._list.count():
            self._list.setCurrentRow(0)

    def _activate_item(self, item: QListWidgetItem) -> None:
        cmd = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(cmd, CommandEntry):
            self.close()
            self.command_triggered.emit(cmd.key)
            if cmd.callback is not None:
                cmd.callback()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._search and event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            code = event.key()
            if code == Qt.Key.Key_Down and self._list.count():
                self._list.setCurrentRow((self._list.currentRow() + 1) % self._list.count())
                return True
            if code == Qt.Key.Key_Up and self._list.count():
                self._list.setCurrentRow((self._list.currentRow() - 1) % self._list.count())
                return True
            if code in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                current = self._list.currentItem()
                if current is not None:
                    self._activate_item(current)
                    return True
            if code == Qt.Key.Key_Escape:
                self.close()
                return True
        return super().eventFilter(watched, event)
