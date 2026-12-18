"""A themed status bar and the icon-and-text items shown in it."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QRect, QSize, Qt, QUrl
from PySide6.QtGui import QFont, QFontMetrics, QHelpEvent, QIcon, QPainter, QPaintEvent
from PySide6.QtWidgets import QLabel, QSizePolicy, QStatusBar, QToolTip, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.components.link_button import LinkButton
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_TONE_ICONS = {
    "neutral": None, "info": "info", "success": "success", "warning": "warning", "danger": "error", "busy": "refresh",
}


def _font(widget: QWidget) -> QFont:
    font = QFont(widget.font())
    font.setPixelSize(control_tokens(widget, "status_bar").metric("font_size"))
    return font


class StatusItem(QLabel):
    """One line of status text with an optional icon.

    ``tone`` picks the icon and its colour. ``reserve`` is a sample of the longest usual text: the item is never
    narrower than it, so a changing count does not move its neighbours.
    """

    def __init__(
        self, text: str = "", parent: QWidget | None = None, *,
        tone: str = "neutral", icon: str | None = None, reserve: str = "",
    ) -> None:
        check_choice("tone", tone, _TONE_ICONS)
        if icon is not None:
            themed_icon(icon)  # raises for an unknown name, before anything is created
        super().__init__(parent)
        self._tone = tone
        self._icon_name = icon
        self._reserve = reserve
        self._icon = QIcon()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setText(text)
        set_props(self, vgf="status-item")
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._refresh()
        self._apply_theme(themed(self))

    def tone(self) -> str:
        return self._tone

    def set_tone(self, value: str) -> None:
        if check_choice("tone", value, _TONE_ICONS) != self._tone:
            self._tone = value
            self._refresh()

    def icon_name(self) -> str | None:
        return self._icon_name

    def set_icon_name(self, name: str | None) -> None:
        if name is not None:
            themed_icon(name)
        if name != self._icon_name:
            self._icon_name = name
            self._refresh()

    def reserved_text(self) -> str:
        return self._reserve

    def set_reserved_text(self, sample: str) -> None:
        if sample != self._reserve:
            self._reserve = sample
            self.updateGeometry()

    def _refresh(self) -> None:
        name = self._icon_name or _TONE_ICONS[self._tone]
        role = "icon" if self._tone == "neutral" else self._tone
        self._icon = themed_icon(name, role=f"status_bar.{role}") if name else QIcon()
        spoken = {
            "neutral": "", "info": self.tr("Information"), "success": self.tr("Success"),
            "warning": self.tr("Warning"), "danger": self.tr("Error"), "busy": self.tr("In progress"),
        }
        self.setAccessibleDescription(spoken[self._tone])
        self.updateGeometry()
        self.update()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.updateGeometry()
        self.update()

    def _lead(self) -> int:
        if self._icon.isNull():
            return 0
        t = control_tokens(self, "status_bar")
        return t.metric("icon_size") + (t.metric("gap") if self.text() else 0)

    def _natural(self, text: str) -> QSize:
        t = control_tokens(self, "status_bar")
        metrics = QFontMetrics(_font(self))
        width = 2 * t.metric("padding") + self._lead() + metrics.horizontalAdvance(text)
        return QSize(width, max(metrics.height(), t.metric("icon_size")))

    def sizeHint(self) -> QSize:
        hint = self._natural(self.text())
        if self._reserve:
            hint.setWidth(max(hint.width(), self._natural(self._reserve).width()))
        return hint

    def minimumSizeHint(self) -> QSize:
        hint = self.sizeHint()
        return QSize(min(hint.width(), self._natural("…" if self.text() else "").width()), hint.height())

    def _room(self) -> int:
        padding = control_tokens(self, "status_bar").metric("padding")
        return max(0, self.width() - 2 * padding - self._lead())

    def is_elided(self) -> bool:
        return QFontMetrics(_font(self)).horizontalAdvance(self.text()) > self._room()

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and not self.toolTip() and isinstance(event, QHelpEvent):
            if self.is_elided():
                QToolTip.showText(event.globalPos(), self.text(), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "status_bar")
        padding, size = t.metric("padding"), t.metric("icon_size")
        direction = self.layoutDirection()
        rtl = direction == Qt.LayoutDirection.RightToLeft
        with QPainter(self) as painter:
            painter.setFont(_font(self))
            metrics = painter.fontMetrics()
            room = self._room()
            label = metrics.elidedText(self.text(), Qt.TextElideMode.ElideRight, room)
            if not self._icon.isNull():
                x = self.width() - padding - size if rtl else padding
                mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
                name = self._icon_name or _TONE_ICONS[self._tone]
                if name and self._tone == "neutral":
                    if not self.isEnabled():
                        color = t.color("disabled_foreground")
                    elif t.color("foreground") != current_theme().control("status_bar").color("foreground"):
                        color = t.color("foreground")
                    else:
                        color = t.color("icon")
                    themed_icon(name, role=color).paint(painter, QRect(x, (self.height() - size) // 2, size, size))
                else:
                    self._icon.paint(painter, QRect(x, (self.height() - size) // 2, size, size),
                                     Qt.AlignmentFlag.AlignCenter, mode)
            start = padding if rtl else padding + self._lead()
            painter.setPen(to_qcolor(t.color("foreground" if self.isEnabled() else "disabled_foreground")))
            align = Qt.AlignmentFlag.AlignRight if rtl else Qt.AlignmentFlag.AlignLeft
            painter.drawText(QRect(start, 0, room, self.height()),
                             align | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter, label)


@styleable
class StatusBar(QStatusBar):
    """A ``QStatusBar`` painted from theme tokens.

    Leading widgets give way to ``showMessage()``, as in Qt; trailing (permanent) widgets stay.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._trailing: list[QWidget] = []
        set_props(self, vgf="status-bar")
        self.setSizeGripEnabled(False)
        self.messageChanged.connect(lambda _text: self.update())
        self._apply_theme(themed(self))

    def add_item(
        self, text: str = "", *, side: str = "start",
        tone: str = "neutral", icon: str | None = None, reserve: str = "",
    ) -> StatusItem:
        """Create a ``StatusItem``, add it to one side and return it."""
        check_choice("side", side, ("start", "end"))
        item = StatusItem(text, tone=tone, icon=icon, reserve=reserve)
        if side == "end":
            self.addPermanentWidget(item)
        else:
            self.addWidget(item)
        return item

    def add_link(
        self, text: str, *, side: str = "start", url: str | QUrl | None = None, icon: str | None = None,
    ) -> LinkButton:
        """Create a small ``LinkButton``, add it to one side and return it."""
        check_choice("side", side, ("start", "end"))
        link = LinkButton(text, url=url, icon=icon, size="sm")
        if side == "end":
            self.addPermanentWidget(link)
        else:
            self.addWidget(link)
        return link

    def addPermanentWidget(self, widget: QWidget, stretch: int = 0) -> None:
        self._trailing.append(widget)
        super().addPermanentWidget(widget, stretch)

    def insertPermanentWidget(self, index: int, widget: QWidget, stretch: int = 0) -> int:
        self._trailing.append(widget)
        return super().insertPermanentWidget(index, widget, stretch)

    def removeWidget(self, widget: QWidget) -> None:
        self._trailing = [w for w in self._trailing if w is not widget]
        super().removeWidget(widget)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.setMinimumHeight(control_tokens(self, "status_bar", theme).metric("height"))
        self.update()

    def _message_rect(self) -> QRect:
        t = control_tokens(self, "status_bar")
        inset = 2 * t.metric("padding")
        left, right = inset, self.width() - inset
        self._trailing = [w for w in self._trailing if isValid(w) and w.parent() is self]
        for widget in self._trailing:
            if not widget.isVisible():
                continue
            if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
                left = max(left, widget.geometry().right() + 1 + inset)
            else:
                right = min(right, widget.geometry().left() - inset)
        return QRect(left, 0, max(0, right - left), self.height())

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "status_bar")
        border = t.metric("border_width")
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), to_qcolor(t.color("background")))
            if border:
                painter.fillRect(QRect(0, 0, self.width(), border), to_qcolor(t.color("border")))
            message = self.currentMessage()
            if message:
                rect = self._message_rect()
                painter.setFont(_font(self))
                painter.setPen(to_qcolor(t.color("message")))
                text = painter.fontMetrics().elidedText(message, Qt.TextElideMode.ElideRight, rect.width())
                align = Qt.AlignmentFlag.AlignRight if self.layoutDirection() == Qt.LayoutDirection.RightToLeft \
                    else Qt.AlignmentFlag.AlignLeft
                painter.drawText(rect, align | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter, text)
