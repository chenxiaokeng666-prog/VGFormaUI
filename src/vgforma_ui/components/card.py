"""Card and FormField."""
from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtCore import QEasingCurve, QEvent, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QFrame, QVBoxLayout, QWidget

from vgforma_ui.components import _style
from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_STYLE = _style.StyleSchema(
    "Card",
    keys=("background", "foreground", "border", "border_width", "radius", "padding", "gap",
          "shadow", "opacity", "transition"),
    states=("hover", "disabled"),
    resting=("foreground", "shadow", "opacity", "transition"),
    derives={"background": ("foreground",)},
)


def _lerp_color(start: QColor, end: QColor, progress: float) -> str:
    r = round(start.red() + (end.red() - start.red()) * progress)
    g = round(start.green() + (end.green() - start.green()) * progress)
    b = round(start.blue() + (end.blue() - start.blue()) * progress)
    a = round(start.alpha() + (end.alpha() - start.alpha()) * progress)
    return f"#{r:02x}{g:02x}{b:02x}{a:02x}"


class Card(_style.StyledComponent, QFrame):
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
        look: str | None = None,
    ) -> None:
        self._overrides = _style.WidgetStyle(_STYLE, style, look)
        self._style_id = ""
        self._owned_sheet = ""
        self._colors_text = False
        self._anim_target: tuple[str, str] | None = None
        self._anim_from: tuple[QColor, QColor] | None = None
        self._anim_to: tuple[QColor, QColor] | None = None
        self._anim_progress = 1.0
        super().__init__(parent)
        self._transition_anim = QVariantAnimation(self)
        self._transition_anim.setStartValue(0.0)
        self._transition_anim.setEndValue(1.0)
        self._transition_anim.valueChanged.connect(self._on_transition)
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
        self._style_ready = True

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
        self._overrides.refresh(self)
        style = t.control("card")
        own = self._overrides.values(t)
        p = int(own.get("padding", t.space(self._padding)))
        outer = self.layout()
        outer.setContentsMargins(p, p, p, p)
        outer.setSpacing(int(own.get("gap", style.metric("gap"))))
        self._body.setSpacing(int(own.get("gap", style.metric("body_gap"))))
        self._sync_sheet(t)
        effect_vals = own if (self._elevation != "raised" or "shadow" in own) else {**own, "shadow": "sm"}
        skip_opacity = bool(effect_vals.get("shadow") in _style._SHADOW_PRESETS)
        _style.apply_effects(self, effect_vals, t, skip_opacity=skip_opacity)
        self._sync_transition(t)
        # Also runs once after the overrides are cleared, to hand the text back to the theme.
        if self._overrides or self._colors_text:
            self._colors_text = bool(self._overrides)
            for child in self.findChildren(QWidget):
                if isinstance(child, Text):
                    child._sync_surface()
                else:
                    spec = getattr(child, "_vgf_spec", None)
                    if spec is not None and spec.ambient:
                        child._sync_style()

    def _text_colors(self, t: ThemeSnapshot) -> tuple[str, str] | str | None:
        """Main and secondary text colours on this card, "inherit" if it is see-through, None for the theme's."""
        return _style.text_colors_for(self._overrides.values(t), t)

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

    def _on_transition(self, value: object) -> None:
        self._anim_progress = float(value)
        self.update()

    def _resolved_look(self, t: ThemeSnapshot) -> dict[str, object]:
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
        return look

    def _sync_transition(self, t: ThemeSnapshot) -> None:
        if not self._overrides:
            self._transition_anim.stop()
            self._anim_target = None
            return
        duration = int(self._overrides.values(t).get("transition", 0))
        look = self._resolved_look(t)
        bg, border = look["background"], look["border"]
        if not (duration > 0 and t.motion() and isinstance(bg, str) and isinstance(border, str)):
            self._transition_anim.stop()
            self._anim_target = (bg, border) if isinstance(bg, str) and isinstance(border, str) else None
            self._anim_progress = 1.0
            return
        target = (bg, border)
        if target == self._anim_target:
            return
        if self._anim_target is None:
            self._anim_target = target
            self._anim_progress = 1.0
            return
        cur_bg = (
            to_qcolor(_lerp_color(*self._anim_from[:1], self._anim_to[0], self._anim_progress))
            if self._anim_from and self._anim_to and self._anim_progress < 1.0
            else to_qcolor(self._anim_target[0])
        )
        cur_border = (
            to_qcolor(_lerp_color(self._anim_from[1], self._anim_to[1], self._anim_progress))
            if self._anim_from and self._anim_to and self._anim_progress < 1.0
            else to_qcolor(self._anim_target[1])
        )
        self._anim_from = (cur_bg, cur_border)
        self._anim_to = (to_qcolor(bg), to_qcolor(border))
        self._anim_target = target
        self._anim_progress = 0.0
        self._transition_anim.stop()
        self._transition_anim.setEasingCurve(getattr(QEasingCurve.Type, t.easing))
        self._transition_anim.setDuration(duration)
        self._transition_anim.start()

    def event(self, event: QEvent) -> bool:
        result = super().event(event)
        if event.type() in (QEvent.Type.HoverEnter, QEvent.Type.HoverLeave, QEvent.Type.EnabledChange):
            if self._style_ready:
                self._sync_transition(current_theme())
        return result

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._overrides:
            t = current_theme()
            look = self._resolved_look(t)
            bg, border = look["background"], look["border"]
            if (self._anim_from and self._anim_to and self._anim_progress < 1.0
                    and isinstance(bg, str) and isinstance(border, str)):
                bg = _lerp_color(self._anim_from[0], self._anim_to[0], self._anim_progress)
                border = _lerp_color(self._anim_from[1], self._anim_to[1], self._anim_progress)
            with QPainter(self) as painter:
                if "shadow" in look and look["shadow"] in _style._SHADOW_PRESETS and "opacity" in look:
                    painter.setOpacity(float(look["opacity"]))
                _style.paint_surface(painter, QRectF(self.rect()), background=bg,
                                     border=border, border_width=look["border_width"], radius=look["radius"])
        super().paintEvent(event)
        if self._elevation == "raised":
            t = current_theme()
            tokens = t.control("card")
            hi = to_qcolor(tokens.color("highlight"))
            hi.setAlpha(110 if t.mode == "light" else 32)
            bw = int((self._overrides.values(t).get("border_width") if self._overrides else None)
                     or tokens.metric("border_width"))
            r = int((self._overrides.values(t).get("radius") if self._overrides else None)
                    or tokens.metric("radius"))
            inset = bw + 0.5
            top_edge = QRectF(self.rect()).adjusted(max(r * 0.5, inset), inset, -max(r * 0.5, inset), 0)
            with QPainter(self) as painter:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(QPen(hi, 1))
                painter.drawLine(top_edge.topLeft(), top_edge.topRight())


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
