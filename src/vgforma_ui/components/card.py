"""Card and FormField."""
from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtWidgets import QFrame, QVBoxLayout, QWidget

from vgforma_ui.components import _style
from vgforma_ui.components._base import check_choice, repolish, set_props, themed
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import rgba
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_STYLE = _style.StyleSchema(
    "Card", keys=("background", "foreground", "border", "border_width", "radius", "padding", "gap"),
    states=("hover", "disabled"), resting=("foreground",),
)


class Card(QFrame):
    """A surface with optional header and footer.

        Card(Text("Body"), header="Storage", footer=Row(Spacer(), Button("Save")))

    ``header`` may be a string (shown as a heading) or a widget. ``style`` overrides the look of this card only,
    for example ``{"background": "accent/10", "border": "accent", "radius": 20}``. ``Text`` inside the card takes its
    ``foreground``, or a readable colour when only a ``background`` is given that the theme's text cannot be read on.
    """

    def __init__(
        self,
        *body: QWidget,
        header: str | QWidget | None = None,
        footer: QWidget | None = None,
        padding: int = 4,
        elevation: str = "flat",
        parent: QWidget | None = None,
        style: Mapping[str, object] | None = None,
    ) -> None:
        self._overrides = _style.WidgetStyle(_STYLE, style)
        self._style_id = ""
        self._owned_sheet = ""
        self._colors_text = False
        super().__init__(parent)
        check_choice("elevation", elevation, ("flat", "raised"))
        self._elevation = elevation
        set_props(self, vgf="card", vgf_elevation=elevation)
        self._padding = padding
        self._header: QWidget | None = None
        self._footer: QWidget | None = None
        outer = QVBoxLayout(self)
        self._body = QVBoxLayout()
        outer.addLayout(self._body, 1)
        self._apply_theme(themed(self))
        if header is not None:
            self.set_header(header)
        for widget in body:
            self.add(widget)
        if footer is not None:
            self.set_footer(footer)

    def style_overrides(self) -> dict[str, object]:
        """A copy of this card's own style overrides."""
        return self._overrides.raw()

    def set_style_overrides(self, style: Mapping[str, object] | None) -> None:
        """Replace this card's own style overrides. ``None`` returns it to the theme."""
        self._overrides.replace(style)
        self._apply_theme(current_theme())
        repolish(self)
        self.update()

    def add(self, widget: QWidget, stretch: int = 0) -> None:
        """Append a widget to the body."""
        self._body.addWidget(widget, stretch)

    def body_layout(self) -> QVBoxLayout:
        return self._body

    def header(self) -> QWidget | None:
        return self._header

    def set_header(self, header: str | QWidget) -> None:
        widget = Text(header, variant="heading") if isinstance(header, str) else header
        if self._header is not None:
            self._header.deleteLater()
        self._header = widget
        self.layout().insertWidget(0, widget)

    def set_footer(self, footer: QWidget) -> None:
        if self._footer is not None:
            self._footer.deleteLater()
        self._footer = footer
        self.layout().addWidget(footer)

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        style = t.control("card")
        own = self._overrides.values(t)
        p = int(own.get("padding", t.space(self._padding)))
        outer = self.layout()
        outer.setContentsMargins(p, p, p, p)
        outer.setSpacing(int(own.get("gap", style.metric("gap"))))
        self._body.setSpacing(int(own.get("gap", style.metric("body_gap"))))
        self._sync_sheet(t)
        # Also runs once after the overrides are cleared, to hand the text back to the theme.
        if self._overrides or self._colors_text:
            self._colors_text = bool(self._overrides)
            for text in self.findChildren(Text):
                text._sync_surface()

    def _text_colors(self, t: ThemeSnapshot) -> tuple[str, str] | str | None:
        """Main and secondary text colours on this card, "inherit" if it is see-through, None for the theme's."""
        own = self._overrides.values(t)
        background = own.get("background")
        main = own.get("foreground")
        if main is None:
            if background is None:
                return None
            if not rgba(str(background))[3]:
                return "inherit"
            main = _style.readable_on(str(background), t)
            if main == t.color("text"):
                return None
        r, g, b, alpha = rgba(str(main))
        full = f"#{r:02x}{g:02x}{b:02x}"
        return str(main), f"{full}{round(alpha * 0.78):02x}"

    def _sync_sheet(self, t: ThemeSnapshot) -> None:
        sheet = ""
        if self._overrides:
            if not self._style_id:
                self._style_id = _style.unique_id()
                self.setProperty("vgf_style_id", self._style_id)
            self.setAttribute(Qt.WidgetAttribute.WA_Hover)
            width = int(self._overrides.values(t).get("border_width", t.control("card").metric("border_width")))
            # The card paints its own surface. The sheet only reserves the border, and only for this card:
            # an unscoped selector would reach cards nested inside it.
            sheet = (f'QFrame[vgf_style_id="{self._style_id}"] {{ background: transparent; border-radius: 0px; '
                     f"border: {width}px solid transparent; }}")
        # Only replace a style sheet this card wrote itself.
        if sheet != self._owned_sheet and self.styleSheet() == self._owned_sheet:
            self._owned_sheet = sheet
            self.setStyleSheet(sheet)

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._overrides:
            t = current_theme()
            tokens = t.control("card")
            key = "raised" if self._elevation == "raised" else "background"
            look: dict[str, object] = {
                "background": tokens.fills.get(key) or tokens.color(key), "border": tokens.color("border"),
                "radius": tokens.metric("radius"), "border_width": tokens.metric("border_width"),
            }
            look.update(self._overrides.values(t))
            if not self.isEnabled():
                look.update(self._overrides.values(t, "disabled"))
            elif self.underMouse():
                look.update(self._overrides.values(t, "hover"))
            with QPainter(self) as painter:
                _style.paint_surface(painter, QRectF(self.rect()), background=look["background"],
                                     border=look["border"], border_width=look["border_width"], radius=look["radius"])
        super().paintEvent(event)


class FormField(QWidget):
    """Label + control + help / error line.

    The message line always keeps its height, so showing an error never pushes the form down. Errors are shown as
    text (not colour alone) and passed to the control's accessible description.
    """

    def __init__(
        self,
        label: str,
        control: QWidget,
        *,
        help: str = "",
        required: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._help = help
        self._error = ""
        self.control = control
        self.label = Text(f"{label} *" if required else label, variant="body", wrap=False)
        self.label.setBuddy(control)
        if not control.accessibleName():
            control.setAccessibleName(label)
        if help and not control.accessibleDescription():
            control.setAccessibleDescription(help)
        self.message = Text(help, variant="caption")
        self.message.setAccessibleName(self.tr("{} help").format(label))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.label)
        lay.addWidget(control)
        lay.addWidget(self.message)
        self._apply_theme(themed(self))

    def error(self) -> str:
        return self._error

    def set_error(self, message: str | None) -> None:
        self._error = message or ""
        setter = getattr(self.control, "set_error", None)
        if callable(setter):
            setter(self._error)
        else:
            self.control.setAccessibleDescription(self._error or self._help)
        self.message.setText(self._error or self._help)
        self.message.set_variant("error" if self._error else "caption")

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        self.layout().setSpacing(t.space(1))
        # Reserve one caption line so a message appearing later does not shift the layout.
        self.message.setMinimumHeight(round(t.font_size("sm") * 1.5))
