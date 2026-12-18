"""A button that reads as a text link."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QRect, QRectF, QSize, Qt, QUrl
from PySide6.QtGui import (
    QDesktopServices,
    QFont,
    QFontMetrics,
    QHelpEvent,
    QIcon,
    QKeyEvent,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QPushButton, QSizePolicy, QToolTip, QWidget

from vgforma_ui.components._base import check_choice, has_focus_visible, set_props, themed, track_focus_visible
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot

_SIZES = ("sm", "md", "lg")
_UNDERLINES = ("hover", "always")
_SCHEMES = ("http", "https", "mailto")


def _check_url(value: str | QUrl | None) -> QUrl | None:
    if value is None:
        return None
    url = QUrl(value)
    scheme = url.scheme().lower()
    target = url.path() if scheme == "mailto" else url.host()
    if not url.isValid() or scheme not in _SCHEMES or not target:
        raise ValueError(f"url must be an absolute http, https or mailto URL; got {url.toString()!r}")
    return url


@styleable
class LinkButton(QPushButton):
    """A low-emphasis action painted as a link.

    With a ``url``, activating it also opens the address in the user's default app. Use ``underline="always"``
    next to body text, where colour alone would not identify the link.
    """

    def __init__(
        self, text: str, parent: QWidget | None = None, *,
        url: str | QUrl | None = None, icon: str | None = None, size: str = "md", underline: str = "hover",
    ) -> None:
        if not text.strip():
            raise ValueError("text must not be empty: it is the link's label and accessible name")
        check_choice("size", size, _SIZES)
        check_choice("underline", underline, _UNDERLINES)
        checked_url = _check_url(url)
        if icon is not None:
            themed_icon(icon)  # raises for an unknown name, before anything is created
        super().__init__(text, parent)
        self._url = checked_url
        self._icon_name = icon
        self._size = size
        self._underline = underline
        set_props(self, vgf="link-button")
        track_focus_visible(self)
        self.setFlat(True)
        self.setAutoDefault(False)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.clicked.connect(self._open)
        self._sync()
        self._apply_theme(themed(self))

    def url(self) -> QUrl | None:
        return QUrl(self._url) if self._url is not None else None

    def set_url(self, value: str | QUrl | None) -> None:
        url = _check_url(value)
        if url != self._url:
            self._url = url
            self._sync()

    def icon_name(self) -> str | None:
        return self._icon_name

    def set_icon_name(self, name: str | None) -> None:
        if name is not None:
            themed_icon(name)
        if name != self._icon_name:
            self._icon_name = name
            self._relayout()

    def control_size(self) -> str:
        return self._size

    def set_control_size(self, value: str) -> None:
        if check_choice("size", value, _SIZES) != self._size:
            self._size = value
            self._relayout()

    def underline(self) -> str:
        return self._underline

    def set_underline(self, value: str) -> None:
        if check_choice("underline", value, _UNDERLINES) != self._underline:
            self._underline = value
            self.update()

    def _open(self) -> None:
        if self._url is not None:
            QDesktopServices.openUrl(self._url)

    def _sync(self) -> None:
        self.setAccessibleDescription(self._url.toDisplayString() if self._url is not None else "")

    def _relayout(self) -> None:
        self.updateGeometry()
        self.update()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._relayout()

    def _font(self) -> QFont:
        font = QFont(self.font())
        font.setPixelSize(control_tokens(self, "link_button").metric(f"font_size_{self._size}"))
        return font

    def _lead(self) -> int:
        if self._icon_name is None:
            return 0
        t = control_tokens(self, "link_button")
        return t.metric(f"icon_size_{self._size}") + t.metric("gap")

    def _natural(self, text: str) -> QSize:
        t = control_tokens(self, "link_button")
        width = 2 * t.metric("padding") + self._lead() + QFontMetrics(self._font()).horizontalAdvance(text)
        return QSize(width, t.metric(f"height_{self._size}"))

    def sizeHint(self) -> QSize:
        return self._natural(self.text())

    def minimumSizeHint(self) -> QSize:
        hint = self.sizeHint()
        return QSize(min(hint.width(), self._natural("…").width()), hint.height())

    def _room(self) -> int:
        return max(0, self.width() - 2 * control_tokens(self, "link_button").metric("padding") - self._lead())

    def is_elided(self) -> bool:
        return QFontMetrics(self._font()).horizontalAdvance(self.text()) > self._room()

    def event(self, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.ToolTip and not self.toolTip() and isinstance(event, QHelpEvent):
            if self.is_elided():
                QToolTip.showText(event.globalPos(), self.text(), self)
            else:
                QToolTip.hideText()
            return True
        if kind == QEvent.Type.EnabledChange or kind == QEvent.Type.Polish:
            if self.isEnabled():
                self.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                self.unsetCursor()
        return super().event(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and event.modifiers() in (
            Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier,
        ):
            if not event.isAutoRepeat():
                self.click()
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "link_button")
        padding, size = t.metric("padding"), t.metric(f"icon_size_{self._size}")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        enabled = self.isEnabled()
        hovered = enabled and self.underMouse()
        if not enabled:
            role = "disabled_foreground"
        elif self.isDown():
            role = "pressed"
        elif hovered:
            role = "hover"
        else:
            role = "foreground"
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            font = self._font()
            active = enabled and (hovered or self.isDown() or has_focus_visible(self))
            font.setUnderline(self._underline == "always" or active)
            painter.setFont(font)
            room = self._room()
            label = painter.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, room)
            lead = self._lead()
            content = lead + min(room, painter.fontMetrics().horizontalAdvance(label))
            left = self.width() - padding - content if rtl else padding
            if self._icon_name is not None:
                icon = themed_icon(self._icon_name, role=t.color(role))
                x = left + content - size if rtl else left
                icon.paint(painter, QRect(x, (self.height() - size) // 2, size, size),
                           Qt.AlignmentFlag.AlignCenter, QIcon.Mode.Normal)
            painter.setPen(to_qcolor(t.color(role)))
            text_x = left if rtl else left + lead
            painter.drawText(QRect(text_x, 0, content - lead, self.height()),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextDontClip | Qt.TextFlag.TextShowMnemonic,
                             label)
            width = t.metric("focus_width")
            if has_focus_visible(self) and width:
                painter.setPen(QPen(to_qcolor(t.color("focus")), width))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                half = width / 2
                painter.drawRoundedRect(QRectF(self.rect()).adjusted(half, half, -half, -half),
                                        t.metric("radius"), t.metric("radius"))
