"""ProgressRing: circular progress with the values, accessibility and motion rules of ProgressBar."""
from __future__ import annotations

from collections.abc import Mapping
from math import cos, hypot, tau
from types import MappingProxyType

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from vgforma_ui.components import _style
from vgforma_ui.components.progress import ProgressBar
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ControlTokens, _progress_rail
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot

_STYLE = _style.StyleSchema(
    "ProgressRing", keys=("fill", "rail", "foreground", "diameter", "thickness", "font_size"), states=("disabled",),
)


class ProgressRing(ProgressBar):
    """Circular progress. Use range (0, 0) for busy work, which turns until it is given a value.

    ``show_text`` draws the percentage inside the ring when there is room for it, which in practice means ``lg``.
    ``style`` overrides the look of this ring only, for example ``{"fill": "success", "diameter": 96}``.
    """

    _kind = "progress_ring"

    def __init__(self, parent: QWidget | None = None, *, label: str = "", size: str = "md",
                 show_text: bool = False, style: Mapping[str, object] | None = None) -> None:
        self._overrides = _style.WidgetStyle(_STYLE, style)
        super().__init__(parent, label=label, show_text=show_text, size=size)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def style_overrides(self) -> dict[str, object]:
        """A copy of this ring's own style overrides."""
        return self._overrides.raw()

    def set_style_overrides(self, style: Mapping[str, object] | None) -> None:
        """Replace this ring's own style overrides. ``None`` returns it to the theme."""
        self._overrides.replace(style)
        self._apply_theme(current_theme())
        self.updateGeometry()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        super()._apply_theme(theme)
        if not self._overrides:
            return
        colors, metrics = dict(self._tokens.colors), dict(self._tokens.metrics)
        own = self._overrides.values(theme)
        for key, value in own.items():
            if key in ("diameter", "thickness"):
                metrics.update({f"{key}_{size}": int(value) for size in SIZES})
            elif key == "font_size":
                metrics[key] = int(value)
            else:
                colors[key] = str(value)
        if "fill" in own and "rail" not in own:
            colors["rail"] = _progress_rail(theme, str(own["fill"]))
        for key, value in self._overrides.values(theme, "disabled").items():
            colors[f"disabled_{key}"] = str(value)
        self._tokens = ControlTokens(MappingProxyType(colors), MappingProxyType(metrics))
        self._rail = to_qcolor(colors["rail"])
        self.update()

    def sizeHint(self) -> QSize:
        side = self._tokens.metric(f"diameter_{self._size}")
        return QSize(side, side)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def _arc(self) -> tuple[float, float]:
        """Start and length of the filled arc, in turns clockwise from the top."""
        if self.minimum() == self.maximum() == 0:
            if self._motion.state() != self._motion.State.Running:
                return 0.0, 0.28
            phase = float(self._motion.currentValue())
            # One whole turn per cycle, with the arc growing and shrinking once on the way round.
            length = 0.08 + 0.42 * (1 - cos(phase * tau)) / 2
            return phase + 0.21 - length / 2, length
        return 0.0, self._segment()[1]

    def paintEvent(self, event: QPaintEvent) -> None:
        t = self._tokens
        enabled = self.isEnabled()
        side = min(self.width(), self.height())
        stroke = min(t.metric(f"thickness_{self._size}"), side / 2)
        box = QRectF(0, 0, side - stroke, side - stroke)
        box.moveCenter(QRectF(self.rect()).center())
        start, length = self._arc()
        sign = 1 if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else -1  # Qt angles run anticlockwise
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(self._rail if enabled else to_qcolor(t.color("disabled_rail")), stroke)
            painter.setPen(pen)
            painter.drawEllipse(box)
            if length > 0:
                pen.setColor(to_qcolor(t.color("fill" if enabled else "disabled_fill")))
                pen.setCapStyle(Qt.PenCapStyle.FlatCap if length >= 1 else Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                painter.drawArc(box, round((90 + sign * start * 360) * 16), round(sign * min(length, 1) * 360 * 16))
            text = self.text() if self.isTextVisible() and self.maximum() != self.minimum() else ""
            if text:
                font = QFont(self.font())
                font.setPixelSize(t.metric("font_size"))
                metrics = QFontMetricsF(font)
                inner = side - 2 * stroke
                if hypot(metrics.horizontalAdvance(text), metrics.capHeight()) <= inner:
                    painter.setFont(font)
                    painter.setPen(to_qcolor(t.color("foreground" if enabled else "disabled_foreground")))
                    painter.drawText(QRectF(self.rect()), Qt.AlignmentFlag.AlignCenter, text)
