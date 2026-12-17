"""Toast and Toaster: short-lived notifications stacked in a corner of a window."""
from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtCore import QEvent, QObject, QPropertyAnimation, QTimer
from PySide6.QtGui import QEnterEvent, QHideEvent, QShowEvent
from PySide6.QtWidgets import QApplication, QFrame, QGraphicsOpacityEffect, QWidget

from vgforma_ui.components._base import check_choice
from vgforma_ui.components._notice import TONES, _check_title, _Notice
from vgforma_ui.components._styleable import styleable
from vgforma_ui.theme.manager import current_theme, on_theme_changed

_POSITIONS = ("top-start", "top", "top-end", "bottom-start", "bottom", "bottom-end")
_MAX_DURATION = 2_147_483_647


def _check_duration(value: int) -> int:
    if type(value) is not int:
        raise TypeError("duration_ms must be an integer")
    if not 0 <= value <= _MAX_DURATION:
        raise ValueError(f"duration_ms must be 0 or more milliseconds; got {value}")
    return value


@styleable
class Toast(_Notice):
    """One notification. Create it with :meth:`Toaster.show_toast`.

    ``dismiss()`` is safe to call at any time, including after the toast has already gone.
    """

    _kind = "toast"

    def __init__(self, title: str, host: QWidget, message: str, tone: str, action: str, duration_ms: int) -> None:
        self._duration = duration_ms
        self._remaining = duration_ms
        self._hovered = False
        self._done = False
        self._announced = False
        self._timer: QTimer | None = None
        self._fade: QPropertyAnimation | None = None
        super().__init__(title, host, message, tone, action, closable=True)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        QApplication.instance().focusChanged.connect(self._focus_changed)

    def duration_ms(self) -> int:
        """How long the toast shows before dismissing itself. 0 means until it is dismissed."""
        return self._duration

    def is_counting_down(self) -> bool:
        return self._timer is not None and self._timer.isActive()

    def dismiss(self) -> None:
        if self._done:
            return
        self._done = True
        self._release_focus()
        self._timer.stop()
        self.hide()
        self.dismissed.emit()
        # Leave the host once any signal handler has returned. A caller's reference stays valid.
        QTimer.singleShot(0, self, lambda: self.setParent(None))

    def _activate(self) -> None:
        self.action_triggered.emit()
        self.dismiss()

    def _has_focus_inside(self) -> bool:
        focus = QApplication.focusWidget()
        return focus is not None and (focus is self or self.isAncestorOf(focus))

    def _focus_changed(self, old: QWidget | None, new: QWidget | None) -> None:
        self._sync_timer()

    def _sync_timer(self) -> None:
        timer = self._timer
        if timer is None or not self._duration or self._done:
            return
        run = self.isVisible() and not self._hovered and not self._has_focus_inside()
        if run and not timer.isActive():
            timer.start(self._remaining)
        elif not run and timer.isActive():
            self._remaining = max(1, timer.remainingTime())
            timer.stop()

    def _announce(self) -> None:
        # Once per toast: showing the host again re-shows its children.
        if not self._announced:
            self._announced = True
            super()._announce()

    def enterEvent(self, event: QEnterEvent) -> None:
        super().enterEvent(event)
        self._hovered = True
        self._sync_timer()

    def leaveEvent(self, event: QEvent) -> None:
        super().leaveEvent(event)
        self._hovered = False
        self._sync_timer()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._sync_timer()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        self._hovered = False
        self._sync_timer()

    def _fade_in(self) -> None:
        duration = current_theme().motion("normal")
        if not duration:
            return
        effect = QGraphicsOpacityEffect(self)
        effect.setOpacity(0)
        self.setGraphicsEffect(effect)
        self._fade = QPropertyAnimation(effect, b"opacity", self)
        self._fade.setDuration(duration)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        # An opacity effect left in place makes Qt render the toast off screen on every paint.
        self._fade.finished.connect(lambda: self.setGraphicsEffect(None))
        self._fade.start()


class Toaster(QObject):
    """Shows toasts over ``host``, usually a window's central widget.

        toaster = Toaster(window.centralWidget())
        toast = toaster.show_toast("3 files moved", action="Undo")
        toast.action_triggered.connect(undo)

    At most ``max_visible`` toasts show at once and the rest wait in order. A toast dismisses itself after
    ``duration_ms``, unless it has an action or the ``danger`` tone, or ``show_toast`` is given its own duration.
    """

    def __init__(self, host: QWidget, *, position: str = "bottom-end", max_visible: int = 3,
                 duration_ms: int = 5000) -> None:
        check_choice("position", position, _POSITIONS)
        if type(max_visible) is not int:
            raise TypeError("max_visible must be an integer")
        if max_visible < 1:
            raise ValueError(f"max_visible must be at least 1; got {max_visible}")
        _check_duration(duration_ms)
        super().__init__(host)
        self._host = host
        self._position = position
        self._max_visible = max_visible
        self._duration = duration_ms
        self._visible: list[Toast] = []
        self._waiting: list[Toast] = []
        host.installEventFilter(self)
        on_theme_changed(host, lambda _theme: self._relayout())

    def position(self) -> str:
        return self._position

    def set_position(self, position: str) -> None:
        if check_choice("position", position, _POSITIONS) != self._position:
            self._position = position
            self._relayout()

    def visible_toasts(self) -> tuple[Toast, ...]:
        """The toasts on screen, oldest first."""
        return tuple(self._visible)

    def waiting_count(self) -> int:
        return len(self._waiting)

    def show_toast(self, title: str, *, message: str = "", tone: str = "info", action: str = "",
                   duration_ms: int | None = None, style: Mapping[str, object] | None = None,
                   look: str | None = None) -> Toast:
        _check_title(title)
        check_choice("tone", tone, TONES)
        if duration_ms is None:
            duration_ms = 0 if action or tone == "danger" else self._duration
        toast = Toast(title, self._host, message, tone, action, _check_duration(duration_ms), style=style, look=look)
        toast.installEventFilter(self)
        toast.dismissed.connect(lambda t=toast: self._remove(t))
        self._waiting.append(toast)
        self._promote()
        return toast

    def clear(self) -> None:
        """Dismiss every toast, including the ones still waiting."""
        waiting, self._waiting = self._waiting, []
        for toast in waiting:
            toast.dismiss()
        for toast in list(self._visible):
            toast.dismiss()

    def _promote(self) -> None:
        while self._waiting and len(self._visible) < self._max_visible:
            toast = self._waiting.pop(0)
            self._visible.append(toast)
            self._relayout()
            toast._fade_in()
            toast.show()
            toast.raise_()

    def _remove(self, toast: Toast) -> None:
        toast.removeEventFilter(self)
        if toast in self._waiting:
            self._waiting.remove(toast)
        elif toast in self._visible:
            self._visible.remove(toast)
            self._promote()
            self._relayout()

    def _relayout(self) -> None:
        if not self._visible:
            return
        t = current_theme().control("toast")
        margin, gap = t.metric("margin"), t.metric("stack_gap")
        host = self._host.rect()
        width = max(1, min(t.metric("width"), host.width() - 2 * margin))
        vertical, _, horizontal = self._position.partition("-")
        if not horizontal:
            x = (host.width() - width) // 2
        else:
            rtl = self._host.isRightToLeft()
            left = (horizontal == "start") != rtl
            x = margin if left else host.width() - width - margin
        top = vertical == "top"
        edge = margin if top else host.height() - margin
        for toast in reversed(self._visible):
            layout = toast.layout()
            layout.activate()
            height = (layout.totalHeightForWidth(width) if layout.hasHeightForWidth()
                      else layout.totalSizeHint().height())
            y = edge if top else edge - height
            toast.setGeometry(x, y, width, height)
            edge = y + height + gap if top else y - gap

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if watched is self._host:
            if kind in (QEvent.Type.Resize, QEvent.Type.LayoutDirectionChange):
                self._relayout()
        elif kind == QEvent.Type.LayoutRequest and isinstance(watched, QFrame):
            self._relayout()
        return False
