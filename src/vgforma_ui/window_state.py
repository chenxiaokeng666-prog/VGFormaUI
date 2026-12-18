"""Save and restore window size, position and splitter pane sizes."""
from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, QRect, QSettings, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QSplitter, QWidget


def _clamped_geometry(x: int, y: int, width: int, height: int) -> QRect:
    rect = QRect(x, y, max(160, width), max(120, height))
    screens = QGuiApplication.screens()
    if not screens:
        return rect
    target = QGuiApplication.screenAt(rect.center()) or QGuiApplication.primaryScreen()
    if target is None:
        return rect
    avail = target.availableGeometry()
    w = min(rect.width(), avail.width())
    h = min(rect.height(), avail.height())
    nx = max(avail.left(), min(rect.x(), avail.right() - w + 1))
    ny = max(avail.top(), min(rect.y(), avail.bottom() - h + 1))
    return QRect(nx, ny, w, h)


def capture_window_state(window: QWidget, *splitters: QSplitter) -> dict[str, Any]:
    """Capture ``window`` geometry, maximized state and optional ``splitters`` sizes as plain JSON-safe data."""
    maximized = window.isMaximized()
    geom = window.normalGeometry() if maximized and not window.normalGeometry().isEmpty() else window.geometry()
    return {
        "x": geom.x(),
        "y": geom.y(),
        "width": geom.width(),
        "height": geom.height(),
        "maximized": maximized,
        "splitters": [list(splitter.sizes()) for splitter in splitters],
    }


def apply_window_state(window: QWidget, state: Mapping[str, Any], *splitters: QSplitter) -> bool:
    """Restore geometry, maximized state and optional ``splitters`` sizes onto ``window``."""
    if not isinstance(state, Mapping):
        return False
    try:
        x = int(state["x"])
        y = int(state["y"])
        width = int(state["width"])
        height = int(state["height"])
    except (KeyError, TypeError, ValueError):
        return False
    if width <= 0 or height <= 0:
        return False
    window.setGeometry(_clamped_geometry(x, y, width, height))
    if state.get("maximized"):
        window.setWindowState(window.windowState() | Qt.WindowState.WindowMaximized)
    saved_splitters = state.get("splitters")
    if isinstance(saved_splitters, (list, tuple)):
        for splitter, sizes in zip(splitters, saved_splitters, strict=False):
            if isinstance(sizes, (list, tuple)) and len(sizes) == splitter.count():
                try:
                    splitter.setSizes([max(0, int(s)) for s in sizes])
                except (TypeError, ValueError):
                    pass
    return True


class WindowState(QObject):
    """Automatically restores and saves window geometry and splitter pane sizes."""

    def __init__(
        self,
        window: QWidget,
        store: QSettings | Path | str,
        *splitters: QSplitter,
        key: str = "window_state",
    ) -> None:
        super().__init__(window)
        self._window = window
        self._store = store
        self._splitters = splitters
        self._key = key
        self.restore()
        window.installEventFilter(self)

    def save(self) -> dict[str, Any]:
        data = capture_window_state(self._window, *self._splitters)
        encoded = json.dumps(data)
        if isinstance(self._store, QSettings):
            self._store.setValue(self._key, encoded)
            self._store.sync()
        else:
            path = Path(self._store)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(encoded, encoding="utf-8")
        return data

    def restore(self) -> bool:
        raw: object = None
        if isinstance(self._store, QSettings):
            raw = self._store.value(self._key)
        else:
            path = Path(self._store)
            if path.is_file():
                raw = path.read_text(encoding="utf-8")
        if not isinstance(raw, str) or not raw:
            return False
        try:
            data = json.loads(raw)
        except ValueError:
            return False
        return apply_window_state(self._window, data, *self._splitters)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._window and event.type() in (QEvent.Type.Close, QEvent.Type.Hide):
            self.save()
        return super().eventFilter(watched, event)


def bind_window_state(
    window: QWidget,
    store: QSettings | Path | str,
    *splitters: QSplitter,
    key: str = "window_state",
) -> WindowState:
    """Restore window and splitter state from ``store`` now and save automatically on hide/close."""
    return WindowState(window, store, *splitters, key=key)
