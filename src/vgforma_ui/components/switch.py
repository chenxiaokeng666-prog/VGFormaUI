"""A binary switch with native checkbox semantics and an animated thumb."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QHideEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QCheckBox, QSizePolicy, QWidget

from vgforma_ui.components._base import has_focus_visible, set_props, themed, track_focus_visible
from vgforma_ui.components._state import SelectedStateMixin
from vgforma_ui.components._styleable import styleable, tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot


@styleable
class Switch(SelectedStateMixin, QCheckBox):
    """Labelled two-state preference. Use toggled(bool) for immediate changes.

    With ``state_text=True`` the switch shows On or Off beside the track and ``text`` is its accessible name,
    for rows that already show the setting's title.
    """

    def __init__(self, text: str, parent: QWidget | None = None, *, checked: bool = False,
                 state_text: bool = False) -> None:
        if not text.strip():
            raise ValueError("Switch requires a label")
        self._state_text = state_text
        self._read_only = False
        super().__init__(text, parent)
        if state_text:
            self.setAccessibleName(text)
        set_props(self, vgf="switch")
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setChecked(checked)
        self._position = float(checked)
        self._slide = QVariantAnimation(self)
        self._slide.valueChanged.connect(self._move_thumb)
        self.toggled.connect(self._toggle)
        track_focus_visible(self)
        self._apply_theme(themed(self))

    def is_read_only(self) -> bool:
        return self._read_only

    def set_read_only(self, read_only: bool) -> None:
        self._read_only = bool(read_only)

    def nextCheckState(self) -> None:
        if not self._read_only:
            super().nextCheckState()

    def _labels(self) -> tuple[str, ...]:
        """The visible label first, then any other label the width must have room for."""
        if not self._state_text:
            return (self.text(),)
        on, off = self.tr("On"), self.tr("Off")
        return (on, off) if self.isChecked() else (off, on)

    def _move_thumb(self, value: float) -> None:
        self._position = value
        self.update()

    def _settle(self) -> None:
        self._slide.stop()
        self._move_thumb(float(self.isChecked()))

    def _toggle(self, checked: bool) -> None:
        duration = tokens(self, "switch").metric("motion")
        if not duration or not self.isVisible():
            self._settle()
            return
        if self._slide.state() == QVariantAnimation.State.Stopped:
            self._position = float(not checked)
        self._slide.stop()
        self._slide.setDuration(duration)
        self._slide.setStartValue(self._position)
        self._slide.setEndValue(float(checked))
        self._slide.start()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._slide.setEasingCurve(QEasingCurve.Type[theme.easing])
        if not theme.control("switch").metric("motion"):
            self._settle()
        self.updateGeometry()
        self.update()

    def hideEvent(self, event: QHideEvent) -> None:
        self._settle()
        super().hideEvent(event)

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def sizeHint(self) -> QSize:
        t = tokens(self, "switch")
        sizes = [self.fontMetrics().size(Qt.TextFlag.TextShowMnemonic, text) for text in self._labels()]
        label = max(sizes, key=lambda size: size.width())
        return QSize(label.width() + t.metric("width") + t.metric("gap") + 2 * t.metric("padding"),
                     max(t.metric("height"), label.height() + 2 * t.metric("padding"), round(t.metric("width") * .55)))

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = tokens(self, "switch")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        pad = t.metric("padding")
        width = t.metric("width")
        height = width * 0.55
        x = self.width() - width - pad if rtl else pad
        track = QRectF(x, (self.height() - height) / 2, width, height)
        active = self.isChecked()
        fill, thumb, edge = "background", "thumb", "border"
        if active:
            fill = (
                "checked_pressed" if self.isDown()
                else "checked_hover" if self.underMouse()
                else "checked_background"
            )
            thumb, edge = "checked_foreground", fill
        elif self.isDown() or self.underMouse():
            fill, thumb = "pressed" if self.isDown() else "hover", "active_thumb"
        if not self.isEnabled():
            fill, thumb, edge = "disabled_background", "disabled_foreground", "disabled_border"

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        stroke = t.metric("border_width")
        painter.setPen(QPen(to_qcolor(t.color(edge)), stroke) if stroke else Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(t.color(fill)))
        painter.drawRoundedRect(track, height / 2, height / 2)
        position = self._position if self._slide.state() == QVariantAnimation.State.Running else float(active)
        fraction = 1 - position if rtl else position
        center = track.center()
        center.setX(x + height / 2 + (width - height) * fraction)
        radius = height * (0.37 if self.isDown() else 0.32)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(t.color(thumb)))
        painter.drawEllipse(center, radius, radius)

        offset = width + pad + t.metric("gap")
        label = self.rect().adjusted(pad if rtl else offset, 0, -offset if rtl else -pad, 0)
        painter.setPen(to_qcolor(t.color("foreground" if self.isEnabled() else "disabled_foreground")))
        flags = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeading
        painter.drawText(label, int(flags) | int(Qt.TextFlag.TextShowMnemonic), self._labels()[0])
        if has_focus_visible(self) and (ring := t.metric("focus_width")):
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(to_qcolor(t.color("focus")), ring))
            frame = QRectF(self.rect()).adjusted(ring, ring, -ring, -ring)
            painter.drawRoundedRect(frame, t.metric("focus_radius"), t.metric("focus_radius"))
        painter.end()
