"""Theme-aware progress with native QProgressBar values and accessibility."""
from __future__ import annotations

from math import cos, tau

from PySide6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QHideEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QProgressBar, QStyle, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.theme.colors import contrast_ratio, rgba, to_qcolor
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot

_RAIL_SPACE = {"sm": 1, "md": 2, "lg": 3}


def _rail_color(theme: ThemeSnapshot) -> str:
    base = rgba(theme.color("border"))[:3]
    edge = rgba(theme.color("control_border"))[:3]
    for amount in (.55, .35, .15):
        channels = [round(a + (b - a) * amount) for a, b in zip(base, edge, strict=True)]
        candidate = "#{:02x}{:02x}{:02x}".format(*channels)
        if contrast_ratio(theme.color("accent"), candidate) >= 3:
            return candidate
    return theme.color("border")


class ProgressBar(QProgressBar):
    """A rounded track with an optional trailing value. Use range (0, 0) for busy work."""

    def __init__(
        self, parent: QWidget | None = None, *, label: str = "", show_text: bool = False, size: str = "sm",
        value_sample: str = "",
    ) -> None:
        super().__init__(parent)
        self._size = check_choice("size", size, SIZES)
        self._value_sample = value_sample
        set_props(self, vgf="progress", vgf_size=self._size)
        self.setAccessibleName(label or self.tr("Progress"))
        self.setTextVisible(show_text)
        self.setAlignment(Qt.AlignmentFlag.AlignTrailing | Qt.AlignmentFlag.AlignVCenter)
        self._motion = QVariantAnimation(self)
        self._motion.setStartValue(0.0)
        self._motion.setEndValue(1.0)
        self._motion.setLoopCount(-1)
        self._motion.valueChanged.connect(self._repaint)
        self._fill = QVariantAnimation(self)
        self._fill.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fill.valueChanged.connect(self._repaint)
        self._target = 0.0
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._theme = theme
        self._rail = to_qcolor(_rail_color(theme))
        if theme.motion("slow") == 0:
            self._motion.stop()
        else:
            self._motion.setDuration(theme.motion("slow") * 6)
        self._fill.setDuration(theme.motion("normal"))
        if self._fill.duration() == 0:
            self._fill.stop()
        self.update()

    def _repaint(self) -> None:
        self.update()

    def hideEvent(self, event: QHideEvent) -> None:
        self._motion.stop()
        self._fill.stop()
        super().hideEvent(event)

    def _segment(self) -> tuple[float, float]:
        busy = self.minimum() == self.maximum() == 0
        animate = self.isVisible() and self.isEnabled() and self._theme.motion("slow") > 0
        if busy and animate and self._motion.state() != QVariantAnimation.State.Running:
            self._motion.start()
        elif (not busy or not animate) and self._motion.state() == QVariantAnimation.State.Running:
            self._motion.stop()
        if busy:
            self._target = 0.0
            self._fill.stop()
            if not animate:
                return .35, .3
            phase = float(self._motion.currentValue())
            return (1 - cos(phase * tau)) * .35, .3

        minimum, maximum, value = self.minimum(), self.maximum(), self.value()
        if value < minimum:
            target = 0.0
        else:
            target = (value - minimum) / (maximum - minimum) if maximum != minimum else 1.0
        running = self._fill.state() == QVariantAnimation.State.Running
        if target != self._target:
            start = float(self._fill.currentValue()) if running else self._target
            advancing = target > self._target
            self._target = target
            self._fill.stop()
            if animate and self._fill.duration() and advancing:
                self._fill.setStartValue(start)
                self._fill.setEndValue(target)
                self._fill.start()
        elif running and not animate:
            self._fill.stop()
        fraction = float(self._fill.currentValue()) if self._fill.state() == QVariantAnimation.State.Running else target
        return 0.0, fraction

    def paintEvent(self, event: QPaintEvent) -> None:
        offset, fraction = self._segment()
        vertical = self.orientation() == Qt.Orientation.Vertical
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        reverse = self.invertedAppearance()
        with_label = self.isTextVisible()
        busy_label = self.tr("Working…")
        text = self.text() if with_label else ""
        if with_label and self.minimum() == self.maximum() == 0:
            text = busy_label
        theme = self._theme
        length = self.height() if vertical else self.width()
        breadth = self.width() if vertical else self.height()
        thickness = min(breadth, max(1, theme.space(_RAIL_SPACE[self._size])))
        gap = theme.space(2) if with_label else 0
        metrics = self.fontMetrics()
        label_width = 0
        if with_label:
            samples = (busy_label, self.locale().toString(100) + self.locale().percent(), self._value_sample)
            label_width = min(max(metrics.horizontalAdvance(sample) for sample in samples), length // 2)
        track_width = max(0, length - label_width - gap)
        label_first = rtl and not vertical
        track = QRectF(label_width + gap if label_first else 0, (breadth - thickness) / 2, track_width, thickness)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if vertical:
                clockwise = self.textDirection() == QProgressBar.Direction.TopToBottom
                painter.translate(self.width() if clockwise else 0, 0 if clockwise else self.height())
                painter.rotate(90 if clockwise else -90)
                reverse ^= clockwise
            else:
                reverse ^= rtl
            if reverse:
                offset = 1 - offset - fraction
            enabled = self.isEnabled()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._rail if enabled else to_qcolor(theme.color("disabled_bg")))
            radius = min(theme.radius("pill"), thickness / 2, track_width / 2)
            painter.drawRoundedRect(track, radius, radius)
            if fraction > 0 and track_width > 0:
                fill = QRectF(track.x() + track_width * offset, track.y(), track_width * fraction, thickness)
                fill_radius = min(radius, fill.width() / 2)
                painter.setBrush(to_qcolor(theme.color("accent" if enabled else "control_border")))
                painter.drawRoundedRect(fill, fill_radius, fill_radius)
            if text:
                label_rect = QRectF(0 if label_first else length - label_width, 0, label_width, breadth)
                painter.setPen(to_qcolor(theme.color("text" if enabled else "disabled_text")))
                align = QStyle.visualAlignment(self.layoutDirection(), self.alignment())
                painter.drawText(label_rect, align, metrics.elidedText(text, Qt.TextElideMode.ElideRight, label_width))
