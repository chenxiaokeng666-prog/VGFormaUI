"""Skeleton: animated loading placeholder respecting theme tokens and reduced motion."""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot


@styleable
class Skeleton(QWidget):
    """Animated placeholder box for content that is still loading.

        Skeleton(shape="text", width=220)
        Skeleton(shape="circle", width=40, height=40)
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        shape: str = "rect",
        width: int | None = None,
        height: int | None = None,
    ) -> None:
        self._shape = check_choice("shape", shape, ("text", "rect", "circle"))
        super().__init__(parent)
        set_props(self, vgf="skeleton")
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)
        if self._shape == "text":
            self.setFixedHeight(height or 16)
            if width is not None:
                self.setFixedWidth(width)
            else:
                self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        elif self._shape == "circle":
            side = width or height or 40
            self.setFixedSize(side, side)
        else:
            if width is not None:
                self.setFixedWidth(width)
            if height is not None:
                self.setFixedHeight(height)
            elif width is None:
                self.setMinimumHeight(80)
        self.setAccessibleName(self.tr("Loading placeholder"))
        self._apply_theme(themed(self))

    def shape(self) -> str:
        return self._shape

    def sizeHint(self) -> QSize:
        if self._shape == "text":
            return QSize(180, 16)
        if self._shape == "circle":
            return QSize(40, 40)
        return QSize(200, 80)

    def _tick(self) -> None:
        self._phase = (self._phase + 0.03) % 1.4
        self.update()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        from vgforma_ui.theme.manager import current_theme
        t = current_theme()
        if t.motion() and control_tokens(self, "skeleton", t).metric("motion"):
            self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        style = control_tokens(self, "skeleton", t)
        if t.motion() and style.metric("motion") and self.isVisible():
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        from vgforma_ui.theme.manager import current_theme
        theme = current_theme()
        t = control_tokens(self, "skeleton", theme)
        rect = QRectF(self.rect())
        radius = min(rect.width(), rect.height()) / 2 if self._shape == "circle" else float(t.metric("radius"))
        base = to_qcolor(t.color("background"))
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            if theme.motion() and t.metric("motion"):
                hi = to_qcolor(t.color("highlight"))
                grad = QLinearGradient(rect.left(), 0, rect.right(), 0)
                pos = max(0.0, min(1.0, self._phase - 0.2))
                grad.setColorAt(0.0, base)
                grad.setColorAt(pos, base)
                grad.setColorAt(min(1.0, pos + 0.18), QColor(hi.red(), hi.green(), hi.blue(), 140))
                grad.setColorAt(min(1.0, pos + 0.36), base)
                grad.setColorAt(1.0, base)
                painter.setBrush(grad)
            else:
                painter.setBrush(base)
            painter.drawRoundedRect(rect, radius, radius)
