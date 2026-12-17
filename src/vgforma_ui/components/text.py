"""Text and Separator."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QWidget

from vgforma_ui.components._base import check_choice, repolish, set_props, themed
from vgforma_ui.styles.qss import TEXT_VARIANTS
from vgforma_ui.theme.tokens import ThemeSnapshot


class Text(QLabel):
    """A label with a semantic text style.

    Variants: ``display``, ``title``, ``heading``, ``body`` (default), ``caption``, ``muted``, ``error``.
    Plain text by default, so untrusted strings are never interpreted as HTML; pass ``rich=True`` to opt in.
    """

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        variant: str = "body",
        wrap: bool = True,
        rich: bool = False,
        selectable: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setTextFormat(Qt.TextFormat.RichText if rich else Qt.TextFormat.PlainText)
        self.setText(text)
        self._variant = check_choice("variant", variant, TEXT_VARIANTS)
        set_props(self, vgf="text", variant=self._variant)
        self.setWordWrap(wrap)
        if selectable:
            self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse
                                         | Qt.TextInteractionFlag.TextSelectableByKeyboard)

    def variant(self) -> str:
        return self._variant

    def set_variant(self, variant: str) -> None:
        self._variant = check_choice("variant", variant, TEXT_VARIANTS)
        if set_props(self, variant=variant):
            repolish(self)


class Separator(QFrame):
    """A themed divider, horizontal by default."""

    def __init__(self, parent: QWidget | None = None, *, vertical: bool = False) -> None:
        super().__init__(parent)
        self._vertical = vertical
        set_props(self, vgf="separator")
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        thickness = theme.control("separator").metric("thickness")
        if self._vertical:
            self.setFixedWidth(thickness)
        else:
            self.setFixedHeight(thickness)
