"""NavigationRail: a narrow column of icon buttons, usually beside a NavigationView."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QKeyEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QToolButton, QVBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, has_focus_visible, set_props, themed, track_focus_visible
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_STATUS_TONES = ("accent", "info", "success", "warning", "danger")


class _RailButton(QToolButton):
    def __init__(self, name: str | None, image: QIcon) -> None:
        super().__init__()
        self._name = name
        self._image = image
        self._tone = ""
        self.setCheckable(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        track_focus_visible(self)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "navigation_rail")
        enabled, checked = self.isEnabled(), self.isChecked()
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            ring = t.metric("focus_width")
            box = QRectF(self.rect()).adjusted(ring / 2, ring / 2, -ring / 2, -ring / 2)
            radius = min(t.metric("radius"), box.height() / 2)
            painter.setPen(Qt.PenStyle.NoPen)
            if checked:
                painter.setBrush(to_qcolor(t.color("selected_background")))
                painter.drawRoundedRect(box, radius, radius)
            elif enabled and self.underMouse():
                painter.setBrush(to_qcolor(t.color("hover")))
                painter.drawRoundedRect(box, radius, radius)
            if has_focus_visible(self) and ring:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(to_qcolor(t.color("focus")), ring))
                painter.drawRoundedRect(box, radius, radius)
            size = t.metric("icon_size")
            rect = QRect((self.width() - size) // 2, (self.height() - size) // 2, size, size)
            if self._name is not None:
                role = "selected_foreground" if checked else "icon"
                themed_icon(self._name, role=t.color(role if enabled else "disabled_foreground")).paint(painter, rect)
            else:
                mode = QIcon.Mode.Normal if enabled else QIcon.Mode.Disabled
                self._image.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode)
            if self._tone:
                dot = t.metric("dot_size")
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(to_qcolor(control_tokens(self, "badge").color(self._tone)))
                x = rect.left() - dot // 3 if self.layoutDirection() == Qt.LayoutDirection.RightToLeft \
                    else rect.right() - dot * 2 // 3
                painter.drawEllipse(QRectF(x, rect.top() - dot / 3, dot, dot))


@styleable
class NavigationRail(QWidget):
    """A column of icon buttons with one selection of its own.

        rail = NavigationRail(label="Apps")
        rail.add_item("projects", "Projects", icon="folder")
        rail.add_item("help", "Help", icon="help", footer=True)
        rail.selection_changed.connect(show_area)

    The rail is one Tab stop. Up, Down, Home and End move between its items; Space or Enter activates one.
    """

    selection_changed = Signal(str)
    item_activated = Signal(str)

    def __init__(self, parent: QWidget | None = None, *, label: str, edge_to_edge: bool = False) -> None:
        if not label.strip():
            raise ValueError("label must not be empty: it is the rail's accessible name")
        super().__init__(parent)
        self._buttons: dict[str, _RailButton] = {}
        self._footer_keys: list[str] = []
        self._current: str | None = None
        self._roving: str | None = None
        self._edge_to_edge = edge_to_edge
        set_props(self, vgf="navigation-rail")
        self.setAccessibleName(label)
        outer = QVBoxLayout(self)
        self._top = QVBoxLayout()
        self._bottom = QVBoxLayout()
        outer.addLayout(self._top)
        outer.addStretch(1)
        outer.addLayout(self._bottom)
        self._apply_theme(themed(self))

    def add_item(self, key: str, label: str, *, icon: str | QIcon, footer: bool = False) -> None:
        if not key.strip() or key in self._buttons or not label.strip():
            raise ValueError("Each rail item requires a unique key and a label")
        if isinstance(icon, str):
            themed_icon(icon)  # raises for an unknown name
            button = _RailButton(icon, QIcon())
        elif icon.isNull():
            raise ValueError("A rail item requires an icon")
        else:
            button = _RailButton(None, icon)
        button.setAccessibleName(label)
        button.setToolTip(label)
        button.clicked.connect(lambda _checked=False, k=key: self._activated(k))
        button.installEventFilter(self)
        self._buttons[key] = button
        if footer:
            self._footer_keys.append(key)
        (self._bottom if footer else self._top).addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)
        self._size(button)
        if self._current is None:
            self.set_current_key(key)
        self._sync_focus()

    def add_widget(self, widget: QWidget, *, footer: bool = False) -> None:
        """Place your own widget in the rail, such as a logo at the top or an Avatar at the bottom."""
        (self._bottom if footer else self._top).addWidget(widget, 0, Qt.AlignmentFlag.AlignHCenter)

    def current_key(self) -> str | None:
        return self._current

    def set_current_key(self, key: str) -> None:
        if key not in self._buttons:
            raise KeyError(key)
        changed = key != self._current
        self._current = key
        self._roving = key
        for name, button in self._buttons.items():
            button.setChecked(name == key)
        self._sync_focus()
        if changed:
            self.selection_changed.emit(key)

    def set_status(self, key: str, label: str | None, *, tone: str = "danger") -> None:
        """Show a status dot on an item. ``label`` says what it means; ``None`` removes it."""
        button = self._buttons[key]
        if label is None:
            button._tone = ""
            button.setAccessibleDescription("")
        else:
            if not label.strip():
                raise ValueError("a status dot needs a label: it cannot be shown by colour alone")
            button._tone = check_choice("tone", tone, _STATUS_TONES)
            button.setAccessibleDescription(label)
        button.update()

    def _activated(self, key: str) -> None:
        self.set_current_key(key)
        self.item_activated.emit(key)

    def _order(self) -> list[str]:
        top = [key for key in self._buttons if key not in self._footer_keys]
        return [key for key in top + self._footer_keys if self._buttons[key].isEnabled()]

    def _sync_focus(self) -> None:
        for key, button in self._buttons.items():
            policy = Qt.FocusPolicy.StrongFocus if key == self._roving else Qt.FocusPolicy.ClickFocus
            button.setFocusPolicy(policy)

    def _move(self, from_key: str, event_key: int) -> None:
        order = self._order()
        if not order:
            return
        index = order.index(from_key) if from_key in order else 0
        if event_key == Qt.Key.Key_Home:
            index = 0
        elif event_key == Qt.Key.Key_End:
            index = len(order) - 1
        else:
            index = (index + (1 if event_key == Qt.Key.Key_Down else -1)) % len(order)
        self._roving = order[index]
        self._sync_focus()
        self._buttons[self._roving].setFocus(Qt.FocusReason.TabFocusReason)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            key = next((k for k, b in self._buttons.items() if b is watched), None)
            if key is not None:
                code = event.key()
                if code in (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Home, Qt.Key.Key_End):
                    self._move(key, code)
                    return True
                if code in (Qt.Key.Key_Left, Qt.Key.Key_Right):
                    return True  # Qt would otherwise walk an exclusive group; selection changes only on activation
                if code in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not event.isAutoRepeat():
                    watched.click()
                    return True
        return super().eventFilter(watched, event)

    def edge_to_edge(self) -> bool:
        return self._edge_to_edge

    def set_edge_to_edge(self, enabled: bool) -> None:
        self._edge_to_edge = bool(enabled)
        self._apply_theme(current_theme())

    def _size(self, button: _RailButton) -> None:
        t = control_tokens(self, "navigation_rail")
        side = t.metric("item_size")
        width = t.metric("width") if self._edge_to_edge else side
        button.setFixedSize(QSize(width, side))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "navigation_rail", theme)
        pad = 0 if self._edge_to_edge else t.metric("padding")
        self.layout().setContentsMargins(0, pad, 0, pad)
        for box in (self._top, self._bottom):
            box.setSpacing(t.metric("gap"))
        self.setFixedWidth(t.metric("width"))
        for button in self._buttons.values():
            self._size(button)
            button.update()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "navigation_rail")
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(t.color("background")))
            painter.drawRoundedRect(QRectF(self.rect()), t.metric("radius"), t.metric("radius"))
