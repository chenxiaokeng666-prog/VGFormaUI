"""Original VGForma line drawings. Coordinates use a 24-unit vector view box."""
from __future__ import annotations

from functools import lru_cache
from typing import cast

from PySide6.QtCore import QByteArray, QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QAction, QIcon, QIconEngine, QPainter, QPaintEvent, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QToolButton, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed, track_focus_visible
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.styles.qss import button_ink
from vgforma_ui.theme.colors import is_hex_color, to_qcolor
from vgforma_ui.theme.controls import ControlKind
from vgforma_ui.theme.manager import ThemeManager, current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_PATHS = {
    "menu": "M3 5H21M3 12H17M3 19H21",
    "sidebar": "M3 4H21V20H3ZM9 4V20",
    "shield": "M12 3L20 6V12C20 17 16 20 12 21C8 20 4 17 4 12V6Z",
    "flask": "M9 3H15M10 3V9L4 20H20L14 9V3M7 15H17",
    "pie-chart": "M11 4A9 9 0 1 0 20 13H11ZM15 3V9H21A6 6 0 0 0 15 3Z",
    "sparkles": "M10 4L12 10L18 12L12 14L10 20L8 14L2 12L8 10ZM19 3V7M17 5H21",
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
    # Direction
    "chevron-up": "M5 15L12 8L19 15",
    "chevron-down": "M5 9L12 16L19 9",
    "chevron-left": "M15 5L8 12L15 19",
    "chevron-right": "M9 5L16 12L9 19",
    "arrow-up": "M5 10L12 3L19 10M12 3V21",
    "arrow-down": "M5 14L12 21L19 14M12 3V21",
    "sort": "M7 4V20M3 8L7 4L11 8M17 4V20M13 16L17 20L21 16",
    "external-link": "M10 5H4V20H19V14M14 3H21V10M21 3L11 13",
    # Status
    "warning": "M12 3L22 20H2ZM12 9V14M12 17V17.5",
    "error": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M9 9L15 15M15 9L9 15",
    "success": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M7.5 12L11 15.5L17 9",
    "help": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M9 9C9 5.5 15 5.5 15 9C15 11.5 12 11 12 14M12 17V17.5",
    "bell": "M5 17H19L17 14V10A5 5 0 0 0 7 10V14ZM10 21H14",
    # Editing
    "edit": "M4 20L5 15L16 4L20 8L9 19ZM13.5 6.5L17.5 10.5",
    "delete": "M3 6H21M9 6V3H15V6M5 6L6 21H18L19 6M10 10V17M14 10V17",
    "minus": "M4 12H20",
    "more": "M5 12H5.5M12 12H12.5M19 12H19.5",
    "more-vertical": "M12 5V5.5M12 12V12.5M12 19V19.5",
    "refresh": "M20 8A9 9 0 1 0 21 14M20 3V8H15",
    "rotate": "M20 12A8 8 0 1 1 17 6M17 2V6H13M9 10H15V16H9Z",
    "crop": "M7 2V17H22M2 7H17V22",
    "archive": "M3 3H21V8H3ZM5 8V21H19V8M9 12H15",
    "share": "M9 10.5L16 6.5M9 13.5L16 17.5M9 12A3 3 0 1 1 3 12A3 3 0 1 1 9 12"
             "M22 5A3 3 0 1 1 16 5A3 3 0 1 1 22 5M22 19A3 3 0 1 1 16 19A3 3 0 1 1 22 19",
    "send": "M3 4L22 12L3 20L6 12ZM6 12H22",
    "link": "M10 8H7A4 4 0 0 0 7 16H10M14 8H17A4 4 0 0 1 17 16H14M8 12H16",
    "pin": "M8 3H16L15 10L19 14H5L9 10ZM12 14V22",
    "tag": "M3 3H12L21 12L12 21L3 12ZM8 8H8.5",
    # Visibility and view
    "eye": "M2 12C7 3 17 3 22 12C17 21 7 21 2 12ZM15 12A3 3 0 1 1 9 12A3 3 0 1 1 15 12",
    "eye-off": "M2 12C7 3 17 3 22 12C17 21 7 21 2 12ZM15 12A3 3 0 1 1 9 12A3 3 0 1 1 15 12M3 3L21 21",
    "zoom-in": "M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10M15 15L21 21M7 10H13M10 7V13",
    "zoom-out": "M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10M15 15L21 21M7 10H13",
    "fit": "M3 9V3H9M15 3H21V9M21 15V21H15M9 21H3V15M8 8H16V16H8Z",
    "fullscreen": "M3 9V3H9M15 3H21V9M21 15V21H15M9 21H3V15",
    "sun": "M16 12A4 4 0 1 1 8 12A4 4 0 1 1 16 12M12 2V4M12 20V22M2 12H4M20 12H22"
           "M5 5L6.5 6.5M17.5 17.5L19 19M19 5L17.5 6.5M6.5 17.5L5 19",
    "moon": "M20 15A9 9 0 1 1 9 4A7 7 0 0 0 20 15Z",
    "monitor": "M3 4H21V17H3ZM8 21H16M12 17V21",
    # Media
    "camera": "M3 7H7L9 4H15L17 7H21V20H3ZM16 13A4 4 0 1 1 8 13A4 4 0 1 1 16 13",
    "play": "M7 4L20 12L7 20Z",
    "pause": "M8 4V20M16 4V20",
    "stop": "M5 5H19V19H5Z",
    # Files and storage
    "file": "M5 2H14L19 7V22H5ZM14 2V7H19",
    "files": "M8 2H16L21 7V18H8ZM16 2V7H21M4 6V22H17",
    "folder-open": "M3 19V5H10L13 8H20V11M3 19L6 11H22L19 19Z",
    "folder-add": "M3 19V5H10L13 8H21V19ZM12 10.5V16.5M9 13.5H15",
    "upload": "M12 16V3M6 9L12 3L18 9M3 16V21H21V16",
    "database": "M20 5C20 9 4 9 4 5C4 1 20 1 20 5M4 5V19C4 23 20 23 20 19V5M4 12C4 16 20 16 20 12",
    "server": "M3 3H21V10H3ZM3 14H21V21H3ZM7 6.5H7.5M7 17.5H7.5",
    "cloud": "M7 19A5 5 0 0 1 7 9A6 6 0 0 1 18 10A4.5 4.5 0 0 1 17.5 19Z",
    "cloud-upload": "M7 18A5 5 0 0 1 7 8A6 6 0 0 1 18 9A4.5 4.5 0 0 1 18 18M12 22V12M8.5 15.5L12 12L15.5 15.5",
    "cloud-download": "M7 18A5 5 0 0 1 7 8A6 6 0 0 1 18 9A4.5 4.5 0 0 1 18 18M12 12V22M8.5 18.5L12 22L15.5 18.5",
    "printer": "M7 8V3H17V8M7 17H3V8H21V17H17M7 13H17V21H7Z",
    "mail": "M3 5H21V19H3ZM3 6L12 14L21 6",
    # Time
    "clock": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 7V12L16 14",
    "history": "M4 8A9 9 0 1 1 3 14M4 3V8H9M12 7V12L16 14",
    # People and security
    "user": "M16 7A4 4 0 1 1 8 7A4 4 0 1 1 16 7M4 21C4 12 20 12 20 21",
    "users": "M13 7A4 4 0 1 1 5 7A4 4 0 1 1 13 7M2 21C2 12 16 12 16 21"
             "M16 3.5A4 4 0 0 1 16 10.5M18 14C21 15 22 17 22 21",
    "lock": "M5 10H19V21H5ZM8 10V7A4 4 0 0 1 16 7V10M12 14V17",
    "unlock": "M5 10H19V21H5ZM8 10V7A4 4 0 0 1 15.5 5M12 14V17",
    "key": "M11 8A4.5 4.5 0 1 1 2 8A4.5 4.5 0 1 1 11 8M10 11L21 21M17 17L20 14M14 14L16.5 11.5",
    "power": "M12 2V11M7 5A9 9 0 1 0 17 5",
    "globe": "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M3 12H21M12 3C6 9 6 15 12 21M12 3C18 9 18 15 12 21",
    "settings": "M10 2H14L14.6 5L17.4 6.6L20.3 5.6L22.3 9.1L20 11.1V12.9L22.3 14.9L20.3 18.4L17.4 17.4L14.6 19"
                "L14 22H10L9.4 19L6.6 17.4L3.7 18.4L1.7 14.9L4 12.9V11.1L1.7 9.1L3.7 5.6L6.6 6.6L9.4 5Z"
                "M15 12A3 3 0 1 1 9 12A3 3 0 1 1 15 12",
    # Favourites
    "star": "M12 3L14.8 9L21 9.8L16.5 14.2L17.6 20.5L12 17.4L6.4 20.5L7.5 14.2L3 9.8L9.2 9Z",
    "heart": "M12 21C-4 10 5 -1 12 7C19 -1 28 10 12 21Z",
}
ICONS = tuple(_PATHS)
# Drawings that point along the reading direction and flip in right-to-left layouts.
_MIRRORED = frozenset({"back", "forward", "chevron-left", "chevron-right"})


@lru_cache(maxsize=128)
def _svg(path: str, color: str) -> bytes:
    ink = to_qcolor(color)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
            f'<path d="{path}" fill="none" stroke="{ink.name()}" stroke-opacity="{ink.alphaF()}" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>').encode()


@lru_cache(maxsize=512)
def _renderer(path: str, color: str) -> QSvgRenderer:
    """Parsed once per drawing and colour. Size and device scale are applied when rendering. GUI thread only."""
    return QSvgRenderer(QByteArray(_svg(path, color)))


def _role_color(theme: ThemeSnapshot, role: str) -> str:
    if is_hex_color(role):  # a colour a widget resolved for itself, such as a styled Button's label colour
        return role
    if role.startswith("button:"):  # a Button's label colour, so its named icon matches the text
        _, variant, tone, state = role.split(":")
        if state == "disabled":
            return theme.control(cast(ControlKind, f"button.{variant}")).color("disabled_foreground")
        return button_ink(theme, variant, tone)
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
        renderer = _renderer(self.path, color)
        painter.save()
        if self.rtl and self.name_key in _MIRRORED:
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
    if role.startswith("button:"):
        disabled_role = role.rpartition(":")[0] + ":disabled"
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


_STATUS_TONES = ("accent", "info", "success", "warning", "danger")


@styleable
class Icon(QWidget):
    """Decorative icon. Supply accessible_name when the graphic conveys information."""

    def __init__(self, name: str, parent: QWidget | None = None, *, role: str | None = None,
                 tone: str | None = None, accessible_name: str = "") -> None:
        super().__init__(parent)
        self._name = name
        self._role = role
        self._tone = check_choice("tone", tone, _STATUS_TONES) if tone is not None else None
        foreground = role if role is not None else (self._tone or "icon.foreground")
        self._icon = _make_icon(name, foreground, rtl=False, disabled_role="icon.disabled_foreground")
        self.setAccessibleName(accessible_name)
        set_props(self, vgf="icon")
        self._apply_theme(themed(self))

    def tone(self) -> str | None:
        return self._tone

    def set_tone(self, tone: str | None) -> None:
        self._tone = check_choice("tone", tone, _STATUS_TONES) if tone is not None else None
        if self._role is None:
            foreground = self._tone or "icon.foreground"
            self._icon = _make_icon(self._name, foreground, rtl=False, disabled_role="icon.disabled_foreground")
        self.update()

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        size = control_tokens(self, "icon", t).metric("size")
        self.setFixedSize(QSize(size, size))
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            if self.layoutDirection() == Qt.LayoutDirection.RightToLeft and self._name in _MIRRORED:
                painter.translate(self.width(), 0)
                painter.scale(-1, 1)
            mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
            icon = self._icon
            if self._overrides:
                t = control_tokens(self, "icon")
                icon = _make_icon(self._name, t.color("foreground"), rtl=False,
                                  disabled_role=t.color("disabled_foreground"))
            icon.paint(painter, self.rect(), Qt.AlignmentFlag.AlignCenter, mode)


@styleable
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
        self._status_tone = ""
        self._status_label = ""
        self.setDefaultAction(action)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.setAccessibleName(accessible_name)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        set_props(self, vgf="icon-button")
        track_focus_visible(self, repolish_on_change=True)
        self._apply_theme(themed(self))

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        style = control_tokens(self, "icon_button", t)
        side = style.metric("size")
        self.setFixedSize(side, side)
        extent = min(style.metric("icon_size"), max(1, side - style.metric("focus_width") * 2))
        self.setIconSize(QSize(extent, extent))
        # The icon engine resolves colours on paint. Replacing QAction.icon on theme
        # changes would also reset a button disabled locally to its action's enabled state.
        self.update()

    def _style_changed(self, theme: ThemeSnapshot) -> None:
        styled = bool(self._overrides)
        if self._name is None or not (styled or self.__dict__.get("_icon_styled")):
            return
        self._icon_styled = styled
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        if styled:
            t = control_tokens(self, "icon_button", theme)
            icon = _make_icon(self._name, t.color("icon"), rtl=rtl, disabled_role=t.color("disabled_icon"))
        else:
            icon = themed_icon(self._name, role="icon_button.icon", rtl=rtl)
        self.defaultAction().setIcon(icon)

    def status(self) -> tuple[str, str] | None:
        """Current ``(label, tone)`` when a status dot is shown, or ``None``."""
        return (self._status_label, self._status_tone) if self._status_tone else None

    def set_status(self, label: str | None, *, tone: str = "danger") -> None:
        """Show a status dot on the icon. ``label`` says what it means; ``None`` removes it."""
        if label is None:
            self._status_tone = ""
            self._status_label = ""
            self.setAccessibleDescription("")
        else:
            if not label.strip():
                raise ValueError("a status dot needs a label: it cannot be shown by colour alone")
            self._status_tone = check_choice("tone", tone, _STATUS_TONES)
            self._status_label = label
            self.setAccessibleDescription(label)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if not self._status_tone:
            return
        t = control_tokens(self, "icon_button")
        dot = t.metric("dot_size")
        icon_size = self.iconSize()
        x0 = (self.width() - icon_size.width()) // 2
        y0 = (self.height() - icon_size.height()) // 2
        x = x0 - dot // 3 if self.layoutDirection() == Qt.LayoutDirection.RightToLeft \
            else x0 + icon_size.width() - dot * 2 // 3
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(control_tokens(self, "badge").color(self._status_tone)))
            painter.drawEllipse(QRectF(x, y0 - dot / 3, dot, dot))

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.LayoutDirectionChange and getattr(self, "_name", None) in _MIRRORED:
            rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            self.setIcon(themed_icon(self._name, role="icon_button.icon", rtl=rtl))
