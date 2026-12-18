"""ResponsiveContainer (2.10): breakpoint-driven visibility that respects app-hidden widgets."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QBoxLayout, QWidget

from vgforma_ui.components._base import check_choice

BREAKPOINTS: dict[str, int] = {
    "xs": 0,
    "sm": 576,
    "md": 768,
    "lg": 992,
    "xl": 1200,
}
_ORDER = tuple(BREAKPOINTS.keys())


@dataclass
class _Rule:
    widget: QWidget
    min_bp: str
    max_bp: str
    app_hidden: bool = False


class _AppHideWatcher(QObject):
    """Records when the host application explicitly hides or shows a managed child."""

    def __init__(self, owner: ResponsiveContainer) -> None:
        super().__init__(owner)
        self._owner = owner

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if not self._owner._applying and isinstance(watched, QWidget):
            if event.type() == QEvent.Type.HideToParent:
                self._owner._mark_app_hidden(watched, True)
            elif event.type() == QEvent.Type.ShowToParent:
                self._owner._mark_app_hidden(watched, False)
        return False


class ResponsiveContainer(QWidget):
    """Shows or hides child widgets by width breakpoint, never showing a widget the app hid."""

    breakpoint_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None, *, direction: str = "horizontal", gap: int = 8) -> None:
        super().__init__(parent)
        self._rules: list[_Rule] = []
        self._applying = False
        self._watcher = _AppHideWatcher(self)
        self._breakpoint = self._bp_for_width(self.width())
        qdir = QBoxLayout.Direction.LeftToRight if direction == "horizontal" else QBoxLayout.Direction.TopToBottom
        self._layout = QBoxLayout(qdir, self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(gap)

    def current_breakpoint(self) -> str:
        return self._breakpoint

    @staticmethod
    def _bp_for_width(width: int) -> str:
        active = "xs"
        for name in _ORDER:
            if width >= BREAKPOINTS[name]:
                active = name
        return active

    def add_widget(
        self,
        widget: QWidget,
        *,
        min_breakpoint: str = "xs",
        max_breakpoint: str = "xl",
        stretch: int = 0,
    ) -> None:
        check_choice("min_breakpoint", min_breakpoint, _ORDER)
        check_choice("max_breakpoint", max_breakpoint, _ORDER)
        if _ORDER.index(min_breakpoint) > _ORDER.index(max_breakpoint):
            raise ValueError("min_breakpoint cannot be wider than max_breakpoint")
        app_hidden = widget.isHidden() and widget.testAttribute(Qt.WidgetAttribute.WA_WState_ExplicitShowHide)
        self._layout.addWidget(widget, stretch)
        widget.installEventFilter(self._watcher)
        self._rules.append(_Rule(widget, min_breakpoint, max_breakpoint, app_hidden=app_hidden))
        self._apply_rules()

    def set_app_visible(self, widget: QWidget, visible: bool) -> None:
        """Explicitly set app-level visibility for ``widget``."""
        self._mark_app_hidden(widget, not visible)
        self._apply_rules()

    def _mark_app_hidden(self, widget: QWidget, hidden: bool) -> None:
        for rule in self._rules:
            if rule.widget is widget:
                rule.app_hidden = hidden

    def _apply_rules(self) -> None:
        idx = _ORDER.index(self._breakpoint)
        self._applying = True
        try:
            for rule in self._rules:
                in_range = _ORDER.index(rule.min_bp) <= idx <= _ORDER.index(rule.max_bp)
                rule.widget.setVisible(in_range and not rule.app_hidden)
        finally:
            self._applying = False

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        bp = self._bp_for_width(event.size().width())
        if bp != self._breakpoint:
            self._breakpoint = bp
            self._apply_rules()
            self.breakpoint_changed.emit(bp)
