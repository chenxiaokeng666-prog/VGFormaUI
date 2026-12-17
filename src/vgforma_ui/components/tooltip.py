"""A delayed, non-interactive hint attached to a widget."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtWidgets import QApplication, QLabel, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import set_props
from vgforma_ui.components._popup import place_popup, work_area
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.manager import current_theme, on_theme_changed
from vgforma_ui.theme.tokens import ThemeSnapshot

_KEYBOARD_FOCUS = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
                   Qt.FocusReason.ShortcutFocusReason)


@styleable
class Tooltip(QObject):
    """Attach a plain-text hint. Use one per widget and label the control separately.

    The delay is measured in milliseconds. A constructor delay overrides the theme.
    The owner controls the tooltip lifetime.
    """

    def __init__(self, owner: QWidget, text: str, *, delay: int | None = None) -> None:
        if delay is not None and not 0 <= delay <= 2_147_483_647:
            raise ValueError("Invalid tooltip delay")
        if owner.findChild(Tooltip, options=Qt.FindChildOption.FindDirectChildrenOnly) is not None:
            raise ValueError("Widget already has a Tooltip")
        super().__init__(owner)
        self._owner = owner
        self._delay = delay
        self._app = QApplication.instance()
        self._bubble = QLabel(owner, Qt.WindowType.ToolTip | Qt.WindowType.WindowTransparentForInput)
        self._bubble.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._bubble.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._bubble.setTextFormat(Qt.TextFormat.PlainText)
        self._bubble.setWordWrap(True)
        set_props(self._bubble, vgf="tooltip")
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._show)
        self._listening = False
        self._via_focus = False
        self.set_text(text)
        owner.installEventFilter(self)
        on_theme_changed(self, self._theme_changed)

    def set_text(self, text: str) -> None:
        self._owner.setToolTip(text)
        self._bubble.setText(text)
        if not text:
            self.dismiss()
        elif self.is_visible():
            self._position(current_theme())

    def is_visible(self) -> bool:
        return self._bubble.isVisible()

    def dismiss(self) -> None:
        self._timer.stop()
        self._bubble.hide()
        if self._listening:
            self._app.removeEventFilter(self)
            self._listening = False

    def _schedule(self, *, focus: bool) -> None:
        if self._listening:
            self._via_focus = self._via_focus or focus
            return
        if self._bubble.text() and self._owner.isVisible():
            self._via_focus = focus
            self._app.installEventFilter(self)
            self._listening = True
            delay = self._delay
            if delay is None:
                delay = control_tokens(self, "tooltip").metric("delay")
            self._timer.start(delay)

    def _show(self) -> None:
        if self._owner.isVisible():
            self._position(current_theme())
            self._bubble.show()
        else:
            self.dismiss()

    def _theme_changed(self, theme: ThemeSnapshot) -> None:
        if self.is_visible():
            self._position(theme)

    def _position(self, theme: ThemeSnapshot) -> None:
        owner = self._owner
        origin = owner.mapToGlobal(QPoint(0, 0))
        work = work_area(owner.mapToGlobal(owner.rect().center()), owner)
        bubble = self._bubble
        bubble.ensurePolished()
        t = control_tokens(self, "tooltip", theme)
        horizontal, vertical = t.metric("horizontal_padding"), t.metric("vertical_padding")
        bubble.setContentsMargins(horizontal, vertical, horizontal, vertical)
        width = min(bubble.sizeHint().width(), t.metric("maximum_width"), work.width())
        height = min(bubble.heightForWidth(width), work.height())
        bubble.resize(width, height)
        rtl = owner.layoutDirection() == Qt.LayoutDirection.RightToLeft
        bubble.move(place_popup(QRect(origin, owner.size()), QSize(width, height), work, t.metric("anchor_gap"), rtl))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if self._listening:
            if kind in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress) and event.key() == Qt.Key.Key_Escape:
                visible = self.is_visible()
                if kind == QEvent.Type.ShortcutOverride and visible:
                    event.accept()
                    return True
                if kind == QEvent.Type.KeyPress:
                    self.dismiss()
                    return visible
            if kind == QEvent.Type.MouseButtonPress or (
                    kind == QEvent.Type.WindowDeactivate
                    # The owner can already be gone while its windows are being torn down.
                    and (not isValid(self._owner) or watched is self._owner.window())):
                self.dismiss()
        if watched is self._owner:
            if kind == QEvent.Type.ToolTip:
                return True
            if kind == QEvent.Type.Enter:
                self._schedule(focus=False)
            elif kind == QEvent.Type.FocusIn and event.reason() in _KEYBOARD_FOCUS:
                self._schedule(focus=True)
            elif (kind == QEvent.Type.Hide
                  or kind == QEvent.Type.Leave and not self._via_focus
                  or kind == QEvent.Type.FocusOut and self._via_focus):
                self.dismiss()
        return False
