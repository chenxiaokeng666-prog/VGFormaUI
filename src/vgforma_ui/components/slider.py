"""A native slider with a themed track, value feedback and completed-edit signal."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QFocusEvent, QKeyEvent, QMouseEvent, QPainter, QPaintEvent, QPen, QWheelEvent
from PySide6.QtWidgets import QSlider, QStyle, QStyleOptionSlider, QToolTip, QWidget

from vgforma_ui.components._base import has_focus_visible, set_props, themed, track_focus_visible
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ControlTokens
from vgforma_ui.theme.tokens import ThemeSnapshot


@styleable
class Slider(QSlider):
    """Use sliderMoved for drag previews and value_committed for completed user edits."""

    value_committed = Signal(int)

    def __init__(
        self, label: str, parent: QWidget | None = None, *,
        minimum: int = 0, maximum: int = 100, value: int = 0,
        orientation: Qt.Orientation = Qt.Orientation.Horizontal,
        suffix: str = "", show_tooltip: bool = True,
    ) -> None:
        if not label.strip():
            raise ValueError("Slider requires an accessible label")
        if maximum < minimum:
            raise ValueError("maximum must be at least minimum")
        super().__init__(orientation, parent)
        set_props(self, vgf="slider")
        self.setAccessibleName(label)
        self.setRange(minimum, maximum)
        self.setValue(value)
        self.suffix = suffix
        self.show_tooltip = show_tooltip
        self._mouse_start: int | None = None
        self._key_start: int | None = None
        track_focus_visible(self)
        self.sliderMoved.connect(self._show_value)
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:
        size = super().sizeHint()
        height = control_tokens(self, "slider").metric("height")
        if self.orientation() == Qt.Orientation.Horizontal:
            size.setHeight(max(height, size.height()))
        else:
            size.setWidth(max(height, size.width()))
        return size

    def initStyleOption(self, option: QStyleOptionSlider) -> None:
        # The style decides where the groove sits from the tick setting, and pins it to one edge unless there are
        # ticks on both sides. Qt hit-tests with this same option, so this centres painting and the mouse together.
        # Ticks are painted by this class from tickPosition(), which is unaffected.
        super().initStyleOption(option)
        option.tickPosition = QSlider.TickPosition.TicksBothSides

    def _handle(self, opt: QStyleOptionSlider) -> QRect:
        return self.style().subControlRect(QStyle.ComplexControl.CC_Slider, opt,
                                           QStyle.SubControl.SC_SliderHandle, self)

    def _show_value(self, value: int) -> None:
        if self.show_tooltip and self.isVisible():
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            opt.sliderPosition = value
            pos = self._handle(opt).center()
            QToolTip.showText(self.mapToGlobal(pos), f"{value}{self.suffix}", self)

    def _finish(self, start: int | None) -> None:
        if start is not None and start != self.value():
            self.value_committed.emit(self.value())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self._mouse_start = self.value()
        super().mousePressEvent(event)
        if self.isSliderDown():
            self._show_value(self.sliderPosition())

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        dragging = self.isSliderDown()
        super().mouseReleaseEvent(event)
        if dragging and self.show_tooltip:
            QToolTip.hideText()
        start, self._mouse_start = self._mouse_start, None
        self._finish(start)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        before = self.value()
        super().keyPressEvent(event)
        if before != self.value():
            if self._key_start is None:
                self._key_start = before
            self._show_value(self.value())

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        super().keyReleaseEvent(event)
        if not event.isAutoRepeat():
            start, self._key_start = self._key_start, None
            self._finish(start)

    def focusOutEvent(self, event: QFocusEvent) -> None:
        start, self._key_start = self._key_start, None
        super().focusOutEvent(event)
        self._finish(start)

    def wheelEvent(self, event: QWheelEvent) -> None:
        before = self.value()
        super().wheelEvent(event)
        self._finish(before)

    def _paint_ticks(self, painter: QPainter, start: QPointF, end: QPointF, t: ControlTokens) -> None:
        span = self.maximum() - self.minimum()
        if not span or not (width := t.metric("tick_width")):
            return
        horizontal = self.orientation() == Qt.Orientation.Horizontal
        length = abs(end.x() - start.x()) if horizontal else abs(end.y() - start.y())
        # Limit work to the visible resolution even for ranges of billions.
        limit = max(1, int(length / max(1, t.metric("tick_offset"))))
        step = self.tickInterval() or self.singleStep() or 1
        step *= max(1, (span + step * limit - 1) // (step * limit))
        painter.setPen(QPen(to_qcolor(t.color("tick")), width))
        for offset in range(0, span + 1, step):
            point = start + (end - start) * (offset / span)
            for side, sign in ((self.TickPosition.TicksAbove, -1), (self.TickPosition.TicksBelow, 1)):
                if self.tickPosition().value & side.value:
                    delta = QPointF(0, sign) if horizontal else QPointF(sign, 0)
                    painter.drawLine(
                        point + delta * t.metric("tick_offset"), point + delta * t.metric("tick_end_offset"),
                    )

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "slider")
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        handle = self._handle(opt)
        center = QRectF(handle).center()
        opt.sliderPosition = self.minimum()
        start = QRectF(self._handle(opt)).center()
        opt.sliderPosition = self.maximum()
        end = QRectF(self._handle(opt)).center()
        if self.tickPosition() != QSlider.TickPosition.NoTicks:
            self._paint_ticks(painter, start, end, t)
        fill = "pressed" if self.isSliderDown() else "hover" if self.underMouse() else "fill"
        if not self.isEnabled():
            fill = "disabled_fill"
        if width := t.metric("track_width"):
            for token, point in (("rail", end), (fill, center)):
                pen = QPen(to_qcolor(t.color(token)), width)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                painter.drawLine(start, QPointF(point))
        radius = min(handle.width(), handle.height()) / 2
        width = t.metric("thumb_border_width")
        painter.setPen(QPen(to_qcolor(t.color("thumb_border")), width) if width else Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(t.color("thumb_background")))
        painter.drawEllipse(center, radius, radius)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(t.color(fill)))
        inner = radius * (0.48 if self.isSliderDown() else 0.76 if self.underMouse() else 0.64)
        painter.drawEllipse(center, inner, inner)
        if has_focus_visible(self) and (ring := t.metric("focus_width")):
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(to_qcolor(t.color("focus")), ring))
            frame = QRectF(self.rect()).adjusted(ring, ring, -ring, -ring)
            painter.drawRoundedRect(frame, t.metric("focus_radius"), t.metric("focus_radius"))
        painter.end()
