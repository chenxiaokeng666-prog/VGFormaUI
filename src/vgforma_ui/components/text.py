"""Text and Separator."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QFrame, QLabel, QWidget

from vgforma_ui.components import _style
from vgforma_ui.components._base import check_choice, repolish, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.styles.qss import TEXT_VARIANTS
from vgforma_ui.theme.colors import to_qss
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


@styleable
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
        self._style_id = ""
        self._owned_sheet = ""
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
            self._sync_surface()

    def _sync_surface(self) -> None:
        """Take the text colour of the nearest Card that sets one. Error text keeps its own colour."""
        found = None
        widget = self.parentWidget()
        while widget is not None:
            lookup = getattr(widget, "_text_colors", None)
            if lookup is not None:
                found = lookup(current_theme())
                if found != "inherit":
                    break
            if widget.isWindow():
                break
            widget = widget.parentWidget()
        color = None
        if isinstance(found, tuple):
            color = found[1] if self._variant in ("muted", "caption") else found[0]
        own = self._overrides.values(current_theme()) if self._overrides else {}
        color = own.get("foreground", color)
        rules = []
        if color and self._variant != "error":
            rules.append(f"color: {to_qss(str(color))};")
        if "font_size" in own:
            rules.append(f"font-size: {own['font_size']}px;")
        sheet = ""
        if rules:
            if not self._style_id:
                self._style_id = _style.unique_id()
                self.setProperty("vgf_style_id", self._style_id)
            sheet = f'QLabel[vgf_style_id="{self._style_id}"] {{ {" ".join(rules)} }}'
        # Only replace a style sheet this label wrote itself.
        if sheet != self._owned_sheet and self.styleSheet() == self._owned_sheet:
            self._owned_sheet = sheet
            self.setStyleSheet(sheet)

    def _style_changed(self, theme: ThemeSnapshot) -> None:
        self._sync_surface()

    def showEvent(self, event: QShowEvent) -> None:
        self._sync_surface()
        super().showEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.ParentChange and hasattr(self, "_variant"):
            self._sync_surface()


@styleable
class Separator(QFrame):
    """A themed divider, horizontal by default."""

    def __init__(self, parent: QWidget | None = None, *, vertical: bool = False) -> None:
        super().__init__(parent)
        self._vertical = vertical
        set_props(self, vgf="separator")
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        thickness = control_tokens(self, "separator", theme).metric("thickness")
        if self._vertical:
            self.setFixedWidth(thickness)
        else:
            self.setFixedHeight(thickness)
