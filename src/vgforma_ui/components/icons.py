"""Original VGForma line drawings. Coordinates use a 24-unit vector view box."""
from __future__ import annotations

from functools import lru_cache
from typing import cast

from PySide6.QtCore import QByteArray, QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QAction, QIcon, QIconEngine, QPainter, QPaintEvent, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QToolButton, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ControlKind
from vgforma_ui.theme.manager import ThemeManager, current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_PATHS = {
    "menu": "M3 5H21M3 12H17M3 19H21",
    "home": "M2 11L12 3L22 11M5 9V21H10V15H14V21H19V9",
    "back": "M10 5L3 12L10 19M3 12H21",
    "forward": "M14 5L21 12L14 19M21 12H3",
    "search": "M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10M15 15L21 21",
    "folder": "M3 19V5H10L13 8H21V19ZM3 11H21",
    "grid": "M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z",
    "list": "M3 5H5M9 5H21M3 12H5M9 12H21M3 19H5M9 19H18",
    "add": "M4 12H20M12 4V20",
    "close": "M5 5L19 19M19 5L5 19",
    "check": "M3 12L9 18L21 5",
    "copy": "M8 8H20V21H8ZM4 16V3H15",
    "save": "M4 3H16L21 8V21H4ZM8 3V9H15V3M8 21V14H17V21",
    "download": "M12 2V15M6 10L12 16L18 10M3 16V21H21V16",
    "filter": "M3 5H21M6 11H18M10 17H14",
    "calendar": "M3 6H21V21H3ZM8 3V8M16 3V8M3 11H21M8 16H10",
    "image": "M3 4H21V20H3ZM3 17L9 11L15 17L18 14L21 17M16 8H17",
    "palette": "M12 3C0 3 0 21 11 21C17 21 8 14 17 14C24 14 22 3 12 3ZM7 11H8M11 7H12M16 9H17",
    "sliders": "M3 7H7M11 7H21M7 4H11V10H7ZM3 17H14M18 17H21M14 14H18V20H14Z",
    "switch": "M8 6H16A6 6 0 0 1 16 18H8A6 6 0 0 1 8 6ZM18 12A2 2 0 1 1 14 12A2 2 0 1 1 18 12",
    "input": "M8 6H3V18H8M16 6H21V18H16M10 3H14M12 3V21M10 21H14",
    "button": "M8 18H4V6H20V12M11 11L21 16L17 17L15 21Z",
    "text": "M4 8V4H20V8M12 4V20M8 20H16",
    "info": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 11V17M12 7V7.5",
}
ICONS = tuple(_PATHS)


@lru_cache(maxsize=128)
def _svg(path: str, color: str) -> bytes:
    ink = to_qcolor(color)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
            f'<path d="{path}" fill="none" stroke="{ink.name()}" stroke-opacity="{ink.alphaF()}" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>').encode()


def _role_color(theme: ThemeSnapshot, role: str) -> str:
    kind, separator, field = role.partition(".")
    if separator:
        return theme.control(cast(ControlKind, kind)).color(field)
    return theme.color(role)


class _Engine(QIconEngine):
    def __init__(self, name: str, role: str, rtl: bool, path: str, disabled_role: str) -> None:
        super().__init__()
        self.path = path
        self.name_key, self.role, self.rtl = name, role, rtl
        self.disabled_role = disabled_role

    def clone(self) -> QIconEngine:
        return _Engine(self.name_key, self.role, self.rtl, self.path, self.disabled_role)

    def paint(self, painter, rect, mode, state):
        t = current_theme()
        role = self.disabled_role if mode == QIcon.Mode.Disabled else self.role
        color = _role_color(t, role)
        renderer = QSvgRenderer(QByteArray(_svg(self.path, color)))
        painter.save()
        if self.rtl and self.name_key in ("back", "forward"):
            painter.translate(rect.x() * 2 + rect.width(), 0)
            painter.scale(-1, 1)
        renderer.render(painter, QRectF(rect))
        painter.restore()

    def pixmap(self, size, mode, state):
        return self.scaledPixmap(size, mode, state, 1.0)

    def scaledPixmap(self, size, mode, state, scale):
        pixmap = QPixmap(size * scale)
        pixmap.fill(Qt.GlobalColor.transparent)
        with QPainter(pixmap) as painter:
            self.paint(painter, pixmap.rect(), mode, state)
        pixmap.setDevicePixelRatio(scale)
        return pixmap


def themed_icon(name: str, *, role: str = "text", rtl: bool = False) -> QIcon:
    """Return a scalable QIcon for Qt actions and widgets."""
    disabled_role = "icon_button.disabled_icon" if role == "icon_button.icon" else "disabled_text"
    return _make_icon(name, role, rtl=rtl, disabled_role=disabled_role)


def _make_icon(name: str, role: str, *, rtl: bool, disabled_role: str) -> QIcon:
    manager = ThemeManager.instance()
    path = _PATHS.get(name) or (manager.icon_path(name) if manager else None)
    if path is None:
        raise ValueError(f"Unknown icon {name!r}")
    try:
        _role_color(current_theme(), role)
    except KeyError as exc:
        raise ValueError(f"Unknown colour role {role!r}") from exc
    return QIcon(_Engine(name, role, rtl, path, disabled_role))


class Icon(QWidget):
    """Decorative icon. Supply accessible_name when the graphic conveys information."""

    def __init__(self, name: str, parent: QWidget | None = None, *, role: str | None = None,
                 accessible_name: str = "") -> None:
        super().__init__(parent)
        self._name = name
        foreground = "icon.foreground" if role is None else role
        self._icon = _make_icon(name, foreground, rtl=False, disabled_role="icon.disabled_foreground")
        self.setAccessibleName(accessible_name)
        set_props(self, vgf="icon")
        self._apply_theme(themed(self))

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        size = t.control("icon").metric("size")
        self.setFixedSize(QSize(size, size))
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            if self.layoutDirection() == Qt.LayoutDirection.RightToLeft and self._name in ("back", "forward"):
                painter.translate(self.width(), 0)
                painter.scale(-1, 1)
            mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
            self._icon.paint(painter, self.rect(), Qt.AlignmentFlag.AlignCenter, mode)


class IconButton(QToolButton):
    """Icon-only control backed by a Qt action. Reuse defaultAction() in a menu or toolbar."""

    def __init__(self, icon: str | QIcon | QAction, accessible_name: str, parent: QWidget | None = None) -> None:
        if not accessible_name.strip():
            raise ValueError("IconButton requires an accessible name")
        super().__init__(parent)
        if isinstance(icon, QAction):
            action = icon
        else:
            rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            image = themed_icon(icon, role="icon_button.icon", rtl=rtl) if isinstance(icon, str) else icon
            action = QAction(image, accessible_name, self)
        if action.icon().isNull():
            raise ValueError("IconButton requires an icon")
        self._name = icon if isinstance(icon, str) else None
        self.setDefaultAction(action)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.setAccessibleName(accessible_name)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        set_props(self, vgf="icon-button")
        self._apply_theme(themed(self))

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        style = t.control("icon_button")
        side = style.metric("size")
        self.setFixedSize(side, side)
        extent = min(style.metric("icon_size"), max(1, side - style.metric("focus_width") * 2))
        self.setIconSize(QSize(extent, extent))
        # The icon engine resolves colours on paint. Replacing QAction.icon on theme
        # changes would also reset a button disabled locally to its action's enabled state.
        self.update()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.LayoutDirectionChange and getattr(self, "_name", None) in ("back", "forward"):
            rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            self.setIcon(themed_icon(self._name, role="icon_button.icon", rtl=rtl))
