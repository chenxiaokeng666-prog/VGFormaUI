"""Keyboard-accessible palette selector with no implicit application changes."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QKeyEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QButtonGroup, QGridLayout, QRadioButton, QWidget

from vgforma_ui.components._base import has_focus_visible, set_props, themed, track_focus_visible
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.accents import ACCENTS, accent_colors
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


class _Swatch(QRadioButton):
    def keyPressEvent(self, event: QKeyEvent) -> None:
        # Native radio navigation uses geometry and can skip rows during a theme repolish.
        group = self.group()
        index = group.id(self)
        columns = self.parentWidget().layout().columnCount()
        right = -1 if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else 1
        target = {
            Qt.Key.Key_Right: index + right,
            Qt.Key.Key_Left: index - right,
            Qt.Key.Key_Up: index - columns,
            Qt.Key.Key_Down: index + columns,
            Qt.Key.Key_Home: 0,
            Qt.Key.Key_End: len(ACCENTS) - 1,
        }.get(event.key())
        if target is None:
            super().keyPressEvent(event)
            return
        button = group.button(target)
        if button and button.isEnabled():
            button.setFocus(Qt.FocusReason.TabFocusReason)
            button.click()
        event.accept()

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = current_theme()
        colors = accent_colors(self.text(), t.mode)
        style = control_tokens(self, "accent_picker", t)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            painter.setOpacity(style.metric("disabled_opacity") / 100)
        frame = QRectF(self.rect())
        radius = style.metric("radius")
        focus_width = style.metric("focus_width")
        if has_focus_visible(self) and focus_width:
            inset = focus_width / 2
            painter.setPen(QPen(to_qcolor(style.color("focus")), focus_width))
            painter.drawRoundedRect(frame.adjusted(inset, inset, -inset, -inset), radius, radius)
        pad = min(style.metric("swatch_inset"), (min(self.width(), self.height()) - 1) / 2)
        box = frame.adjusted(pad, pad, -pad, -pad)
        state = "accent_pressed" if self.isDown() else "accent_hover" if self.underMouse() else "accent"
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(colors[state]))
        painter.drawRoundedRect(box, radius, radius)
        if self.isChecked():
            # A zero-width pen is a cosmetic hairline and keeps the check visible.
            pen = QPen(to_qcolor(colors["accent_text"]), style.metric("check_width"))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.translate(box.center())
            r = box.width() / 4
            painter.drawPolyline([QPointF(-r, 0), QPointF(-r / 4, r * 0.7), QPointF(r, -r * 0.7)])
        painter.end()


@styleable
class AccentPicker(QWidget):
    """Named accents. Connect accent_changed to ThemeManager.set_accent to apply changes."""

    accent_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None, *, columns: int = 8, accent: str | None = None) -> None:
        if columns < 1:
            raise ValueError("columns must be positive")
        super().__init__(parent)
        self.setAccessibleName(self.tr("Accent colour"))
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(0)
        grid.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)
        self._group = QButtonGroup(self)
        for i, name in enumerate(ACCENTS):
            button = _Swatch(name, self)
            set_props(button, vgf="swatch")
            track_focus_visible(button)
            button.setAccessibleName(self.tr(name.title()))
            button.setToolTip(self.tr(name.title()))
            self._group.addButton(button, i)
            grid.addWidget(button, *divmod(i, columns))
        self.set_accent(accent)
        self._group.idToggled.connect(self._selected)
        self._apply_theme(themed(self))

    def _selected(self, index: int, checked: bool) -> None:
        if checked:
            self.accent_changed.emit(ACCENTS[index])

    def accent(self) -> str | None:
        index = self._group.checkedId()
        return ACCENTS[index] if index >= 0 else None

    def set_accent(self, name: str | None) -> None:
        """Synchronize with an external choice without emitting a user action."""
        if name == self.accent():
            return
        if name is not None and name not in ACCENTS:
            raise ValueError(f"Unknown accent {name!r}")
        blocked = self._group.blockSignals(True)
        try:
            if name is None:
                self._group.setExclusive(False)
                self._group.checkedButton().setChecked(False)
                self._group.setExclusive(True)
            else:
                self._group.button(ACCENTS.index(name)).setChecked(True)
        finally:
            self._group.blockSignals(blocked)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        style = control_tokens(self, "accent_picker", theme)
        size = style.metric("size")
        self.layout().setSpacing(style.metric("gap"))
        for button in self._group.buttons():
            button.setFixedSize(size, size)
            button.update()
