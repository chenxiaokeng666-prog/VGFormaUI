"""A delayed, non-interactive hint attached to a widget."""
from __future__ import annotations

from html import escape

from PySide6.QtCore import QEasingCurve, QEvent, QObject, QPoint, QRect, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtWidgets import QApplication, QGraphicsDropShadowEffect, QLabel, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import set_props
from vgforma_ui.components._popup import place_popup, work_area
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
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

    def __init__(
        self, owner: QWidget, text: str, *, delay: int | None = None, title: str = "", shortcut: str = "",
    ) -> None:
        if delay is not None and not 0 <= delay <= 2_147_483_647:
            raise ValueError("Invalid tooltip delay")
        if owner.findChild(Tooltip, options=Qt.FindChildOption.FindDirectChildrenOnly) is not None:
            raise ValueError("Widget already has a Tooltip")
        super().__init__(owner)
        self._owner = owner
        self._delay = delay
        self._text = ""
        self._title = title
        self._shortcut = shortcut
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
        self._fade = QVariantAnimation(self)
        self._fade.valueChanged.connect(self._on_fade)
        self._fade.finished.connect(self._on_fade_done)
        self._fading_out = False
        self._listening = False
        self._via_focus = False
        self.set_text(text)
        owner.installEventFilter(self)
        on_theme_changed(self, self._theme_changed)

    def _sync_content(self) -> None:
        parts = [p for p in (self._title, self._text, self._shortcut) if p]
        self._owner.setToolTip(" — ".join(parts) if len(parts) > 1 else (parts[0] if parts else ""))
        if not self._title and not self._shortcut:
            self._bubble.setTextFormat(Qt.TextFormat.PlainText)
            self._bubble.setText(self._text)
            return
        self._bubble.setTextFormat(Qt.TextFormat.RichText)
        lines: list[str] = []
        if self._title:
            lines.append(f"<b>{escape(self._title)}</b>")
        if self._text:
            lines.append(escape(self._text))
        if self._shortcut:
            muted = current_theme().color("muted_text")
            lines.append(f'<span style="color:{muted}; font-size:90%;">{escape(self._shortcut)}</span>')
        self._bubble.setText("<br>".join(lines))

    def set_text(self, text: str) -> None:
        self._text = text
        self._sync_content()
        if not (self._text or self._title):
            self.dismiss()
        elif self.is_visible():
            self._position(current_theme())

    def set_title(self, title: str) -> None:
        self._title = title
        self._sync_content()
        if not (self._text or self._title):
            self.dismiss()
        elif self.is_visible():
            self._position(current_theme())

    def set_shortcut(self, shortcut: str) -> None:
        self._shortcut = shortcut
        self._sync_content()
        if self.is_visible():
            self._position(current_theme())

    def is_visible(self) -> bool:
        return self._bubble.isVisible() and not self._fading_out

    def _on_fade(self, value: object) -> None:
        if isValid(self._bubble):
            self._bubble.setWindowOpacity(float(value))

    def _on_fade_done(self) -> None:
        if self._fading_out and isValid(self._bubble):
            self._fading_out = False
            self._bubble.hide()
            self._bubble.setWindowOpacity(1.0)

    def dismiss(self) -> None:
        self._timer.stop()
        if self._listening:
            self._app.removeEventFilter(self)
            self._listening = False
        theme = current_theme()
        duration = 0 if theme.reduced_motion else control_tokens(self, "tooltip", theme).metric("fade_ms")
        if duration > 0 and self._bubble.isVisible() and not self._fading_out:
            self._fading_out = True
            self._fade.stop()
            self._fade.setEasingCurve(getattr(QEasingCurve.Type, theme.easing))
            self._fade.setDuration(duration)
            self._fade.setStartValue(self._bubble.windowOpacity())
            self._fade.setEndValue(0.0)
            self._fade.start()
        else:
            self._fade.stop()
            self._fading_out = False
            self._bubble.hide()
            self._bubble.setWindowOpacity(1.0)

    def _schedule(self, *, focus: bool) -> None:
        if self._listening:
            self._via_focus = self._via_focus or focus
            return
        if (self._text or self._title) and self._owner.isVisible():
            self._via_focus = focus
            self._app.installEventFilter(self)
            self._listening = True
            delay = self._delay
            if delay is None:
                delay = control_tokens(self, "tooltip").metric("delay")
            self._timer.start(delay)

    def _show(self) -> None:
        if self._owner.isVisible():
            theme = current_theme()
            self._position(theme)
            self._fading_out = False
            self._fade.stop()
            duration = 0 if theme.reduced_motion else control_tokens(self, "tooltip", theme).metric("fade_ms")
            if duration > 0:
                self._bubble.setWindowOpacity(0.0)
                self._bubble.show()
                self._fade.setEasingCurve(getattr(QEasingCurve.Type, theme.easing))
                self._fade.setDuration(duration)
                self._fade.setStartValue(0.0)
                self._fade.setEndValue(1.0)
                self._fade.start()
            else:
                self._bubble.setWindowOpacity(1.0)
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
        if not isinstance(bubble.graphicsEffect(), QGraphicsDropShadowEffect):
            effect = QGraphicsDropShadowEffect(bubble)
            effect.setOffset(0, 2)
            bubble.setGraphicsEffect(effect)
        shadow = bubble.graphicsEffect()
        if isinstance(shadow, QGraphicsDropShadowEffect):
            shadow_color = to_qcolor(t.color("shadow"))
            shadow_color.setAlpha(45 if theme.mode == "light" else 95)
            shadow.setColor(shadow_color)
            shadow.setBlurRadius(float(t.metric("shadow_size")))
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
