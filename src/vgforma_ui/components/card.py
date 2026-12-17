"""Card and FormField."""
from __future__ import annotations

from PySide6.QtWidgets import QFrame, QVBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components.text import Text
from vgforma_ui.theme.tokens import ThemeSnapshot


class Card(QFrame):
    """A surface with optional header and footer.

        Card(Text("Body"), header="Storage", footer=Row(Spacer(), Button("Save")))

    ``header`` may be a string (shown as a heading) or a widget.
    """

    def __init__(
        self,
        *body: QWidget,
        header: str | QWidget | None = None,
        footer: QWidget | None = None,
        padding: int = 4,
        elevation: str = "flat",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        check_choice("elevation", elevation, ("flat", "raised"))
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
        p = t.space(self._padding)
        outer = self.layout()
        outer.setContentsMargins(p, p, p, p)
        style = t.control("card")
        outer.setSpacing(style.metric("gap"))
        self._body.setSpacing(style.metric("body_gap"))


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
