"""CommandBar: horizontal action bar that moves overflowing commands into a More menu."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon, QKeySequence, QResizeEvent
from PySide6.QtWidgets import QHBoxLayout, QLayout, QSizePolicy, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import IconButton
from vgforma_ui.components.menu import Menu
from vgforma_ui.components.text import Separator
from vgforma_ui.theme.tokens import ThemeSnapshot


@dataclass
class _Entry:
    key: str
    text: str
    icon: str | QIcon | None
    shortcut: str | QKeySequence | None
    widget: QWidget
    is_separator: bool = False


class CommandBar(QWidget):
    """Toolbar of action buttons that automatically overflows extra items into a menu.

        bar = CommandBar()
        bar.add_command("new", "New", icon="add")
        bar.add_command("export", "Export", icon="download")
        bar.command_triggered.connect(handle_command)
    """

    command_triggered = Signal(str)

    def __init__(self, parent: QWidget | None = None, *, spacing: int = 4) -> None:
        super().__init__(parent)
        set_props(self, vgf="command-bar")
        self._spacing = spacing
        self._entries: list[_Entry] = []
        self._overflow_keys: list[str] = []

        self._more = IconButton("more", self.tr("More commands"), self)
        self._menu = Menu(parent=self._more)
        self._more.setMenu(self._menu)
        self._more.setPopupMode(IconButton.ToolButtonPopupMode.InstantPopup)
        self._more.hide()

        self._layout = QHBoxLayout(self)
        self._layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(spacing)
        self._layout.addStretch(1)
        self._layout.addWidget(self._more, 0, Qt.AlignmentFlag.AlignVCenter)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._apply_theme(themed(self))

    def add_command(
        self,
        key: str,
        text: str,
        *,
        icon: str | QIcon | None = None,
        shortcut: str | QKeySequence | None = None,
        on_click: Callable[[], None] | None = None,
        enabled: bool = True,
    ) -> Button:
        if not key.strip() or not text.strip() or any(e.key == key and not e.is_separator for e in self._entries):
            raise ValueError("Each command requires a unique non-empty key and text")
        btn = Button(text, variant="ghost", size="sm", icon=icon, parent=self)
        btn.setEnabled(enabled)
        if shortcut is not None:
            btn.setShortcut(QKeySequence(shortcut))
        btn.clicked.connect(lambda _=False, k=key: self.command_triggered.emit(k))
        if on_click is not None:
            btn.clicked.connect(lambda _=False: on_click())
        self._layout.insertWidget(len(self._entries), btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self._entries.append(_Entry(key, text, icon, shortcut, btn))
        self._relayout()
        return btn

    def add_separator(self) -> Separator:
        sep = Separator(parent=self)
        sep.setFixedSize(1, 18)
        self._layout.insertWidget(len(self._entries), sep, 0, Qt.AlignmentFlag.AlignVCenter)
        self._entries.append(_Entry(f"__sep_{len(self._entries)}", "", None, None, sep, is_separator=True))
        self._relayout()
        return sep

    def command(self, key: str) -> Button | None:
        for entry in self._entries:
            if entry.key == key and isinstance(entry.widget, Button):
                return entry.widget
        return None

    def overflow_keys(self) -> list[str]:
        return list(self._overflow_keys)

    def _relayout(self) -> None:
        avail = self.width()
        if avail <= 0:
            for entry in self._entries:
                entry.widget.show()
            self._more.hide()
            self._overflow_keys = []
            return

        more_w = self._more.sizeHint().width() + self._spacing
        used = 0
        overflow: list[_Entry] = []
        # Reserve room for More button only if needed.
        widths = [e.widget.sizeHint().width() for e in self._entries]
        total = sum(widths) + self._spacing * max(0, len(self._entries) - 1)
        limit = avail if total <= avail else max(0, avail - more_w)

        fitting = True
        for entry, w in zip(self._entries, widths, strict=True):
            need = w + (self._spacing if used > 0 else 0)
            if fitting and used + need <= limit:
                entry.widget.show()
                used += need
            else:
                fitting = False
                entry.widget.hide()
                if not entry.is_separator:
                    overflow.append(entry)

        self._menu.clear()
        self._overflow_keys = [e.key for e in overflow]
        for entry in overflow:
            act = self._menu.add_item(
                entry.text,
                icon=entry.icon,
                shortcut=entry.shortcut,
                enabled=entry.widget.isEnabled(),
            )
            act.triggered.connect(lambda _=False, b=entry.widget: b.click())
        self._more.setVisible(bool(overflow))

    def minimumSizeHint(self) -> QSize:
        base = super().minimumSizeHint()
        return QSize(self._more.sizeHint().width(), base.height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._relayout()

    def _apply_theme(self, _theme: ThemeSnapshot) -> None:
        self._relayout()
