"""Drawer: edge-anchored side sheet overlay with dim scrim and Escape dismissal."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRect, Qt, Signal
from PySide6.QtGui import QColor, QKeySequence, QMouseEvent, QPainter, QPaintEvent, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components.card import Card
from vgforma_ui.components.icons import IconButton
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot


class Drawer(QWidget):
    """Side sheet overlay sliding over a host widget or window.

        drawer = Drawer(window, title="Filters", edge="right", width=360)
        drawer.set_content(filter_panel)
        drawer.open()
    """

    closed = Signal()

    def __init__(
        self,
        parent: QWidget,
        *,
        title: str = "",
        edge: str = "right",
        width: int = 360,
    ) -> None:
        super().__init__(parent)
        self._edge = check_choice("edge", edge, ("left", "right"))
        self._panel_width = max(160, int(width))
        set_props(self, vgf="drawer")
        self._scrim = QColor(0, 0, 0, 110)

        self._panel = Card(padding=4, elevation="raised", parent=self)
        self._header_title = Text(title, variant="title", parent=self._panel)
        close_btn = IconButton("close", self.tr("Close"), self._panel)
        close_btn.clicked.connect(self.close)
        header = QWidget(self._panel)
        h_box = QHBoxLayout(header)
        h_box.setContentsMargins(0, 0, 0, 0)
        h_box.addWidget(self._header_title, 1)
        h_box.addWidget(close_btn)
        if not title:
            self._header_title.hide()
        self._panel.set_header(header)

        self._content: QWidget | None = None
        self._esc = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self._esc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._esc.activated.connect(self.close)

        parent.installEventFilter(self)
        self.hide()
        self._apply_theme(themed(self))

    def set_content(self, widget: QWidget) -> None:
        if self._content is not None:
            self._content.setParent(None)
            self._content.deleteLater()
        self._content = widget
        self._panel.add(widget, 1)

    def open(self) -> None:
        self._sync_geometry()
        self.show()
        self.raise_()
        self._panel.setFocus()

    def close(self) -> bool:
        was_open = self.isVisible()
        ok = super().close()
        if was_open:
            self.closed.emit()
        return ok

    def _sync_geometry(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self.setGeometry(parent.rect())
        w = min(self._panel_width, max(160, self.width() - 32))
        x = 0 if self._edge == "left" else self.width() - w
        self._panel.setGeometry(QRect(x, 0, w, self.height()))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.parentWidget() and event.type() == QEvent.Type.Resize and self.isVisible():
            self._sync_geometry()
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._panel.geometry().contains(event.position().toPoint()):
            self.close()
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), self._scrim)

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        self._scrim = to_qcolor(t.color("overlay"))
        self.update()
