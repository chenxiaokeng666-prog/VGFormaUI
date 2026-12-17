"""EmptyState: what to show where content would be, when there is none."""
from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, Qt, Signal
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QPainter, QPaintEvent, QShowEvent
from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget

from vgforma_ui.components._base import themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot


class _IconCircle(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.name: str | None = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_name(self, name: str | None) -> None:
        self._icon = themed_icon(name, role="empty_state.icon") if name else None
        self.name = name
        self.setVisible(name is not None)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._icon is None:
            return
        t = control_tokens(self, "empty_state")
        fill = to_qcolor(t.color("circle"))
        fill.setAlphaF(fill.alphaF() * t.metric("circle_opacity") / 100)
        size = t.metric("icon_size")
        box = QRect(0, 0, size, size)
        box.moveCenter(self.rect().center())
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawEllipse(QRectF(self.rect()))
            self._icon.paint(painter, box)


def _check_title(title: str) -> str:
    if not title.strip():
        raise ValueError("title must not be empty")
    return title


@styleable
class EmptyState(QWidget):
    """An icon, a title, an explanation and up to two ways forward, centred in the space it is given.

    Every part except the title is optional. Pass an empty string to a setter to remove a message or an action.
    """

    action_triggered = Signal()
    secondary_action_triggered = Signal()

    def __init__(self, title: str, parent: QWidget | None = None, *, message: str = "", icon: str | None = None,
                 action: str = "", secondary_action: str = "") -> None:
        _check_title(title)
        if icon is not None:
            themed_icon(icon)  # raises for an unknown name, before anything is created
        super().__init__(parent)
        self._circle = _IconCircle()
        self._circle.set_name(icon)
        self._title = Text(title, variant="heading")
        self._message = Text(message, variant="muted")
        for label in (self._title, self._message):
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._action = Button(action)
        self._action.clicked.connect(self.action_triggered)
        self._secondary = Button(secondary_action, variant="outline")
        self._secondary.clicked.connect(self.secondary_action_triggered)

        self._content = QWidget()
        column = QVBoxLayout(self._content)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self._circle, 0, Qt.AlignmentFlag.AlignHCenter)
        self._icon_gap = QWidget()
        column.addWidget(self._icon_gap)
        column.addWidget(self._title)
        self._text_gap = QWidget()
        column.addWidget(self._text_gap)
        column.addWidget(self._message)
        self._actions = QWidget()
        buttons = QHBoxLayout(self._actions)
        buttons.addStretch(1)
        buttons.addWidget(self._action)
        buttons.addWidget(self._secondary)
        buttons.addStretch(1)
        column.addWidget(self._actions)

        outer = QVBoxLayout(self)
        outer.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self._content, 1000)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        self._sync()
        self._apply_theme(themed(self))

    def title(self) -> str:
        return self._title.text()

    def set_title(self, text: str) -> None:
        if _check_title(text) != self._title.text():
            self._title.setText(text)
            if self.isVisible():
                self._announce()

    def message(self) -> str:
        return self._message.text()

    def set_message(self, text: str) -> None:
        if text != self._message.text():
            self._message.setText(text)
            self._sync()

    def icon_name(self) -> str | None:
        return self._circle.name

    def set_icon_name(self, name: str | None) -> None:
        if name != self._circle.name:
            self._circle.set_name(name)
            self._sync()

    def action(self) -> str:
        return self._action.text()

    def set_action(self, text: str) -> None:
        self._set_button(self._action, text)

    def secondary_action(self) -> str:
        return self._secondary.text()

    def set_secondary_action(self, text: str) -> None:
        self._set_button(self._secondary, text)

    def _set_button(self, button: Button, text: str) -> None:
        if text != button.text():
            if not text and QApplication.focusWidget() is button:
                button.clearFocus()
            button.setText(text)
            self._sync()

    def _sync(self) -> None:
        has_message = bool(self._message.text())
        self._message.setVisible(has_message)
        self._text_gap.setVisible(has_message)
        self._icon_gap.setVisible(self._circle.name is not None)
        self._action.setVisible(bool(self._action.text()))
        self._secondary.setVisible(bool(self._secondary.text()))
        self._actions.setVisible(bool(self._action.text() or self._secondary.text()))

    def _spoken(self) -> str:
        parts = (self._title.text(), self._message.text())
        return ". ".join(part.rstrip(". ") for part in parts if part)

    def _announce(self) -> None:
        event = QAccessibleAnnouncementEvent(self, self._spoken())
        event.setPoliteness(QAccessible.AnnouncementPoliteness.Polite)
        QAccessible.updateAccessibility(event)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        # A spontaneous show is the window being restored; nothing new has happened.
        if not event.spontaneous():
            self._announce()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "empty_state", theme)
        pad = t.metric("padding")
        self.layout().setContentsMargins(pad, pad, pad, pad)
        self._content.setMaximumWidth(t.metric("text_width"))
        self._circle.setFixedSize(t.metric("circle_size"), t.metric("circle_size"))
        self._icon_gap.setFixedHeight(t.metric("icon_gap"))
        self._text_gap.setFixedHeight(t.metric("text_gap"))
        row = self._actions.layout()
        row.setContentsMargins(0, t.metric("action_gap"), 0, 0)
        row.setSpacing(theme.space(2))
        self.update()
