"""HeroSurface: the gradient panel of a start screen, with a headline and one accent word."""
from __future__ import annotations

from html import escape

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainter, QPainterPath, QPaintEvent, QPen, QRadialGradient
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.components._styleable import styleable, tokens
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot

# Centre x, centre y and radius of each glow, as fractions of the surface, and its share of the glow opacity.
_GLOWS = ((0.5, 0.16, 0.52, 1.0), (0.9, 0.74, 0.38, 0.55), (0.1, 0.8, 0.34, 0.45))


@styleable
class HeroSurface(QFrame):
    """A start-screen panel.

        HeroSurface(search_box, title="Search your designs", accent="designs")

    ``accent`` is the part of ``title`` drawn in the accent colour. Both are plain text.
    """

    def __init__(
        self,
        *body: QWidget,
        parent: QWidget | None = None,
        title: str = "",
        accent: str = "",
        content_width: int = 760,
    ) -> None:
        _check_accent(title, accent)
        if type(content_width) is not int or content_width < 1:
            raise ValueError(f"content_width must be a whole number of at least 1; got {content_width!r}")
        super().__init__(parent)
        self._text, self._accent = title, accent
        set_props(self, vgf="hero")

        self._title = Text(variant="display", rich=True)
        self._title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        column = QWidget()
        column.setMaximumWidth(content_width)
        self._column = QVBoxLayout(column)
        self._column.setContentsMargins(0, 0, 0, 0)
        self._column.addWidget(self._title)

        across = QHBoxLayout()
        across.addStretch(1)
        across.addWidget(column, 100)
        across.addStretch(1)
        outer = QVBoxLayout(self)
        outer.addStretch(4)
        outer.addLayout(across)
        outer.addStretch(5)  # a little more room below, so the content sits at the optical centre

        for widget in body:
            self.add(widget)
        self._apply_theme(themed(self))

    def add(self, widget: QWidget) -> None:
        """Append a widget under the title."""
        self._column.addWidget(widget)

    def title(self) -> str:
        return self._text

    def accent(self) -> str:
        return self._accent

    def set_title(self, text: str, accent: str = "") -> None:
        _check_accent(text, accent)
        self._text, self._accent = text, accent
        self._render()

    def _render(self) -> None:
        html = escape(self._text)
        if self._accent:
            before, _, after = self._text.partition(self._accent)
            color = to_qcolor(tokens(self, "hero_surface").color("accent_text")).name()
            html = f'{escape(before)}<span style="color:{color}">{escape(self._accent)}</span>{escape(after)}'
        self._title.setText(html)
        self._title.setAccessibleName(self._text)
        self._title.setVisible(bool(self._text))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = tokens(self, "hero_surface", theme)
        pad = t.metric("padding")
        self.layout().setContentsMargins(pad, pad, pad, pad)
        self._column.setSpacing(t.metric("gap"))
        self._render()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = tokens(self, "hero_surface")
        width = t.metric("border_width")
        box = QRectF(self.rect()).adjusted(width / 2, width / 2, -width / 2, -width / 2)
        radius = min(t.metric("radius"), box.height() / 2, box.width() / 2)
        shape = QPainterPath()
        shape.addRoundedRect(box, radius, radius)
        base = QLinearGradient(0, 0, 0, box.height())
        base.setColorAt(0.0, to_qcolor(t.color("background")))
        base.setColorAt(1.0, to_qcolor(t.color("background_end")))
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.fillPath(shape, base)
            opacity = t.metric("glow_opacity") / 100
            if opacity:
                painter.save()
                painter.setClipPath(shape)
                longest = max(box.width(), box.height())
                for x, y, size, share in _GLOWS:
                    glow = QRadialGradient(QPointF(box.width() * x, box.height() * y), longest * size)
                    color = to_qcolor(t.color("glow"))
                    color.setAlphaF(opacity * share)
                    glow.setColorAt(0.0, color)
                    color.setAlphaF(0.0)
                    glow.setColorAt(1.0, color)
                    painter.fillRect(box, glow)
                painter.restore()
            if width:
                painter.setPen(QPen(to_qcolor(t.color("border")), width))
                painter.drawPath(shape)


def _check_accent(title: str, accent: str) -> None:
    if accent and accent not in title:
        raise ValueError(f"accent {accent!r} does not occur in the title {title!r}")
