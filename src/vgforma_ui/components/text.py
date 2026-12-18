"""Text and Separator."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFont, QShowEvent
from PySide6.QtWidgets import QFrame, QLabel, QWidget

from vgforma_ui.components import _style
from vgforma_ui.components._base import check_choice, repolish, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.styles.qss import TEXT_VARIANTS
from vgforma_ui.theme.colors import to_qss
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_TONES = ("accent", "info", "success", "warning", "danger")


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
        tone: str | None = None,
        wrap: bool = True,
        rich: bool = False,
        selectable: bool = False,
        tabular: bool | None = None,
        line_height: int | None = None,
    ) -> None:
        self._style_id = ""
        self._owned_sheet = ""
        self._tabular = tabular
        self._line_height = line_height
        super().__init__(parent)
        self.setTextFormat(Qt.TextFormat.RichText if rich else Qt.TextFormat.PlainText)
        self.setText(text)
        self._rich = rich
        self._variant = check_choice("variant", variant, TEXT_VARIANTS)
        self._tone = check_choice("tone", tone, _TONES) if tone is not None else None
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

    def tone(self) -> str | None:
        return self._tone

    def set_tone(self, tone: str | None) -> None:
        self._tone = check_choice("tone", tone, _TONES) if tone is not None else None
        self._sync_surface()

    def tabular(self) -> bool | None:
        return self._tabular

    def set_tabular(self, tabular: bool | None) -> None:
        self._tabular = tabular
        self._sync_surface()

    def line_height(self) -> int | None:
        return self._line_height

    def set_line_height(self, percent: int | None) -> None:
        if percent is not None and not 100 <= percent <= 250:
            raise ValueError("line_height must be between 100 and 250")
        self._line_height = percent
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
        if self._tone and self._variant != "error" and "foreground" not in own:
            color = current_theme().color(self._tone)
        color = own.get("foreground", color)
        rules = []
        if color and self._variant != "error":
            rules.append(f"color: {to_qss(str(color))};")
        if "font_size" in own:
            rules.append(f"font-size: {own['font_size']}px;")
        theme = current_theme()
        use_tabular = theme.tabular_numbers if self._tabular is None else self._tabular
        font = self.font()
        tag = getattr(QFont, "Tag", None)
        if tag is not None and hasattr(font, "setFeature"):
            if use_tabular:
                font.setFeature(tag("tnum"), 1)
            elif hasattr(font, "unsetFeature"):
                font.unsetFeature(tag("tnum"))
            self.setFont(font)
        lh = self._line_height if self._line_height is not None else theme.line_height(self._variant)
        if self._rich and lh:
            rules.append(f"line-height: {lh}%;")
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
