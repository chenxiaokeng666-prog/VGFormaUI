"""Shared floating surface for menus and other popups. Internal; see docs/specs/popup-surface.md."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QHideEvent, QKeyEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ControlTokens
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


def place_popup(anchor: QRect, size: QSize, work: QRect, gap: int, rtl: bool) -> QPoint:
    """Top-left corner for a popup of ``size`` next to ``anchor``. All rectangles are in global coordinates."""
    x = anchor.x() + (anchor.width() - size.width() if rtl else 0)
    y = anchor.y() + anchor.height() + gap
    if y + size.height() > work.bottom() + 1:
        y = anchor.y() - size.height() - gap
    return QPoint(max(work.left(), min(x, work.right() + 1 - size.width())),
                  max(work.top(), min(y, work.bottom() + 1 - size.height())))


def work_area(point: QPoint, fallback: QWidget) -> QRect:
    screen = QApplication.screenAt(point) or fallback.screen()
    return screen.availableGeometry()


def paint_surface(painter: QPainter, outer: QRectF, t: ControlTokens) -> None:
    """Paint a rounded surface and its shadow. ``outer`` includes the ``shadow_size`` margin on every side."""
    size, radius = t.metric("shadow_size"), t.metric("radius")
    surface = outer.adjusted(size, size, -size, -size)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    shade = to_qcolor(t.color("shadow"))
    strength = shade.alphaF()
    for step in range(size, 0, -1):
        # Quadratic falloff: strongest against the surface, gone at the outer edge.
        shade.setAlphaF(strength * (1 - (step - 1) / size) ** 2 / 2)
        painter.setPen(QPen(shade, 1))
        ring = surface.adjusted(-step + .5, -step + .5, step - .5, step - .5)
        painter.drawRoundedRect(ring, radius + step, radius + step)
    width = t.metric("border_width")
    painter.setPen(QPen(to_qcolor(t.color("border")), width) if width else Qt.PenStyle.NoPen)
    painter.setBrush(to_qcolor(t.color("background")))
    painter.drawRoundedRect(surface.adjusted(width / 2, width / 2, -width / 2, -width / 2), radius, radius)
    painter.restore()


class PopupSurface(QWidget):
    """A themed popup with placement, shadow, Escape dismissal and focus return."""

    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        flags = Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint
        super().__init__(parent, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        set_props(self, vgf="popup")
        self._restore_focus: QWidget | None = None
        self._layout = QVBoxLayout(self)
        self._apply_theme(themed(self))

    def content_layout(self) -> QVBoxLayout:
        return self._layout

    def open_for(self, anchor: QWidget) -> None:
        rect = QRect(anchor.mapToGlobal(QPoint(0, 0)), anchor.size())
        gap = current_theme().control("popup").metric("anchor_gap")
        self._open(rect, gap, anchor)

    def open_at(self, point: QPoint, owner: QWidget) -> None:
        self._open(QRect(point, QSize(0, 0)), 0, owner)

    def _open(self, anchor: QRect, gap: int, owner: QWidget) -> None:
        if not self.isVisible():
            self._restore_focus = QApplication.focusWidget()
        self.setLayoutDirection(owner.layoutDirection())
        self.ensurePolished()
        work = work_area(anchor.center(), owner)
        margin = current_theme().control("popup").metric("shadow_size")
        outer = self.sizeHint().boundedTo(work.size() + QSize(2 * margin, 2 * margin))
        surface = outer - QSize(2 * margin, 2 * margin)
        rtl = owner.layoutDirection() == Qt.LayoutDirection.RightToLeft
        corner = place_popup(anchor, surface, work, gap, rtl)
        self.setGeometry(QRect(corner - QPoint(margin, margin), outer))
        self.show()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = theme.control("popup")
        inset = t.metric("shadow_size") + t.metric("border_width") + t.metric("padding")
        self._layout.setContentsMargins(inset, inset, inset, inset)
        if self.isVisible():
            self._layout.activate()
            self.resize(self.sizeHint())
        self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            event.accept()
            self.close()
            return
        super().keyPressEvent(event)

    def event(self, event: QEvent) -> bool:
        # A focused child may own an Escape shortcut; the popup claims the key first.
        if event.type() == QEvent.Type.ShortcutOverride and event.key() == Qt.Key.Key_Escape:
            event.accept()
            return True
        return super().event(event)

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        target, self._restore_focus = self._restore_focus, None
        if target is not None and isValid(target) and target.isVisible() and target.isEnabled():
            target.setFocus(Qt.FocusReason.PopupFocusReason)
        self.closed.emit()

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            paint_surface(painter, QRectF(self.rect()), current_theme().control("popup"))
