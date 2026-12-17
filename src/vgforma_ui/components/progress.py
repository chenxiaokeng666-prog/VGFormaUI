"""Theme-aware progress with native QProgressBar values and accessibility."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QHideEvent, QPainter, QPainterPath, QPaintEvent
from PySide6.QtWidgets import QProgressBar, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot


class ProgressBar(QProgressBar):
    """Use the native range and value API, with range (0, 0) for unknown progress."""

    def __init__(self, parent: QWidget | None = None, *, label: str = "", show_text: bool = False) -> None:
        super().__init__(parent)
        set_props(self, vgf="progress")
        self.setAccessibleName(label or self.tr("Progress"))
        self.setTextVisible(show_text)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._motion = QVariantAnimation(self)
        self._motion.setStartValue(0.0)
        self._motion.setEndValue(1.0)
        self._motion.setLoopCount(-1)
        self._motion.valueChanged.connect(self._repaint)
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._theme = theme
        if theme.motion("slow") == 0:
            self._motion.stop()
        else:
            self._motion.setDuration(theme.motion("slow") * 6)
        self.update()

    def _repaint(self) -> None:
        self.update()

    def hideEvent(self, event: QHideEvent) -> None:
        self._motion.stop()
        super().hideEvent(event)

    def _segment(self) -> tuple[float, float]:
        busy = self.minimum() == self.maximum() == 0
        animate = busy and self.isVisible() and self.isEnabled() and self._theme.motion("slow") > 0
        if animate and self._motion.state() != QVariantAnimation.State.Running:
            self._motion.start()
        elif not animate and self._motion.state() == QVariantAnimation.State.Running:
            self._motion.stop()
        if busy:
            if not animate:
                return .35, .3
            phase = float(self._motion.currentValue())
            return (1 - abs(2 * phase - 1)) * .7, .3
        minimum, maximum, value = self.minimum(), self.maximum(), self.value()
        if value < minimum:
            return 0.0, 0.0
        return 0.0, (value - minimum) / (maximum - minimum) if maximum != minimum else 1.0

    def paintEvent(self, event: QPaintEvent) -> None:
        offset, fraction = self._segment()
        vertical = self.orientation() == Qt.Orientation.Vertical
        reverse = self.invertedAppearance()
        text = self.text() if self.isTextVisible() else ""
        theme = self._theme
        length = self.height() if vertical else self.width()
        breadth = self.width() if vertical else self.height()
        thickness = min(breadth, max(1, theme.space(2), self.fontMetrics().height() if text else 0))
        track = QRectF(0, (breadth - thickness) / 2, length, thickness)
        track_radius = min(theme.radius("pill"), thickness / 2)
        path = QPainterPath()
        path.addRoundedRect(track, track_radius, track_radius)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if vertical:
                clockwise = self.textDirection() == QProgressBar.Direction.TopToBottom
                painter.translate(self.width() if clockwise else 0, 0 if clockwise else self.height())
                painter.rotate(90 if clockwise else -90)
                reverse ^= clockwise
            else:
                reverse ^= self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            if reverse:
                offset = 1 - offset - fraction
            fill = QRectF(length * offset, track.y(), length * fraction, thickness)
            enabled = self.isEnabled()
            painter.fillPath(path, to_qcolor(theme.color("elevated" if enabled else "disabled_bg")))
            painter.setClipPath(path)
            if text:
                painter.setPen(to_qcolor(theme.color("text" if enabled else "disabled_text")))
                painter.drawText(track, self.alignment() or Qt.AlignmentFlag.AlignCenter, text)
            if fill.width() > 0:
                painter.fillRect(fill, to_qcolor(theme.color("accent" if enabled else "control_border")))
                if text:
                    painter.setClipRect(fill, Qt.ClipOperation.IntersectClip)
                    painter.setPen(to_qcolor(theme.color("accent_text" if enabled else "surface")))
                    painter.drawText(track, self.alignment() or Qt.AlignmentFlag.AlignCenter, text)
