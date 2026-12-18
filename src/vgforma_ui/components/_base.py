"""Shared helpers for components. Internal: not part of the public API."""
from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QAbstractScrollArea, QWidget

from vgforma_ui.theme.manager import current_theme, on_theme_changed
from vgforma_ui.theme.tokens import ThemeSnapshot

_FOCUS_VISIBLE_REASONS = (
    Qt.FocusReason.TabFocusReason,
    Qt.FocusReason.BacktabFocusReason,
    Qt.FocusReason.ShortcutFocusReason,
    Qt.FocusReason.OtherFocusReason,
)


class _FocusVisibleFilter(QObject):
    """Show focus rings on keyboard or programmatic focus, not on mouse clicks."""

    def __init__(self, widget: QWidget, *, repolish_on_change: bool = False) -> None:
        super().__init__(widget)
        self._widget = widget
        self._repolish = repolish_on_change

    def _set_visible(self, visible: bool) -> None:
        val = "true" if visible else ""
        if self._widget.property("vgf_focus") == val:
            return
        self._widget.setProperty("vgf_focus", val)
        if self._repolish:
            repolish(self._widget)
        else:
            self._widget.update()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._widget:
            kind = event.type()
            if kind == QEvent.Type.FocusIn:
                self._set_visible(event.reason() in _FOCUS_VISIBLE_REASONS)  # type: ignore[attr-defined]
            elif kind in (QEvent.Type.FocusOut, QEvent.Type.MouseButtonPress):
                self._set_visible(False)
        return False


def track_focus_visible(widget: QWidget, *, repolish_on_change: bool = False) -> None:
    """Track keyboard/programmatic focus on ``widget`` via its ``vgf_focus`` property."""
    if widget.property("_vgf_focus_filter") is not None:
        return
    flt = _FocusVisibleFilter(widget, repolish_on_change=repolish_on_change)
    widget.setProperty("_vgf_focus_filter", flt)
    widget.setProperty("vgf_focus", "true" if widget.hasFocus() else "")
    widget.installEventFilter(flt)


def has_focus_visible(widget: QWidget) -> bool:
    """True when ``widget`` has focus from keyboard/code rather than a mouse click."""
    if widget.property("_vgf_focus_filter") is None:
        return widget.hasFocus()
    return widget.hasFocus() and widget.property("vgf_focus") == "true"


def repolish(widget: QWidget) -> None:
    """Re-apply the style sheet after a dynamic property changed. Never call from paint or resize."""
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def check_choice(name: str, value: str, allowed: Iterable[str]) -> str:
    allowed = tuple(allowed)
    if value not in allowed:
        raise ValueError(f"{name} must be one of {', '.join(allowed)}; got {value!r}")
    return value


def themed(widget: QWidget) -> ThemeSnapshot:
    """Connect ``widget._apply_theme(snapshot)`` to theme changes and return the current snapshot."""
    on_theme_changed(widget, widget._apply_theme)  # type: ignore[attr-defined]
    return current_theme()


def set_props(widget: QWidget, **props: str) -> bool:
    """Set string dynamic properties; returns True when anything changed.

    Refuses names of built-in Qt properties (``size``, ``font``, ...): setting a string there silently fails and
    the style sheet rule never matches.
    """
    changed = False
    meta = widget.metaObject()
    for key, value in props.items():
        if meta.indexOfProperty(key) >= 0:
            raise ValueError(f"{key!r} is a built-in Qt property of {meta.className()}; use a vgf_ prefixed name")
        if widget.property(key) != value:
            widget.setProperty(key, value)
            changed = True
    return changed


def mark_scrollbars(area: QAbstractScrollArea) -> None:
    """Style scrollbars owned by a library view."""
    for bar in (area.verticalScrollBar(), area.horizontalScrollBar()):
        if set_props(bar, vgf="scrollbar"):
            repolish(bar)
