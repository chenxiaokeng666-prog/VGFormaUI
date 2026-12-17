"""TextInput: a single-line QLineEdit with sizes, a clear button and an error state."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QIcon, QPalette
from PySide6.QtWidgets import QLineEdit, QWidget

from vgforma_ui.components._base import check_choice, repolish, set_props, themed
from vgforma_ui.components._styleable import styleable, tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot


@styleable
class TextInput(QLineEdit):
    """Single-line text entry. All QLineEdit methods and signals (``text()``, ``textChanged``,
    ``editingFinished``, ``returnPressed``) work unchanged.

    :meth:`set_error` marks the field invalid: a red border **and** the message as the accessible description.
    Show the message as text too, with :class:`FormField`, so the error is never shown by colour alone.
    """

    error_changed = Signal(str)  # "" when cleared

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
        clearable: bool = False,
        prefix: QAction | QIcon | None = None,
        suffix: QAction | QIcon | None = None,
        size: str = "md",
    ) -> None:
        super().__init__(text, parent)
        self._size = check_choice("size", size, SIZES)
        self._error = ""
        self._description = ""
        set_props(self, vgf="input", vgf_size=self._size, invalid="false")
        if placeholder:
            self.setPlaceholderText(placeholder)
        for item, position in ((prefix, QLineEdit.ActionPosition.LeadingPosition),
                               (suffix, QLineEdit.ActionPosition.TrailingPosition)):
            if item is not None:
                self.addAction(item, position)
        self.setClearButtonEnabled(clearable)
        self._apply_theme(themed(self))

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
        if set_props(self, invalid="true" if message else "false"):
            repolish(self)
        self.error_changed.emit(message)

    def set_size(self, size: str) -> None:
        self._size = check_choice("size", size, SIZES)
        if set_props(self, vgf_size=size):
            repolish(self)
        self._apply_theme(current_theme())

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        style = tokens(self, "input", t)
        self.setMinimumHeight(style.metric(f"height_{self._size}"))
        # QSS cannot style placeholder text; the palette role can.
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.PlaceholderText, to_qcolor(style.color("placeholder")))
        self.setPalette(pal)
