"""Theme-aware progress with native QProgressBar values and accessibility."""
from __future__ import annotations

from math import cos, tau

from PySide6.QtCore import QEasingCurve, QEvent, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QHideEvent, QPainter, QPaintEvent, QShowEvent
from PySide6.QtWidgets import QProgressBar, QStyle, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot

_TONES = ("accent", "info", "success", "warning", "danger")


@styleable
class ProgressBar(QProgressBar):
    """A rounded track with an optional trailing value. Use range (0, 0) for busy work."""

    _kind = "progress_bar"  # token namespace; ProgressRing reuses everything here but the painting

    def __init__(
        self, parent: QWidget | None = None, *, label: str = "", show_text: bool = False, size: str = "sm",
        value_sample: str = "", tone: str | None = None,
    ) -> None:
        super().__init__(parent)
        self._size = check_choice("size", size, SIZES)
        self._tone = check_choice("tone", tone, _TONES) if tone is not None else None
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
        self._sample = self._progress_state()
        self._sync_timer = QTimer(self)
        self._sync_timer.setSingleShot(True)
        self._sync_timer.timeout.connect(self._sync_motion)
        self.valueChanged.connect(self._sync_motion)
        self._apply_theme(themed(self))

    def tone(self) -> str | None:
        return self._tone

    def set_tone(self, tone: str | None) -> None:
        self._tone = check_choice("tone", tone, _TONES) if tone is not None else None
        self.update()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._tokens = control_tokens(self, self._kind, theme)
        self._rail = to_qcolor(self._tokens.color("rail"))
        self._motion.setDuration(self._tokens.metric("busy_cycle_duration"))
        self._fill.setEasingCurve(getattr(QEasingCurve.Type, theme.easing))
        self._fill.setDuration(self._tokens.metric("fill_duration"))
        self.updateGeometry()
        self._sync_motion()

    def sizeHint(self) -> QSize:
        return self._with_track_thickness(super().sizeHint())

    def minimumSizeHint(self) -> QSize:
        return self._with_track_thickness(super().minimumSizeHint())

    def _with_track_thickness(self, size: QSize) -> QSize:
        thickness = self._tokens.metric(f"thickness_{self._size}")
        if self.orientation() == Qt.Orientation.Vertical:
            size.setWidth(max(size.width(), thickness))
        else:
            size.setHeight(max(size.height(), thickness))
        return size

    def _repaint(self) -> None:
        self.update()

    def setRange(self, minimum: int, maximum: int) -> None:
        super().setRange(minimum, maximum)
        self._sync_motion()

    def setMinimum(self, minimum: int) -> None:
        super().setMinimum(minimum)
        self._sync_motion()

    def setMaximum(self, maximum: int) -> None:
        super().setMaximum(maximum)
        self._sync_motion()

    def reset(self) -> None:
        super().reset()
        self._sync_motion()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._sync_motion()

    def hideEvent(self, event: QHideEvent) -> None:
        self._sync_timer.stop()
        self._motion.stop()
        self._fill.stop()
        super().hideEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange and hasattr(self, "_tokens"):
            self._sync_motion()

    def event(self, event: QEvent) -> bool:
        # Native property and metaobject writes can bypass Python overrides.
        # Defer synchronization until after the paint event in that case.
        if (event.type() == QEvent.Type.Paint and self._progress_state() != self._sample
                and not self._sync_timer.isActive()):
            self._sync_timer.start(0)
        return super().event(event)

    def _progress_state(self) -> tuple[int, int, int]:
        return self.minimum(), self.maximum(), self.value()

    @staticmethod
    def _fraction(sample: tuple[int, int, int]) -> float:
        minimum, maximum, value = sample
        if value < minimum:
            return 0.0
        return (value - minimum) / (maximum - minimum) if maximum != minimum else 1.0

    def _sync_motion(self) -> None:
        self._sample = self._progress_state()
        busy = self._sample[0] == self._sample[1] == 0
        enabled = self.isVisible() and self.isEnabled()
        if busy and enabled and self._motion.duration() > 0:
            if self._motion.state() != QVariantAnimation.State.Running:
                self._motion.start()
        else:
            self._motion.stop()

        running = self._fill.state() == QVariantAnimation.State.Running
        target = 0.0 if busy else self._fraction(self._sample)
        if target != self._target:
            start = float(self._fill.currentValue()) if running else self._target
            advancing = target > self._target
            self._target = target
            self._fill.stop()
            if enabled and self._fill.duration() > 0 and advancing:
                self._fill.setStartValue(start)
                self._fill.setEndValue(target)
                self._fill.start()
        elif running and (not enabled or self._fill.duration() == 0 or busy):
            self._fill.stop()
        self.update()

    def _segment(self) -> tuple[float, float]:
        sample = self._progress_state()
        if sample[0] == sample[1] == 0:
            if self._motion.state() != QVariantAnimation.State.Running:
                return .35, .3
            phase = float(self._motion.currentValue())
            return (1 - cos(phase * tau)) * .35, .3
        if sample == self._sample and self._fill.state() == QVariantAnimation.State.Running:
            return 0.0, float(self._fill.currentValue())
        return 0.0, self._fraction(sample)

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
        theme = self._tokens
        length = self.height() if vertical else self.width()
        breadth = self.width() if vertical else self.height()
        thickness = min(breadth, max(1, theme.metric(f"thickness_{self._size}")))
        gap = theme.metric("label_gap") if with_label else 0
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
            painter.setBrush(self._rail if enabled else to_qcolor(theme.color("disabled_rail")))
            radius = min(theme.metric("radius"), thickness / 2, track_width / 2)
            painter.drawRoundedRect(track, radius, radius)
            if fraction > 0 and track_width > 0:
                fill = QRectF(track.x() + track_width * offset, track.y(), track_width * fraction, thickness)
                fill_radius = min(radius, fill.width() / 2)
                has_override = bool(self._overrides and "fill" in self._overrides.values(current_theme()))
                if enabled and self._tone and not has_override:
                    fill_color = current_theme().color(self._tone)
                else:
                    fill_color = theme.color("fill" if enabled else "disabled_fill")
                painter.setBrush(to_qcolor(fill_color))
                painter.drawRoundedRect(fill, fill_radius, fill_radius)
            if text:
                label_rect = QRectF(0 if label_first else length - label_width, 0, label_width, breadth)
                painter.setPen(to_qcolor(theme.color("foreground" if enabled else "disabled_foreground")))
                align = QStyle.visualAlignment(self.layoutDirection(), self.alignment())
                painter.drawText(label_rect, align, metrics.elidedText(text, Qt.TextElideMode.ElideRight, label_width))
