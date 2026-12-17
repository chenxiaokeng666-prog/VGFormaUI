"""Native checkbox and radio semantics with themed choice indicators."""
from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QLineF, QRectF, Qt, Signal
from PySide6.QtGui import QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QGroupBox,
    QRadioButton,
    QStyle,
    QStyleOptionButton,
    QVBoxLayout,
    QWidget,
)

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import ThemeManager, current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


def _paint_indicator(widget: QCheckBox | QRadioButton) -> None:
    if ThemeManager.instance() is None:
        return
    option = QStyleOptionButton()
    widget.initStyleOption(option)
    radio = isinstance(widget, QRadioButton)
    element = QStyle.SubElement.SE_RadioButtonIndicator if radio else QStyle.SubElement.SE_CheckBoxIndicator
    rect = QRectF(widget.style().subElementRect(element, option, widget))
    theme = current_theme()
    state = option.state
    selected = bool(state & (QStyle.StateFlag.State_On | QStyle.StateFlag.State_NoChange))
    enabled = widget.isEnabled()
    edge = "accent" if selected else "control_border"
    fill = "accent" if selected else "surface"
    if enabled and state & QStyle.StateFlag.State_Sunken:
        fill = "accent_pressed" if selected else "elevated"
    elif enabled and state & QStyle.StateFlag.State_MouseOver:
        fill = "accent_hover" if selected else "elevated"
    if not enabled:
        edge, fill = "disabled_text", "disabled_bg"
    stroke = theme.border("standard")
    bounds = rect.adjusted(stroke / 2, stroke / 2, -stroke / 2, -stroke / 2)
    with QPainter(widget) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(to_qcolor(theme.color(edge)), stroke) if stroke else Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(theme.color(fill)))
        if radio:
            painter.drawEllipse(bounds)
        else:
            radius = min(theme.radius("sm"), bounds.height() / 2)
            painter.drawRoundedRect(bounds, radius, radius)
        if not selected:
            return
        ink = to_qcolor(theme.color("accent_text" if enabled else "disabled_text"))
        x, y, side = rect.x(), rect.y(), rect.width()
        if radio:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(ink)
            painter.drawEllipse(QRectF(x + side * .3, y + side * .3, side * .4, side * .4))
        else:
            pen = QPen(ink, max(1, theme.border("emphasis")))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            if state & QStyle.StateFlag.State_NoChange:
                painter.drawLine(QLineF(x + side * .28, y + side * .5, x + side * .72, y + side * .5))
            else:
                painter.drawLines([
                    QLineF(x + side * .26, y + side * .51, x + side * .43, y + side * .68),
                    QLineF(x + side * .43, y + side * .68, x + side * .74, y + side * .34),
                ])


class Checkbox(QCheckBox):
    """A labelled checkbox. Use Qt's checkStateChanged for three-state values."""

    def __init__(
        self, text: str, parent: QWidget | None = None, *, tristate: bool = False,
        state: Qt.CheckState = Qt.CheckState.Unchecked,
    ) -> None:
        if state == Qt.CheckState.PartiallyChecked and not tristate:
            raise ValueError("PartiallyChecked requires tristate=True")
        super().__init__(text, parent)
        set_props(self, vgf="choice")
        self.setTristate(tristate)
        self.setCheckState(state)

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        _paint_indicator(self)


class _RadioButton(QRadioButton):
    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        _paint_indicator(self)


class RadioGroup(QGroupBox):
    """An exclusive group of (stable key, label) pairs. Defaults to the first option."""

    selection_changed = Signal(str)

    def __init__(
        self, title: str, options: Iterable[tuple[str, str]], parent: QWidget | None = None,
        *, selected: str | None = None,
    ) -> None:
        choices = tuple(options)
        keys = tuple(key for key, _ in choices)
        if not keys or any(not key for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("RadioGroup requires nonempty, unique keys")
        if selected is not None and selected not in keys:
            raise ValueError(f"Unknown radio option {selected!r}")
        super().__init__(title, parent)
        set_props(self, vgf="radio-group")
        self._group = QButtonGroup(self)
        self._buttons: dict[str, QRadioButton] = {}
        self._keys = keys
        self._layout = QVBoxLayout(self)
        for index, (key, label) in enumerate(choices):
            button = _RadioButton(label, self)
            set_props(button, vgf="choice")
            self._buttons[key] = button
            self._group.addButton(button, index)
            self._layout.addWidget(button)
        self.set_selected(keys[0] if selected is None else selected)
        self._group.idToggled.connect(self._on_toggled)
        self._apply_theme(themed(self))

    def button(self, key: str) -> QRadioButton:
        return self._buttons[key]

    def selected(self) -> str:
        return self._keys[self._group.checkedId()]

    def set_selected(self, key: str) -> None:
        self.button(key).setChecked(True)

    def _on_toggled(self, index: int, checked: bool) -> None:
        if checked:
            self.selection_changed.emit(self._keys[index])

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._layout.setSpacing(theme.space(1))
        self._layout.setContentsMargins(theme.space(2), theme.space(2), theme.space(2), theme.space(2))
