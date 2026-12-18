"""SplitPane: themed QSplitter that saves and restores its pane sizes."""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QRectF, QSettings, Qt, Signal
from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtWidgets import QSplitter, QSplitterHandle, QWidget

from vgforma_ui.components._base import check_choice, themed
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot


class _SplitHandle(QSplitterHandle):
    def __init__(self, orientation: Qt.Orientation, parent: QSplitter) -> None:
        super().__init__(orientation, parent)
        self._hovered = False
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def enterEvent(self, event: QEvent) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "separator")
        color = control_tokens(self, "input").color("focus") if self._hovered else t.color("color")
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(color))
            if self.orientation() == Qt.Orientation.Horizontal:
                grip_h = min(28, max(12, self.height() // 5))
                w = 3 if self._hovered else 1
                x = (self.width() - w) / 2
                y = (self.height() - grip_h) / 2
                painter.drawRoundedRect(QRectF(x, y, w, grip_h), w / 2, w / 2)
            else:
                grip_w = min(28, max(12, self.width() // 5))
                h = 3 if self._hovered else 1
                x = (self.width() - grip_w) / 2
                y = (self.height() - h) / 2
                painter.drawRoundedRect(QRectF(x, y, grip_w, h), h / 2, h / 2)


class SplitPane(QSplitter):
    """Resizable split view with themed handles and optional size persistence.

        split = SplitPane(sidebar, content, orientation="horizontal")
        split.bind_state(settings, key="main_split")
    """

    sizes_changed = Signal(list)

    def __init__(
        self,
        *panes: QWidget,
        orientation: str = "horizontal",
        sizes: tuple[int, ...] | list[int] | None = None,
        collapsible: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        kind = check_choice("orientation", orientation, ("horizontal", "vertical"))
        qt_orient = Qt.Orientation.Horizontal if kind == "horizontal" else Qt.Orientation.Vertical
        super().__init__(qt_orient, parent)
        self.setChildrenCollapsible(collapsible)
        self.setHandleWidth(7)
        self._store: QSettings | Path | str | None = None
        self._key = "split_pane"
        for pane in panes:
            self.addWidget(pane)
        if sizes is not None:
            self.setSizes([int(s) for s in sizes])
        self.splitterMoved.connect(lambda _pos, _idx: self._on_moved())
        self._apply_theme(themed(self))

    def createHandle(self) -> QSplitterHandle:
        return _SplitHandle(self.orientation(), self)

    def _on_moved(self) -> None:
        self.sizes_changed.emit(self.sizes())
        if self._store is not None:
            self.save_sizes(self._store, key=self._key)

    def save_sizes(self, store: QSettings | Path | str, *, key: str = "split_pane") -> list[int]:
        current = self.sizes()
        encoded = json.dumps(current)
        if isinstance(store, QSettings):
            store.setValue(key, encoded)
            store.sync()
        else:
            path = Path(store)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(encoded, encoding="utf-8")
        return current

    def restore_sizes(self, store: QSettings | Path | str, *, key: str = "split_pane") -> bool:
        raw: object = None
        if isinstance(store, QSettings):
            raw = store.value(key)
        else:
            path = Path(store)
            if path.is_file():
                raw = path.read_text(encoding="utf-8")
        if not isinstance(raw, str) or not raw:
            return False
        try:
            parsed = json.loads(raw)
        except ValueError:
            return False
        if not isinstance(parsed, list) or len(parsed) != self.count():
            return False
        try:
            self.setSizes([max(0, int(v)) for v in parsed])
        except (TypeError, ValueError):
            return False
        return True

    def bind_state(self, store: QSettings | Path | str, *, key: str = "split_pane") -> bool:
        """Restore saved pane sizes from ``store`` and save on future drags or hide."""
        self._store = store
        self._key = key
        self.installEventFilter(self)
        return self.restore_sizes(store, key=key)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self and self._store is not None and event.type() in (QEvent.Type.Hide, QEvent.Type.Close):
            self.save_sizes(self._store, key=self._key)
        return super().eventFilter(watched, event)

    def _apply_theme(self, _theme: ThemeSnapshot) -> None:
        self.update()
