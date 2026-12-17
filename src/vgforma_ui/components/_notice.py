"""Shared anatomy of InfoBar and Toast: tone icon, title, message, action and close button. Internal."""
from __future__ import annotations

from weakref import ref

from PySide6.QtCore import QEvent, QObject, QRect, QRectF, Qt, Signal
from PySide6.QtGui import (
    QAccessible,
    QAccessibleAnnouncementEvent,
    QColor,
    QKeyEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QShowEvent,
)
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import check_choice, themed
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import IconButton, themed_icon
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot

TONES = ("info", "success", "warning", "danger")
_ICONS = {"info": "info", "success": "success", "warning": "warning", "danger": "error"}


def _check_title(title: str) -> str:
    if not title.strip():
        raise ValueError("title must not be empty")
    return title


class _ToneIcon(QWidget):
    def __init__(self, kind: str, tone: str) -> None:
        super().__init__()
        self._kind = kind
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.set_tone(tone)

    def set_tone(self, tone: str) -> None:
        self.name = _ICONS[tone]
        self._icon = themed_icon(self.name, role=f"{self._kind}.{tone}")
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        size = control_tokens(self, self._kind).metric("icon_size")
        box = QRect(0, 0, size, size)
        box.moveCenter(self.rect().center())
        with QPainter(self) as painter:
            self._icon.paint(painter, box)


class _FocusMemory(QObject):
    """Remembers the last widget focused outside a notice, to give focus back to."""

    def __init__(self, notice: QWidget) -> None:
        super().__init__(notice)
        self._previous: ref[QWidget] | None = None
        QApplication.instance().focusChanged.connect(self._changed)

    def _changed(self, old: QWidget | None, new: QWidget | None) -> None:
        notice = self.parent()
        if new is None or not (new is notice or notice.isAncestorOf(new)):
            return
        if old is not None and isValid(old) and not (old is notice or notice.isAncestorOf(old)):
            self._previous = ref(old)

    def target(self) -> QWidget | None:
        widget = self._previous() if self._previous else None
        if widget is not None and isValid(widget) and widget.isVisible() and widget.isEnabled():
            return widget
        return None


class _Notice(QFrame):
    action_triggered = Signal()
    dismissed = Signal()

    _kind = ""

    def __init__(self, title: str, parent: QWidget | None, message: str, tone: str, action: str,
                 closable: bool) -> None:
        _check_title(title)
        check_choice("tone", tone, TONES)
        super().__init__(parent)
        self._tone = tone
        self._focus_memory = _FocusMemory(self)
        self._icon = _ToneIcon(self._kind, tone)
        self._title = Text(title)
        self._message = Text(message, variant="caption")
        self._action = Button(action, variant="outline", size="sm")
        self._action.clicked.connect(self._activate)
        self._close = IconButton("close", self.tr("Dismiss"))
        self._close.defaultAction().triggered.connect(self.dismiss)

        grid = QGridLayout(self)
        grid.addWidget(self._icon, 0, 0, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(self._title, 0, 1, Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(self._close, 0, 2, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(self._message, 1, 1, 1, 2)
        grid.addWidget(self._action, 2, 1, 1, 2, Qt.AlignmentFlag.AlignLeading)
        grid.setColumnStretch(1, 1)

        self._message.setVisible(bool(message))
        self._action.setVisible(bool(action))
        self._close.setVisible(closable)
        self._describe()
        self._apply_theme(themed(self))

    def title(self) -> str:
        return self._title.text()

    def message(self) -> str:
        return self._message.text()

    def tone(self) -> str:
        return self._tone

    def action(self) -> str:
        return self._action.text()

    def dismiss(self) -> None:
        raise NotImplementedError

    def _activate(self) -> None:
        self.action_triggered.emit()

    def _release_focus(self) -> None:
        focus = QApplication.focusWidget()
        if focus is None or not (focus is self or self.isAncestorOf(focus)):
            return
        target = self._focus_memory.target()
        if target is not None:
            target.setFocus(Qt.FocusReason.OtherFocusReason)
        else:
            focus.clearFocus()

    def _spoken(self) -> str:
        tone = {
            "info": self.tr("Information"), "success": self.tr("Success"),
            "warning": self.tr("Warning"), "danger": self.tr("Error"),
        }[self._tone]
        parts = [tone, self._title.text(), self._message.text()]
        return ". ".join(part.rstrip(". ") for part in parts if part)

    def _describe(self) -> None:
        self.setAccessibleName(self._spoken())

    def _announcement(self) -> QAccessibleAnnouncementEvent:
        event = QAccessibleAnnouncementEvent(self, self._spoken())
        politeness = QAccessible.AnnouncementPoliteness
        event.setPoliteness(politeness.Assertive if self._tone == "danger" else politeness.Polite)
        return event

    def _announce(self) -> None:
        QAccessible.updateAccessibility(self._announcement())

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        # A spontaneous show is the window being restored; the notice itself is not new.
        if not event.spontaneous():
            self._announce()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape and not self._close.isHidden():
            event.accept()
            self.dismiss()
            return
        super().keyPressEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.LayoutDirectionChange:
            self.update()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, self._kind, theme)
        grid = self.layout()
        pad = t.metric("padding") + t.metric("border_width")
        grid.setContentsMargins(pad, pad, pad, pad)
        grid.setHorizontalSpacing(t.metric("gap"))
        grid.setVerticalSpacing(theme.space(1))
        side = self._close.sizeHint().height()
        self._icon.setFixedSize(t.metric("icon_size"), side)
        grid.setRowMinimumHeight(0, side)
        self.updateGeometry()
        self.update()

    def _fill_colors(self) -> tuple[QColor, ...]:
        """The colours painted over each other to make the surface, bottom first."""
        return (to_qcolor(control_tokens(self, self._kind).color("background")),)

    def _border_color(self) -> QColor:
        return to_qcolor(control_tokens(self, self._kind).color("border"))

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, self._kind)
        border, radius = t.metric("border_width"), t.metric("radius")
        box = QRectF(self.rect())
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            for color in self._fill_colors():
                painter.setBrush(color)
                painter.drawRoundedRect(box, radius, radius)
            if border:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(self._border_color(), border))
                half = border / 2
                painter.drawRoundedRect(box.adjusted(half, half, -half, -half), radius, radius)
