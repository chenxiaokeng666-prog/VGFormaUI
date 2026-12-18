"""TextArea: multi-line plain text with the TextInput look and an optional character limit."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QPalette, QResizeEvent
from PySide6.QtWidgets import QPlainTextEdit, QWidget

from vgforma_ui.components._base import repolish, set_props, themed
from vgforma_ui.components._styleable import styleable, tokens
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


@styleable
class TextArea(QPlainTextEdit):
    """Multi-line text entry. All QPlainTextEdit methods and signals work unchanged.

        notes = TextArea(placeholder="Anything the workshop should know", max_length=500)
        FormField("Notes", notes)

    ``max_length`` shows a counter. The limit is soft: text is never cut off, so check :meth:`is_over_limit`
    before saving.
    """

    error_changed = Signal(str)  # "" when cleared
    over_limit_changed = Signal(bool)

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
        rows: int = 4,
        max_length: int | None = None,
    ) -> None:
        self._rows = _check_count("rows", rows)
        self._max = None if max_length is None else _check_count("max_length", max_length)
        super().__init__(parent)
        self._error = ""
        self._description = ""
        self._over = False
        set_props(self, vgf="input", invalid="false")
        self.setTabChangesFocus(True)
        if placeholder:
            self.setPlaceholderText(placeholder)
        self._counter = Text(variant="caption", wrap=False)
        self._counter.setParent(self)
        self._counter.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._counter.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._counter.setVisible(self._max is not None)
        if text:
            self.setPlainText(text)
        self.textChanged.connect(self._count)
        self._apply_theme(themed(self))
        self._count(announce=False)

    def error(self) -> str:
        return self._error

    def set_error(self, message: str | None) -> None:
        message = message or ""
        if message == self._error:
            return
        if not self._error:
            self._description = self.accessibleDescription()
        self._error = message
        self.setAccessibleDescription(message or self._description)
        self._sync_invalid()
        self.error_changed.emit(message)

    def is_read_only(self) -> bool:
        return self.isReadOnly()

    def set_read_only(self, read_only: bool) -> None:
        self.setReadOnly(bool(read_only))

    def rows(self) -> int:
        return self._rows

    def set_rows(self, rows: int) -> None:
        self._rows = _check_count("rows", rows)
        self._apply_theme(current_theme())

    def max_length(self) -> int | None:
        return self._max

    def set_max_length(self, value: int | None) -> None:
        self._max = None if value is None else _check_count("max_length", value)
        self._counter.setVisible(self._max is not None)
        self._count()
        self._apply_theme(current_theme())

    def is_over_limit(self) -> bool:
        return self._over

    def _count(self, *, announce: bool = True) -> None:
        over = False
        if self._max is not None:
            length = len(self.toPlainText())
            over = length > self._max
            if over:
                text = self.tr("{} over the limit").format(length - self._max)
            else:
                text = self.tr("{} / {}").format(length, self._max)
            self._counter.setText(text)
        self._counter.set_variant("error" if over else "caption")
        if over == self._over:
            return
        self._over = over
        self._sync_invalid()
        if over and announce:
            event = QAccessibleAnnouncementEvent(self, self._counter.text())
            event.setPoliteness(QAccessible.AnnouncementPoliteness.Polite)
            QAccessible.updateAccessibility(event)
        self.over_limit_changed.emit(over)

    def _sync_invalid(self) -> None:
        if set_props(self, invalid="true" if self._error or self._over else "false"):
            repolish(self)

    def _strip(self) -> int:
        return 0 if self._max is None else self._counter.sizeHint().height()

    def _natural_height(self) -> int:
        t = tokens(self, "input")
        text = self._rows * self.fontMetrics().lineSpacing() + 2 * round(self.document().documentMargin())
        return text + 2 * (t.metric("padding") // 2 + t.metric("border_width")) + self._strip()

    def sizeHint(self) -> QSize:
        return QSize(super().sizeHint().width(), self._natural_height())

    def minimumSizeHint(self) -> QSize:
        return QSize(super().minimumSizeHint().width(), self._natural_height())

    def _place_counter(self) -> None:
        t = tokens(self, "input")
        strip, edge = self._strip(), t.metric("focus_width")
        self.setViewportMargins(0, 0, 0, strip)
        inset = t.metric("padding")
        self._counter.setGeometry(inset, self.height() - strip - edge, max(0, self.width() - 2 * inset), strip)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        style = tokens(self, "input", theme)
        self.ensurePolished()
        self._place_counter()
        self.updateGeometry()
        # QSS cannot style placeholder text; the palette role can.
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, to_qcolor(style.color("placeholder")))
        self.setPalette(palette)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._place_counter()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange) and hasattr(self, "_counter"):
            self.updateGeometry()


def _check_count(name: str, value: int) -> int:
    if type(value) is not int:
        raise TypeError(f"{name} must be a whole number")
    if value < 1:
        raise ValueError(f"{name} must be at least 1; got {value}")
    return value
