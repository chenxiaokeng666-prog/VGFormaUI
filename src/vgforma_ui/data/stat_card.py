"""StatCard and Sparkline: compact metric tile with trend line."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components.badge import Badge
from vgforma_ui.components.card import Card
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_TONES = ("accent", "info", "success", "warning", "danger")


class Sparkline(QWidget):
    """Lightweight inline trend line chart.

        line = Sparkline([12, 18, 14, 24, 30], tone="success")
    """

    def __init__(
        self,
        values: Sequence[float] = (),
        parent: QWidget | None = None,
        *,
        tone: str = "accent",
        fill: bool = True,
    ) -> None:
        super().__init__(parent)
        set_props(self, vgf="sparkline")
        self._tone = check_choice("tone", tone, _TONES)
        self._fill = fill
        self._values = [float(v) for v in values]
        self.setMinimumSize(80, 28)
        self._apply_theme(themed(self))

    def values(self) -> list[float]:
        return list(self._values)

    def set_values(self, values: Sequence[float]) -> None:
        self._values = [float(v) for v in values]
        self.update()

    def _apply_theme(self, _theme: ThemeSnapshot) -> None:
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if len(self._values) < 2:
            return
        w, h = self.width(), self.height()
        pad = 3.0
        lo, hi = min(self._values), max(self._values)
        span = (hi - lo) or 1.0
        step_x = (w - 2 * pad) / (len(self._values) - 1)
        pts = [
            QPointF(pad + i * step_x, h - pad - ((v - lo) / span) * (h - 2 * pad))
            for i, v in enumerate(self._values)
        ]
        line_color = to_qcolor(current_theme().color(self._tone))
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if self._fill:
                area = QPainterPath(QPointF(pts[0].x(), h - pad))
                for p in pts:
                    area.lineTo(p)
                area.lineTo(QPointF(pts[-1].x(), h - pad))
                area.closeSubpath()
                shade = QColor(line_color.red(), line_color.green(), line_color.blue(), 42)
                painter.fillPath(area, shade)
            pen = QPen(line_color, 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for a, b in zip(pts, pts[1:], strict=False):
                painter.drawLine(a, b)


class StatCard(Card):
    """Summary KPI card with title, metric value, optional delta badge and Sparkline."""

    def __init__(
        self,
        title: str,
        value: str,
        parent: QWidget | None = None,
        *,
        delta: str = "",
        tone: str = "neutral",
        trend: Sequence[float] = (),
    ) -> None:
        super().__init__(padding=4, parent=parent)
        self._title = Text(title, variant="muted", parent=self)
        self._value = Text(value, variant="title", parent=self)
        self._badge: Badge | None = Badge(delta, tone=tone, parent=self) if delta else None
        spark_tone = tone if tone in _TONES else "accent"
        self._sparkline: Sparkline | None = Sparkline(trend, self, tone=spark_tone) if trend else None

        body = QWidget(self)
        col = QVBoxLayout(body)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(6)
        col.addWidget(self._title)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addWidget(self._value, 1)
        if self._badge is not None:
            row.addWidget(self._badge)
        col.addLayout(row)
        if self._sparkline is not None:
            col.addWidget(self._sparkline)
        self.add(body)

    def set_value(self, value: str, *, delta: str | None = None, trend: Sequence[float] | None = None) -> None:
        self._value.setText(value)
        if delta is not None and self._badge is not None:
            self._badge.setText(delta)
        if trend is not None and self._sparkline is not None:
            self._sparkline.set_values(trend)
