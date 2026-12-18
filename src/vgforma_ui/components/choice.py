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

from vgforma_ui.components._base import has_focus_visible, set_props, themed, track_focus_visible
from vgforma_ui.components._state import SelectedStateMixin
from vgforma_ui.components._styleable import styleable, tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import ThemeManager
from vgforma_ui.theme.tokens import ThemeSnapshot


def _paint_indicator(widget: QCheckBox | QRadioButton) -> None:
    option = QStyleOptionButton()
    widget.initStyleOption(option)
    radio = isinstance(widget, QRadioButton)
    element = QStyle.SubElement.SE_RadioButtonIndicator if radio else QStyle.SubElement.SE_CheckBoxIndicator
    rect = QRectF(widget.style().subElementRect(element, option, widget))
    theme = tokens(widget, "radio_group" if radio else "checkbox")
    state = option.state
    selected = bool(state & (QStyle.StateFlag.State_On | QStyle.StateFlag.State_NoChange))
    enabled = widget.isEnabled()
    edge = "checked_background" if selected else "border"
    fill = "checked_background" if selected else "background"
    if enabled and state & QStyle.StateFlag.State_Sunken:
        fill = "checked_pressed" if selected else "pressed"
    elif enabled and state & QStyle.StateFlag.State_MouseOver:
        fill = "checked_hover" if selected else "hover"
    if not enabled:
        edge, fill = "disabled_border", "disabled_background"
    stroke = theme.metric("border_width")
    bounds = rect.adjusted(stroke / 2, stroke / 2, -stroke / 2, -stroke / 2)
    with QPainter(widget) as painter:
        if ThemeManager.instance() is None:
            style = widget.style()
            contents = (QStyle.SubElement.SE_RadioButtonContents if radio
                        else QStyle.SubElement.SE_CheckBoxContents)
            control = QStyle.ControlElement.CE_RadioButtonLabel if radio else QStyle.ControlElement.CE_CheckBoxLabel
            label = QStyleOptionButton(option)
            label.rect = style.subElementRect(contents, option, widget)
            label.palette.setColor(label.palette.ColorRole.WindowText,
                                   to_qcolor(theme.color("foreground" if enabled else "disabled_foreground")))
            style.drawControl(control, label, painter, widget)
            if has_focus_visible(widget):
                thickness = theme.metric("focus_width")
                inset = thickness / 2
                if thickness:
                    painter.setPen(QPen(to_qcolor(theme.color("focus")), thickness))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawRoundedRect(QRectF(widget.rect()).adjusted(inset, inset, -inset, -inset),
                                            theme.metric("focus_radius"), theme.metric("focus_radius"))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(to_qcolor(theme.color(edge)), stroke) if stroke else Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(theme.color(fill)))
        if radio:
            painter.drawEllipse(bounds)
        else:
            radius = min(theme.metric("radius"), bounds.height() / 2)
            painter.drawRoundedRect(bounds, radius, radius)
        if not selected:
            return
        ink = to_qcolor(theme.color("checked_foreground" if enabled else "disabled_foreground"))
        x, y, side = rect.x(), rect.y(), rect.width()
        if radio:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(ink)
            painter.drawEllipse(QRectF(x + side * .3, y + side * .3, side * .4, side * .4))
        else:
            pen = QPen(ink, max(1, theme.metric("focus_width")))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            if state & QStyle.StateFlag.State_NoChange:
                painter.drawLine(QLineF(x + side * .28, y + side * .5, x + side * .72, y + side * .5))
            else:
                painter.drawLines([
                    QLineF(x + side * .26, y + side * .51, x + side * .43, y + side * .68),
                    QLineF(x + side * .43, y + side * .68, x + side * .74, y + side * .34),
                ])


@styleable
class Checkbox(SelectedStateMixin, QCheckBox):
    """A labelled checkbox. Use Qt's checkStateChanged for three-state values."""

    def __init__(
        self, text: str, parent: QWidget | None = None, *, tristate: bool = False,
        state: Qt.CheckState = Qt.CheckState.Unchecked,
    ) -> None:
        if state == Qt.CheckState.PartiallyChecked and not tristate:
            raise ValueError("PartiallyChecked requires tristate=True")
        super().__init__(text, parent)
        self._read_only = False
        set_props(self, vgf="choice")
        track_focus_visible(self, repolish_on_change=True)
        self.setTristate(tristate)
        self.setCheckState(state)

    def is_read_only(self) -> bool:
        return self._read_only

    def set_read_only(self, read_only: bool) -> None:
        self._read_only = bool(read_only)

    def nextCheckState(self) -> None:
        if not self._read_only:
            super().nextCheckState()

    def paintEvent(self, event: QPaintEvent) -> None:
        if ThemeManager.instance() is not None:
            super().paintEvent(event)
        _paint_indicator(self)


class _RadioButton(QRadioButton):
    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        track_focus_visible(self, repolish_on_change=True)

    def paintEvent(self, event: QPaintEvent) -> None:
        if ThemeManager.instance() is not None:
            super().paintEvent(event)
        _paint_indicator(self)


@styleable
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
        t = tokens(self, "radio_group", theme)
        self._layout.setSpacing(t.metric("group_gap"))
        padding = t.metric("group_padding")
        self._layout.setContentsMargins(padding, padding, padding, padding)
